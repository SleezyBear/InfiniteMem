"""Run the paired CPU profile with additional prompts that exercise episode repair."""

import sys
from functools import partial

from research.context_repair.tools.count_only_qwen import DEFAULT, CountOnlyCapacity

from . import engine
from . import profile_paired_25k as paired
from .bounded_runtime import BoundedRuntime, FastStockRuntime
from .live_episode_selector import select_with_repairs

EPISODE_PROMPTS = (
    "Which city did the first speaker visit, and where did they go?",
    "Why did the second speaker switch services?",
    "Which film did the first speaker like when asked if they had watched it?",
    "How many times did I visit the city?",
    "Where did the second speaker go to watch the game?",
    "What did the first speaker use as a child?",
)


def main():
    original_variants, original_selector = paired.variants, paired.select_originals
    original_capacity, original_runtime = paired.CachedCapacity, engine.Runtime
    arguments = list(sys.argv)
    if "--mapped-counter" in sys.argv:
        sys.argv.remove("--mapped-counter")
        paired.CachedCapacity = partial(
            CountOnlyCapacity, DEFAULT.with_name("qwen-count-only-mapped"),
        )
    elif "--count-only" in sys.argv:
        sys.argv.remove("--count-only")
        paired.CachedCapacity = CountOnlyCapacity
    if "--bound-token-fragments" in sys.argv:
        sys.argv.remove("--bound-token-fragments")
        engine.Runtime = BoundedRuntime
    if "--fast-token-stock" in sys.argv:
        sys.argv.remove("--fast-token-stock")
        engine.Runtime = FastStockRuntime

    def select(engine, frame, bank, stock, capacity, semantic, heads, *, first_person, **kwargs):
        if not first_person:
            raise ValueError("Episode profiling requires first-person attribution")
        return select_with_repairs(engine, frame, bank, stock, capacity, semantic, heads, **kwargs)

    paired.variants = lambda: [*original_variants()[:24], *EPISODE_PROMPTS]
    paired.select_originals = select
    try:
        paired.main()
    finally:
        paired.variants, paired.select_originals = original_variants, original_selector
        paired.CachedCapacity, sys.argv[:] = original_capacity, arguments
        engine.Runtime = original_runtime


if __name__ == "__main__":
    main()
