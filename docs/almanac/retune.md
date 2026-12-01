# The Leaves Retune Themselves: checkout-platform (fictional)

Status: **AWAITING_HUMAN_PROMOTION**. The AI may propose. The rules decide. Only a human promotes.

Proposals came from: AI proposer (Claude), reading the training weeks only. 4 recent weeks were hidden from the proposer.

## 1. The Flaky Tower: 3 to 5 (Passed, awaiting a human)

*Why:* The tower trembled 16 times and only 6 storms followed. Most false alarms sat between 3% and 5%; teams have learned to ignore it.

| Replayed over 22 weeks | Now | Proposed |
| --- | --- | --- |
| Warnings that came true | 6 | 6 |
| False alarms | 10 | 2 |
| Trouble missed | 0 | 0 |
| Hidden weeks right (4) | 4 | 4 |

- Pass: The 4 hidden weeks held: 4 right before, 4 now
- Pass: No week it read correctly before is read wrongly now
- Pass: 12 weeks read right before, 20 now

## 2. The Hanged Man: 0 to 1 (Rejected by the rules)

*Why:* Allow one suspended journey before warning. Two of its five warnings were false alarms, both with a single journey hanging.

| Replayed over 22 weeks | Now | Proposed |
| --- | --- | --- |
| Warnings that came true | 3 | 3 |
| False alarms | 2 | 0 |
| Trouble missed | 0 | 0 |
| Hidden weeks right (4) | 4 | 3 |

- Fail: A guardian card may never miss more to look tidier: it would have stayed silent before the checkout outage on October 15
- Fail: The hidden weeks fell from 4 right to 3
- Pass: No week it read correctly before is read wrongly now
- Pass: 20 weeks read right before, 22 now

## 3. The Hermit: 20 to 30 (Rejected by the rules)

*Why:* Every false alarm I can see sat between 20% and 30% untested borders; every warning that came true was above 30%.

| Replayed over 22 weeks | Now | Proposed |
| --- | --- | --- |
| Warnings that came true | 3 | 3 |
| False alarms | 6 | 0 |
| Trouble missed | 0 | 0 |
| Hidden weeks right (4) | 4 | 3 |

- Fail: The hidden weeks fell from 4 right to 3
- Pass: No week it read correctly before is read wrongly now
- Pass: 16 weeks read right before, 22 now

## 4. The Moon: 25 to 15 (Passed, awaiting a human)

*Why:* Both storms it slept through arrived while 15% to 25% of incidents were found by customers first.

| Replayed over 22 weeks | Now | Proposed |
| --- | --- | --- |
| Warnings that came true | 3 | 5 |
| False alarms | 0 | 0 |
| Trouble missed | 2 | 0 |
| Hidden weeks right (4) | 4 | 4 |

- Pass: A guardian card: it misses no more trouble than before
- Pass: The 4 hidden weeks held: 4 right before, 4 now
- Pass: No week it read correctly before is read wrongly now
- Pass: 20 weeks read right before, 22 now

## To promote

Nothing changes the deck by itself. If you agree:

```
python almanac.py promote --ledger ledger.jsonl --ids 1,4 --by "your name" --out deck-1.3.0.json
```

Ledger: 2 entries, hash-chained. Check with `almanac.py verify`.
