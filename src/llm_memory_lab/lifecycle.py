"""Keep memory operations outside the answering inference interval."""

from dataclasses import asdict, dataclass
from time import perf_counter
from typing import Protocol

from .lm_studio import Completion
from .store import Message, MessageStore


class AnsweringBackend(Protocol):
    def complete(self, messages: list[dict[str, str]]) -> Completion: ...


class CompletionUnknown(RuntimeError):
    pass


@dataclass(frozen=True)
class RunDiagnostics:
    model: str
    finish_reason: str
    wall_seconds: float
    usage: dict | None
    timings: dict | None


def answer(
    store: MessageStore,
    backend: AnsweringBackend,
    user_message: Message,
    messages: list[dict[str, str]],
) -> tuple[Completion, RunDiagnostics]:
    if user_message.role != "user":
        raise ValueError("An answering turn requires a user source message.")
    store._start_answer(user_message)
    start = perf_counter()
    try:
        completion = backend.complete(messages)
    except (Exception, KeyboardInterrupt) as exc:
        # The committed barrier survives disconnects, interrupts, and process exits.
        # Leave the database untouched until completion or backend idleness is established.
        raise CompletionUnknown(
            f"Inference completion is unknown after {perf_counter() - start:.3f}s "
            f"({type(exc).__name__}). Establish backend idleness before recovery."
        ) from exc
    elapsed = perf_counter() - start
    diagnostics = RunDiagnostics(
        completion.model, completion.finish_reason, elapsed, completion.usage, completion.timings
    )
    assistant = (
        Message.new(user_message.conversation_id, "assistant", completion.content, completion.model)
        if completion.content is not None
        else None
    )
    store._finish_answer(user_message.id, assistant, asdict(diagnostics))
    return completion, diagnostics
