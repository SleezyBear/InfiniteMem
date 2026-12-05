"""Measure model co-residency without running the existing embedding model."""

from iteration22_perf import check_ram, peak, rss, timed
from iteration29_run import save
from iteration48 import OUT
from iteration48_model import BATCH, Extractor

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration10 import require
from llm_memory_lab.semantic import MiniLM


def main():
    protocol = OUT / "protocol.json"
    path = OUT / "model-residency.json"
    pin = digest(protocol)
    if path.exists():
        require(read(path)["protocol"] == pin, "Model resource measurement is from a different run")
        return
    starting_rss = rss()
    minilm, base = timed(MiniLM)
    check_ram()
    qa, both = timed(Extractor)
    check_ram()
    require(qa.manifest == read(protocol)["model"], "Resource probe model differs from the pilot")
    question = "Where did the technician leave the original key?"
    passages = [
        ("The center window is open. " * 50)
        + f"The technician left the original key in drawer {n} after locking up."
        for n in range(BATCH)
    ]
    _, qa_timing = qa.predict(question, passages, check_ram)
    check_ram()
    save(
        path,
        {
            "protocol": pin,
            "initial_working_set_bytes": starting_rss,
            "minilm_signature": minilm.signature,
            "existing_model_loaded": base,
            "both_models_loaded": both,
            "qa_only_warm_batch": qa_timing,
            "peak_bytes": peak(),
            "working_set_bytes": rss(),
        },
    )


if __name__ == "__main__":
    main()
