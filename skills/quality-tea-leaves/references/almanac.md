# The Almanac: rules

The Almanac checks every past reading against what actually happened, scores each card, and judges proposed threshold changes by replaying the whole history. Agents gather, rules decide, a human promotes.

## What is recorded

`almanac.py record` copies one repo reading into `almanac.json`. For each card it keeps the state and the raw measurement (`value`, `previous`, `sample`, `threshold`). Clouded cards keep their missing evidence. Because the raw value is kept, any past week can be replayed under a different threshold without the original data.

PR readings are never recorded: they read one change, not the system.

## What counts as coming true

Each graded card has a `came_true_when` rule in `assets/deck.json`. An agent tags each outcome event in `outcomes.json` with the cards whose rule it meets, and cites the record it came from.

| Card | Came true when | Guardian |
| --- | --- | --- |
| The Fool | A bug escapes in a service touched by the untested changes | |
| The Emperor | A merge that skipped checks is linked to an incident or rollback | |
| The Hierophant | A bug escapes in an area tied to a requirement without evidence | |
| The Hermit | An incident happens at an untested service connection | |
| The Hanged Man | A customer-facing incident hits a journey whose end-to-end tests were switched off | Yes |
| The Flaky Tower | A real bug shipped while its failing test was dismissed as flaky | |
| The Moon | The next incident is also found by a customer first | Yes |
| Judgement | An incident repeats a cause that has an overdue postmortem action | Yes |

Death and The Star are not graded. They describe what already happened.

Tagging is the only judgment an agent makes, so it must be traceable: every event needs an `id`, a time, the `cards` it belongs to and a `ref` to the source record. No people, ever. If an event's link to a card is unclear, leave the card off.

## Grading (window: 28 days)

For each card and each reading:

| Outcome | Rule |
| --- | --- |
| Came true (hit) | The card warned (value above threshold) and its trouble arrived within 28 days |
| False alarm | The card warned and no trouble arrived within 28 days |
| Missed | Trouble arrived that no warning in the previous 28 days foresaw. It is charged to the reading that was on watch: the latest one before the trouble |
| Quiet, and rightly so | The card did not warn and no miss was charged to it |
| Clouded | The card was withheld. Not counted. Trouble that arrives while a clouded card is on watch is listed as unseen, not charged |
| Pending | Its 28 days are not over yet. Not counted |

A warning settles early as a hit if its trouble arrives before the window ends. Events after the grading time are ignored.

## Verdicts

Checked in this order. Settings live in `deck.json` under `almanac`.

| Verdict | When |
| --- | --- |
| Often clouded | More than 40% of its readings were clouded |
| Still learning | Fewer than 8 settled readings |
| Too quiet | More than 25% of its trouble was missed |
| Too noisy | Fewer than half of its warnings came true |
| Trusted | Otherwise |

Too quiet is checked before too noisy on purpose: a missed storm costs more than a false alarm.

## Retuning

A proposal changes one card's threshold and must say why:

```json
{"proposer": "AI proposer", "proposals": [
  {"id": 1, "card": "flaky_tower", "change": {"threshold": {"from": 3, "to": 5}}, "why": "..."}]}
```

**The proposer sees training weeks only.** Give an AI proposer the output of `almanac.py train-view`, never `almanac.json` or the Almanac page. The most recent 4 settled weeks are the holdout. Only the rules open them.

`almanac.py suggest` is a plain proposer for when no AI is involved. It sees training weeks only, so it can be fooled the same way an AI can. That is the point of the holdout.

Each proposal is replayed over every recorded week and must pass every guard:

| Guard | Fails when |
| --- | --- |
| Valid | Not a graded card, not a threshold, no reason given, a negative value, or `from` does not match the current deck (stale) |
| Budget | More than 5 proposals in one run |
| Guardian | A guardian card would miss more trouble than before, anywhere in the history |
| Hidden weeks | Fewer holdout weeks would be read right |
| No regressions | Any training week read right before (came true, or quiet and right) is read wrong after (false alarm or missed) |
| Real gain | Training weeks read right do not increase |

All failed guards are reported, not just the first. A run with at least one pass ends at `AWAITING_HUMAN_PROMOTION`. Otherwise it ends at `NOTHING_TO_PROMOTE`.

These are the same guards as AI Assurance Loop (regression, hidden holdout, critical cases, budget, human promotion), applied to deck thresholds.

## The ledger

`ledger.jsonl` is append-only. Every line holds the hash of the line before it, so editing, deleting or reordering a line breaks the chain. `almanac.py verify` checks it. Promotion refuses a ledger that does not verify.

Entries: `baseline` (first run only), `run` (every judged proposal with its decision and reasons), `promotion` (who approved what, from which version to which).

## Promotion

Only a human promotes, with `--by` naming who approved it. Only passed proposals from the latest run can be promoted, one per card, and only into the deck version that run judged. The new deck gets the next minor version and a `promoted` block that points back to its ledger entry. It is written to a new file. The current deck is never overwritten.

Read with the promoted deck using `tealeaves.py read --deck deck-1.3.0.json`.

## Limits

- Only thresholds are tuned in this version. Sample sizes and windows are fixed.
- Misses are rare, so a card can look trusted for months before its first storm. Treat verdicts from under 26 weeks as early.
- The Almanac is only as honest as the outcome tagging. Review the tags, not just the scores.
- Weekly readings are assumed. More frequent readings work, but one event then counts for more warnings.
