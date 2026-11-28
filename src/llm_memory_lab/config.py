"""Load local configuration without exposing secrets in diagnostics."""

import math
import os
from dataclasses import dataclass, field
from ipaddress import ip_address, ip_network
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import dotenv_values

DEFAULT_BASE_URL = "http://127.0.0.1:1234/v1"
LOCAL_NETWORKS = tuple(
    ip_network(network) for network in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "fc00::/7")
)


class ConfigurationError(ValueError):
    pass


@dataclass(frozen=True)
class Settings:
    base_url: str
    model: str | None
    api_key: str | None = field(repr=False)
    timeout_seconds: float
    max_tokens: int
    db_path: Path

    def __post_init__(self) -> None:
        _validate_url(self.base_url)
        if not math.isfinite(self.timeout_seconds) or self.timeout_seconds <= 0:
            raise ConfigurationError("LM_STUDIO_TIMEOUT_SECONDS must be finite and positive.")
        if self.max_tokens <= 0:
            raise ConfigurationError("LM_STUDIO_MAX_TOKENS must be a positive integer.")


def _validate_url(value: str) -> None:
    try:
        parsed = urlsplit(value)
        if (
            parsed.scheme not in {"http", "https"}
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.path != "/v1"
            or parsed.query
            or parsed.fragment
            or parsed.port == 0
        ):
            raise ValueError
        if parsed.hostname == "localhost":
            return
        address = ip_address(parsed.hostname)
        if address.is_loopback or any(address in network for network in LOCAL_NETWORKS):
            return
    except ValueError:
        pass
    raise ConfigurationError("LM_STUDIO_BASE_URL must point to a local host and end in /v1.")


def load_settings(env_path: Path = Path(".env")) -> Settings:
    values = {**dotenv_values(env_path, interpolate=False), **os.environ}
    try:
        timeout = float(values.get("LM_STUDIO_TIMEOUT_SECONDS") or "60")
        max_tokens = int(values.get("LM_STUDIO_MAX_TOKENS") or "128")
    except ValueError:
        raise ConfigurationError(
            "LM_STUDIO_TIMEOUT_SECONDS and LM_STUDIO_MAX_TOKENS must be numeric."
        ) from None
    return Settings(
        base_url=(values.get("LM_STUDIO_BASE_URL") or DEFAULT_BASE_URL).strip().rstrip("/"),
        model=(values.get("LM_STUDIO_MODEL") or "").strip() or None,
        api_key=values.get("LM_STUDIO_API_KEY") or None,
        timeout_seconds=timeout,
        max_tokens=max_tokens,
        db_path=(
            env_path.parent / (values.get("MEMORY_DB_PATH") or "data/memory.sqlite3")
        ).resolve(),
    )
