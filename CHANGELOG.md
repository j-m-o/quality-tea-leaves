# Changelog

## 1.2.0 (2026-12-01)

- **The Almanac.** `almanac.py record` saves each repo reading with its raw measurements. `grade` checks every warning against real outcomes within 28 days: came true, false alarm, missed (charged to the reading on watch), quiet and right, clouded or pending. Each card gets a verdict: Trusted, Too noisy, Too quiet, Often clouded or Still learning.
- **The leaves retune themselves.** `judge` replays proposed threshold changes over the whole history. Guards: valid and current, budget of five, guardian cards may never miss more, hidden holdout weeks, no regressions, real gain. Runs end at `AWAITING_HUMAN_PROMOTION`.
- **Proposers see training weeks only.** `train-view` is what an AI proposer reads. `suggest` is a plain deterministic proposer with the same blind spot.
- **Ledger and promotion.** Append-only, hash-chained `ledger.jsonl` with `verify`. `promote` needs a named approver, writes a new deck file with the next minor version, and refuses rejected proposals, stale decks and tampered ledgers.
- **Deck 1.2.0.** Each card carries its `came_true_when` rule and guardian flag (The Hanged Man, The Moon, Judgement). Readings now keep each card's raw measurement. `tealeaves.py --deck` reads with a promoted deck.
- **Pages.** `almanac.html` and `retune.html` in the Tea Leaves style, plus Markdown. A fictional 26-week demo history.
- 36 new tests.

## 1.1.0 (2026-11-11)

- **PR mode.** `tealeaves.py pr` and `demo-pr`. The Fool and The Emperor read the pull request (untested source files it changes, required checks not passing); every other card reads the repo.
- **PR comment.** `comment.md`: one advisory comment with the spread, a folded full deck and a provenance table. Edited in place on every push.
- **GitHub Action.** `action.yml` with a collector (PR files, check runs, optional lcov) and a poster (single sticky comment, fork PRs go to the workflow summary, no `pull_request_target`). Example workflow in `examples/`.
- **Gathering guide.** How an agent fills the data contract from GitHub, mabl, Jira, Sentry and Honeycomb: raw records only, read-only, no people, provenance per file. Jira and Slack destinations documented, not built.
- **Data contract checker.** `check_data.py`. Malformed files are set aside and their cards cloud with a reason.
- **Provenance.** `manifest.json` records the connector, query, time and record count for each file; readings carry it through.

## 1.0.0 (2026-11-11)

- Ten-card deck, deterministic rules, three-card spread, SVG cards, HTML and Markdown readings, synthetic demo, agent definition, tests and CI.
