# The Almanac: checkout-platform (fictional)

*The leaves are read once more, this time by what came to pass. Of 60 warnings, 40 came true. The Emperor has never cried wolf; the Flaky Tower cries it often; the Moon slept through two storms.*

26 weekly readings from May 11, 2026 to Nov 2, 2026, each checked 28 days later. Graded Nov 30, 2026 with deck 1.2.0.

| Card | Verdict | Came true | False alarms | Missed | Clouded | Quiet and right |
| --- | --- | --- | --- | --- | --- | --- |
| The Fool | Trusted | 8 of 9 | 1 | 0 | 0 | 17 |
| The Emperor | Trusted | 5 of 5 | 0 | 0 | 0 | 21 |
| The Hierophant | Often Clouded | 4 of 5 | 1 | 0 | 12 | 9 |
| The Hermit | Too Noisy | 5 of 11 | 6 | 0 | 0 | 15 |
| The Hanged Man (guardian) | Trusted | 4 of 6 | 2 | 0 | 0 | 20 |
| The Flaky Tower | Too Noisy | 7 of 17 | 10 | 0 | 0 | 9 |
| The Moon (guardian) | Too Quiet | 3 of 3 | 0 | 2 | 0 | 21 |
| Judgement (guardian) | Trusted | 4 of 4 | 0 | 0 | 0 | 22 |

Totals: 40 came true, 20 false alarms, 2 missed, 12 clouded.

## What counts as coming true

- **The Fool:** A bug escapes in a service touched by the untested changes.
- **The Emperor:** A merge that skipped checks is linked to an incident or rollback.
- **The Hierophant:** A bug escapes in an area tied to a requirement without evidence.
- **The Hermit:** An incident happens at an untested service connection.
- **The Hanged Man:** A customer-facing incident hits a journey whose end-to-end tests were switched off.
- **The Flaky Tower:** A real bug shipped while its failing test was dismissed as flaky.
- **The Moon:** The next incident is also found by a customer first.
- **Judgement:** An incident repeats a cause that has an overdue postmortem action.

Death and the Star are not graded: they look backward.

> Advisory only. A human reviews the Almanac before it is shared or acted on.
