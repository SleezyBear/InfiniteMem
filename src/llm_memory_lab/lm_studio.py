"""Synchronous stateless client for the local LM Studio API."""

from dataclasses import dataclass

import httpx

from .config import Settings


class BackendError(RuntimeError):
    """A request failed or returned a response the adapter could not verify."""

    def __init__(self, message: str, *, status: int | None = None):
        super().__init__(message)
        self.status = status


@dataclass(frozen=True)
class Completion:
    model: str
    finish_reason: str
    content: str | None
    usage: dict | None = None
    timings: dict | None = None


class LMStudio:
    def __init__(self, settings: Settings, *, transport: httpx.BaseTransport | None = None):
        self.settings = settings
        headers = {}
        if settings.api_key:
            headers["Authorization"] = f"Bearer {settings.api_key}"
        self.client = httpx.Client(
            headers=headers,
            timeout=settings.timeout_seconds,
            trust_env=False,
            transport=transport,
        )

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.client.close()

    def _request(self, method: str, url: str, **kwargs) -> dict:
        try:
            response = self.client.request(method, url, **kwargs)
            response.raise_for_status()
            payload = response.json()
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            raise BackendError(f"LM Studio returned HTTP {status}.", status=status) from None
        except httpx.RequestError as exc:
            raise BackendError(f"LM Studio request failed ({type(exc).__name__}).") from None
        except ValueError:
            raise BackendError("LM Studio returned an invalid JSON response.") from None
        if not isinstance(payload, dict):
            raise BackendError("LM Studio returned an unexpected response.")
        return payload

    def available_models(self) -> list[str]:
        payload = self._request("GET", f"{self.settings.base_url}/models")
        models = payload.get("data")
        if not isinstance(models, list):
            raise BackendError("LM Studio model listing has an unexpected format.")
        return [
            model["id"]
            for model in models
            if isinstance(model, dict) and isinstance(model.get("id"), str)
        ]

    def model_details(self) -> list[dict]:
        payload = self._request("GET", f"{self.settings.base_url[:-3]}/api/v1/models")
        models = payload.get("models")
        if not isinstance(models, list):
            raise BackendError("LM Studio model details have an unexpected format.")
        return [model for model in models if isinstance(model, dict)]

    def complete(self, messages: list[dict[str, str]]) -> Completion:
        if not self.settings.model:
            raise BackendError("Set LM_STUDIO_MODEL or discover a model before generating.")
        payload = self._request(
            "POST",
            f"{self.settings.base_url}/chat/completions",
            json={
                "model": self.settings.model,
                "messages": messages,
                "max_tokens": self.settings.max_tokens,
                "stream": False,
            },
        )
        try:
            model = payload["model"]
            choice = payload["choices"][0]
            finish = choice["finish_reason"]
            content = choice["message"].get("content")
        except (KeyError, IndexError, TypeError, AttributeError):
            raise BackendError("LM Studio completion has an unexpected format.") from None
        if (
            not isinstance(model, str)
            or not model.strip()
            or finish not in ("stop", "length", "content_filter", "tool_calls", "function_call")
            or (content is not None and not isinstance(content, str))
        ):
            raise BackendError("LM Studio did not provide a verifiable completion.")
        usage = payload.get("usage")
        timings = payload.get("timings")
        return Completion(
            model,
            finish,
            content,
            usage if isinstance(usage, dict) else None,
            timings if isinstance(timings, dict) else None,
        )
