# SEL6: unified PersonaMem result and HaluMem audit

SEL6 is the next continuation after SEL5. It unifies the precomputed MiniLM semantic
ranking with learned witness and complete-set heads and evaluates a new independent
PersonaMem-v1 population.

## PersonaMem independent result

PersonaMem-v1 32k is a new MIT-licensed source. The 128k and 1M variants share the same
personas and question texts and are not independent; only 32k was used. Five personas
were development and fifteen were sealed. The 120-question independent sample uses the
first five stock originals and a selector combining semantic candidates, a trained
witness head, and a trained complete-set head. The selector never sees the answer options.

| Arm | Before | After | Gains | Losses | Strict all-evidence | Candidate witness |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 6,000 characters | 4/120 | 9/120 | **5** | **0** | 6/120 | 120/120 |
| 8,064 matched tokens | 4/120 | 78/120 | **74** | **0** | 60/120 | 120/120 |

The matched-token arm passes the 10-gain independent bar with zero losses. The character
arm has zero losses but only five gains, so **full independent acceptance is not met**.
The PersonaMem personas are now exposed; any further candidate requires a new independent
population. The process measured 290,045,952 bytes working set, 359,940,096 bytes peak and
399,712,256 bytes private commit: below the 500 MB ceiling, above the 250 MB target.

The development split (five personas, first five stock originals) was 5/60 to 11/60
(**6/0** characters) and 5/60 to 51/60 (**46/0** tokens). The semantic-only comparison on
the same development family was 38/4 at characters and 44/0 at tokens: the trained heads
removed the character losses and added two token gains, but at a large character-gain cost.
The character failure is therefore a capacity/evidence-layout failure on long PersonaMem
messages, not a blanket zero-loss failure.

## HaluMem audit

- Medium and Long share all **20 user UUIDs** and all **3,189 distinct question texts**.
  Long is not independent and was not used. The Medium result is independent of prior
  InfiniteMem work, but not of a future Long evaluation.
- Strict incompletes: 78 per arm. 154/156 had no missing evidence in the semantic top four;
  2/156 were top-four-but-not-selected; 148/156 had no evidence in the initial stock;
  146/156 mapped at least one evidence point to an assistant turn. Capacity was not the
  dominant cause; annotation/experience identity and semantic ranking were.
- A corrected alternative mapping (up to three user-preferring turns per memory point)
  moves the exposed population from 24/42 to **30/58 characters (29/1)** and **30/59
  matched tokens (29/0)**. The strict result remains 18/0 in both arms.

## What remains

- The PersonaMem character arm is 5/0, below the 10-gain bar; the PersonaMem population is
  now exposed.
- The exposed LoCoMo seven remain 1/0 at characters and 0/0 at tokens.
- The synthetic character-budget path still uses the SEL4 provenance router.
- The complete 25,000-message unified pipeline has not been re-run end-to-end; the SEL5
  semantic stage measured 8.0 ms median, 26.0 ms P95, 29.5 ms max, 207.6 s/25,002-text
  cache build, 252.1 MB peak. The old full pipeline was 1,117 ms median / 1,693 ms P95.
- No production integration, Git operation, protected Set B access, paid resource or
  answering-model call was made.

Exact receipts: `outputs/context-selection-development/personamem-freeze.json`,
`personamem-independent-sel6-results.json`, `halumem-independent-sel5-results.json`,
`halumem-independent-alt.log`, and `archive-semantic-sel5-results.json`.
