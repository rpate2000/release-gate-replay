# Release Gate Replay

[Open interactive demo](https://rydham-ops-dec21.vercel.app/release-gate-replay) · [Design notes](DESIGN.md)

![Rendered dashboard preview](preview.png)

**Decision:** does the review board have enough UAT evidence to consider sign-off now? This is an eligibility model, not proof of sign-off. All releases, test cases, states and outcomes are synthetic, not an employer system or policy recommendation.

## Findings

Across the same 500,000 simulated releases, initial QA holds 317,845. After retest, strict policy holds 134,995 while documented-waiver policy holds 88,649. Following a synthetic regression, those hold counts rise to 239,007 and 202,756. At retest, 71,479 releases have an unresolved failure; at the last snapshot 189,293 have a failure or reopening. Waiver acceptance never changes a waiver to a pass. Counts of hold reasons overlap and should not be added.

## Reproduce

Python 3 with NumPy (requirements.txt). Run `python build.py` for compact decisions.json, or `python build.py --csv gate-facts.csv` to stream the large event file. Run `python verify.py` for the scalar cross-check and uniqueness audit: this loops over the full universe and may take several seconds.

Grain: one test-state observation per release, test and checkpoint. 500,000 releases × four control tests × three distinct review checkpoints = 6,000,000 event facts. State carries forward when no change was observed; repeated state is evidence at a different checkpoint, not a repeated key. Grain uniqueness: event_id = (release_id−1)×12 + snapshot_index×4 + test_id (snapshot index 0–2, test ID 1–4). Cohort assigned by release index modulo 3. Seed 421 and deterministic integer mixing support reproducible results. See build.py for exact thresholds; they are modeling assumptions and not historical rates. Empty scopes are not emitted.

### Model and UI contract

A failing test can pass retest or be waived. A cleared test can later reopen. Under strict policy any waiver blocks approval; under documented-waiver policy a waiver only clears the waiver check with documented evidence. Failure/reopening blocks eligibility in either policy. No sign-off workflow or authentication is simulated.

decisions.json includes event_count, release_count, seed, ordered scenarios, policies, cohorts, per-snapshot event_counts, results and illustrative examples. Each result covers one scenario/policy/cohort and reports releases, eligible, held, open_failures and unapproved_waivers in units of releases; open_failures includes reopens. Examples include scenario, release, cohort and evidence at the test level (test ID and purpose, state, documented-waiver boolean). Examples are for illustration and are not a representative sample or an exhaustive drill-down.

