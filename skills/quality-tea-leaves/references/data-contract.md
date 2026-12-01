# Data contract

Put these JSON files in one folder and pass it with `--data`. Every file is optional: a card whose source is missing is clouded, not guessed. Timestamps are ISO 8601 in UTC (`2026-11-10T00:00:00Z`). See `assets/demo/` for a complete fictional example.

## manifest.json

```json
{"subject": "checkout-platform", "release": "4.3", "as_of": "2026-11-10T00:00:00Z"}
```

`as_of` fixes the reading time so readings are reproducible. Without it the script reads at the current time (or `--as-of`).

Optional `provenance` records where each file came from (see `gathering.md`):

```json
{"provenance": {"slo_alerts": {"connector": "Honeycomb", "query": "SLO burn, 28-day window", "pulled_at": "...", "records": 2}}}
```

## pr.json (PR mode)

```json
{"number": 4152, "title": "...", "url": "...", "head_sha": "9f3c2ab", "base": "main",
 "files": ["src/cart/legacy_tax.py", "tests/cart/test_service.py"],
 "checks": [{"name": "security-scan", "required": true, "conclusion": "skipped"}]}
```

`conclusion` is the check run's conclusion (`success`, `failure`, `skipped`, `cancelled`, `timed_out`, `neutral`) or `null` while running. Test files, docs and non-code files are ignored when looking for untested changes. Leave the author out.

## ci_runs.json

```json
{
  "runs": [
    {"id": "run-0001", "branch": "main", "commit": "a1b2c3", "started_at": "...", "tests_total": 1204,
     "flaky_failures": ["test_cart_total_a"], "real_failures": [],
     "e2e": {"total": 86, "passed": 84, "failed": 0, "skipped": 2}}
  ],
  "e2e_quarantine": [{"test": "e2e_guest_checkout_card", "critical_path": true, "since": "..."}]
}
```

A flaky failure is a test that failed and then passed on rerun of the same commit. Most CI tools can export this; the Flaky Test Investigator skill produces it.

## pull_requests.json

```json
{"pull_requests": [{"number": 4101, "merged_at": "...", "author": "someone", "files": ["src/cart/api.py"],
  "checks_bypassed": false, "bypass_method": null}]}
```

`author` may be present in exports. The reading never prints it.

## coverage.json

```json
{"generated_at": "...", "files": {"src/cart/api.py": true, "src/cart/legacy_tax.py": false}}
```

A file is covered if any test exercises it. Files missing from the map count as uncovered.

## incidents.json

```json
{"incidents": [{"id": "INC-01", "opened_at": "...", "severity": "SEV2", "service": "checkout",
  "detected_by": "alert", "escaped_defect": true,
  "postmortem": {"actions": [{"id": "ACT-01", "due": "...", "done": false, "owner_team": "checkout"}]}}]}
```

`detected_by` is `alert` or `customer`. Action owners are teams, not people.

## requirements.json

```json
{"exported_at": "...", "services_total": 9, "services_reporting": 2,
 "requirements": [{"id": "REQ-101", "service": "checkout", "text": "...", "linked_tests": ["e2e_guest_checkout_card"],
   "last_result": "passed"}]}
```

## service_map.json

```json
{"services": ["web", "checkout"], "edges": [{"from": "web", "to": "checkout", "integration_tests": 6, "contract_tests": 2}]}
```

## slo_alerts.json

```json
{"slos": [{"name": "checkout-availability", "service": "checkout", "window_days": 28,
  "burn_rate": {"current": 0.8, "previous": 3.1}, "budget_remaining_pct": {"current": 64, "previous": 9}}],
 "alerts": [{"name": "checkout-5xx-rate", "muted": false}]}
```

`alerts` is read in v1.1 by The Devil (silenced alerts).

## The Almanac

These two files live outside the data folder. They build up over time.

### almanac.json

Written by `almanac.py record`. Do not write it by hand.

```json
{"almanac": "Quality Tea Leaves", "subject": "checkout-platform",
 "readings": [{"as_of": "2026-11-02T00:00:00Z", "deck_version": "1.2.0",
   "cards": {"flaky_tower": {"state": "upright", "value": 6.2, "previous": 3.6, "sample": 120, "threshold": 3},
             "hierophant": {"state": "clouded", "missing": ["Services reporting: 2 of 9 (need 5)"]}}}]}
```

### outcomes.json

Written by an agent from incidents, bugs and rollbacks, following `references/almanac.md`. Checked by `check_data.py` before grading.

```json
{"events": [{"id": "INC-1074", "at": "2026-10-15T14:00:00Z", "cards": ["hanged_man"],
  "summary": "Checkout outage", "ref": "incidents.json#INC-1074"}]}
```

`cards` lists every card whose `came_true_when` rule the event meets. `ref` points to the source record. Summaries describe systems, never people.
