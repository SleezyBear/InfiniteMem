import json
import sqlite3
from contextlib import closing
from datetime import datetime

import httpx
import pytest

from llm_memory_lab.config import DEFAULT_BASE_URL, ConfigurationError, Settings, load_settings
from llm_memory_lab.lifecycle import CompletionUnknown, answer
from llm_memory_lab.lm_studio import BackendError, Completion, LMStudio
from llm_memory_lab.store import MemoryBlocked, Message, MessageStore, verify_fts5


def test_configuration(tmp_path, monkeypatch):
    for name in (
        "LM_STUDIO_BASE_URL",
        "LM_STUDIO_MODEL",
        "LM_STUDIO_API_KEY",
        "LM_STUDIO_TIMEOUT_SECONDS",
        "LM_STUDIO_MAX_TOKENS",
        "MEMORY_DB_PATH",
    ):
        monkeypatch.delenv(name, raising=False)
    env = tmp_path / ".env"
    assert load_settings(env).base_url == DEFAULT_BASE_URL
    env.write_text(
        "LM_STUDIO_MODEL=example-local\n"
        "LM_STUDIO_API_KEY=synthetic-secret\n"
        "LM_STUDIO_TIMEOUT_SECONDS=2.5\n"
        "LM_STUDIO_MAX_TOKENS=8\n"
        "MEMORY_DB_PATH=data/testing.sqlite3\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("LM_STUDIO_MODEL", "override-local")
    settings = load_settings(env)
    assert settings.model == "override-local"
    assert settings.api_key == "synthetic-secret"
    assert "synthetic-secret" not in repr(settings)
    assert settings.timeout_seconds == 2.5
    assert settings.max_tokens == 8
    assert settings.db_path == tmp_path / "data" / "testing.sqlite3"
    monkeypatch.setenv("LM_STUDIO_BASE_URL", "https://synthetic-secret@example.com/v1")
    with pytest.raises(ConfigurationError) as error:
        load_settings(env)
    assert "synthetic-secret" not in str(error.value)


def test_fts5():
    verify_fts5()


def test_store_preserves_source_messages(tmp_path):
    path = tmp_path / "memory.sqlite3"
    store = MessageStore(path)
    user = Message.new("conversation-1", "user", "  Maybe?\r\n\tCafe\u0301 ☕\x00\n")
    assistant = Message.new("conversation-1", "assistant", "  I suggest waiting.  ", "fake-local")
    other = Message.new("conversation-2", "user", "Separate thread.")
    for message in (user, other, assistant):
        store.append(message)
    with pytest.raises(sqlite3.IntegrityError):
        store.append(user)
    assert MessageStore(path).messages("conversation-1") == [user, assistant]
    assert store.messages("conversation-2") == [other]
    assert datetime.fromisoformat(user.timestamp).utcoffset().total_seconds() == 0
    assert user.id != assistant.id


def test_adapter_sends_only_caller_messages(tmp_path, capsys):
    supplied = [
        {"role": "system", "content": "Keep the evidence as written."},
        {"role": "user", "content": "  Exact wording\r\n\n"},
    ]

    def handler(request):
        assert request.method == "POST"
        assert request.url.path == "/v1/chat/completions"
        assert request.headers["Authorization"] == "Bearer mock-token"
        assert json.loads(request.content) == {
            "model": "configured-model",
            "messages": supplied,
            "max_tokens": 32,
            "stream": False,
        }
        return httpx.Response(
            200,
            json={
                "model": "actual-model",
                "choices": [{"finish_reason": "stop", "message": {"content": " Done.\n"}}],
            },
        )

    settings = Settings(DEFAULT_BASE_URL, "configured-model", "mock-token", 2, 32, tmp_path)
    with LMStudio(settings, transport=httpx.MockTransport(handler)) as backend:
        assert backend.complete(supplied) == Completion("actual-model", "stop", " Done.\n")
    assert "mock-token" not in "".join(capsys.readouterr())


def test_adapter_error_redacts_response_body(tmp_path):
    settings = Settings(DEFAULT_BASE_URL, "model", "mock-token", 2, 32, tmp_path)

    def handler(_request):
        return httpx.Response(401, text="mock-token")

    with LMStudio(settings, transport=httpx.MockTransport(handler)) as backend:
        with pytest.raises(BackendError, match="HTTP 401") as error:
            backend.available_models()
    assert "mock-token" not in str(error.value)


def test_lifecycle_blocks_writes_until_confirmed_completion(tmp_path):
    path = tmp_path / "memory.sqlite3"
    store = MessageStore(path)
    user = Message.new("conversation", "user", "A new message.")
    extra = Message.new("conversation", "user", "A later message.")
    supplied = [{"role": "user", "content": user.text}]

    class Backend:
        def complete(self, messages):
            sibling = MessageStore(path)
            assert messages is supplied
            assert sibling.messages("conversation") == [user]
            with pytest.raises(MemoryBlocked):
                sibling.append(extra)
            with pytest.raises(MemoryBlocked):
                answer(sibling, self, extra, messages)
            with closing(sqlite3.connect(path)) as db:
                assert db.execute("SELECT COUNT(*) FROM inference_runs").fetchone() == (0,)
            return Completion("actual-model", "stop", " Done.\n", {"completion_tokens": 8})

    completion, diagnostics = answer(store, Backend(), user, supplied)
    store.append(extra)
    first, recorded, last = store.messages("conversation")
    assert (first, last) == (user, extra)
    assert (recorded.role, recorded.text, recorded.model) == (
        "assistant",
        completion.content,
        completion.model,
    )
    with closing(sqlite3.connect(path)) as db:
        (saved,) = db.execute(
            "SELECT diagnostics FROM inference_runs WHERE id = ?", (user.id,)
        ).fetchone()
    assert json.loads(saved)["usage"] == diagnostics.usage == {"completion_tokens": 8}


@pytest.mark.parametrize("failure", [TimeoutError, ConnectionError, KeyboardInterrupt])
def test_uncertain_completion_stays_blocked_after_reopening(tmp_path, failure):
    path = tmp_path / "memory.sqlite3"
    user = Message.new("conversation", "user", "A new message.")

    class Backend:
        def complete(self, _messages):
            raise failure()

    with pytest.raises(CompletionUnknown, match="Establish backend idleness"):
        answer(MessageStore(path), Backend(), user, [{"role": user.role, "content": user.text}])
    reopened_store = MessageStore(path)
    assert reopened_store.messages("conversation") == [user]
    with pytest.raises(MemoryBlocked):
        reopened_store.append(Message.new("conversation", "user", "Later."))
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("SELECT COUNT(*) FROM inference_runs").fetchone() == (0,)
