"""Generate the fictional 26-week Almanac history for Quality Tea Leaves.

Everything here is synthetic: a made-up checkout platform, made-up incidents and
made-up numbers. Each week stores what every card measured, as a real
`almanac.py record` would. The outcomes are the trouble that arrived afterwards.
The output is checked in, so you only need to run this if you change the scenario.

Quality Tea Leaves, created by Jessica Mosley | LinkedIn: https://www.linkedin.com/in/jessmosley/ | GitHub: https://github.com/j-m-o/
"""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "skills" / "quality-tea-leaves" / "assets" / "almanac-demo"
DECK = json.loads((ROOT / "skills" / "quality-tea-leaves" / "assets" / "deck.json").read_text())
START = datetime(2026, 5, 11, tzinfo=timezone.utc)
WEEKS = 26
GRADED_AT = START + timedelta(days=7 * (WEEKS - 1) + 28)
SUBJECT = "checkout-platform (fictional)"


def ts(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def week(k):
    return START + timedelta(days=7 * k)


def series(base, marks):
    """26 weekly values: a calm baseline with marked weeks set by hand."""
    return [marks.get(k, base[k % len(base)]) for k in range(WEEKS)]


# Each card: weekly measured values (None = clouded), sample size, and the weeks after which its trouble arrived.
SCENARIO = {
    "fool": {
        "values": series([4.0, 6.0, 5.0, 7.0], {2: 15.0, 3: 18.0, 6: 12.0, 9: 14.0, 10: 21.0, 17: 16.0, 18: 13.0, 24: 19.0, 25: 22.0}),
        "sample": 24, "events": {3: "Card retries double-charged after an untested change", 10: "Gift card balance shown as zero",
                                 18: "Address form rejected valid postcodes", 25: "Promo codes applied twice at checkout"}},
    "emperor": {
        "values": series([0, 0, 0, 0], {4: 1, 8: 2, 14: 1, 19: 1, 23: 1}),
        "sample": 26, "events": {5: "Rollback after a merge that skipped required checks", 9: "Hotfix merged around review broke tax rounding",
                                 15: "Config change merged past checks took down search", 20: "Rollback of an unchecked pricing merge",
                                 24: "Emergency merge past checks broke the order summary"}},
    "hierophant": {
        "values": [None] * 6 + [14.0, 6.0, 7.0] + [None] * 3 + [11.0, 7.0, 6.0, 15.0, 5.0, 6.0] + [None] * 3 + [13.0, 6.0, 5.0, 7.0, 12.0],
        "sample": 6, "events": {7: "Refund rule shipped without the promised test", 16: "Loyalty points rule failed in production",
                                22: "Tax exemption requirement broke for business accounts", 25: "Saved cards requirement failed after release"}},
    "hermit": {
        "values": series([12.0, 14.0, 10.0, 15.0], {0: 22.0, 3: 34.0, 5: 24.0, 8: 36.0, 10: 26.0, 13: 33.0, 15: 23.0, 17: 27.0,
                                                    19: 25.0, 22: 25.0, 23: 24.0}),
        "sample": 18, "events": {4: "Inventory to cart connection returned stale stock", 9: "Payments to fraud check timed out",
                                 14: "Shipping rates connection sent the wrong currency", 24: "Cart to pricing connection dropped discounts"}},
    "hanged_man": {
        "values": series([0, 0, 0, 0], {2: 2, 6: 1, 9: 2, 15: 3, 18: 1, 22: 1}),
        "sample": 42, "events": {3: "Guest checkout failed for a day", 10: "Apple Pay journey broke on mobile",
                                 16: "Order confirmation emails stopped", 22: "the checkout outage"}},
    "flaky_tower": {
        "values": series([2.0, 1.5, 2.5, 1.8], {2: 6.5, 3: 7.0, 4: 3.5, 5: 4.0, 6: 4.2, 7: 3.8, 10: 8.0, 11: 6.0, 12: 4.5,
                                                 13: 5.5, 14: 3.2, 15: 4.8, 18: 9.0, 19: 7.5, 20: 6.0, 21: 3.6, 24: 6.2}),
        "sample": 120, "events": {3: "Tax test dismissed as flaky hid a real rounding bug", 11: "Flaky-tagged cart test was a real race",
                                  19: "Ignored flaky payment test hid a timeout bug", 25: "Retry-masked test hid a stock count bug"}},
    "moon": {
        "values": series([8.0, 10.0, 12.0, 9.0], {5: 40.0, 9: 20.0, 13: 33.0, 17: 18.0, 20: 50.0}),
        "sample": 6, "events": {6: "Customers reported failed card payments first", 9: "Customers found the broken coupon page first",
                                14: "Customers spotted wrong delivery dates first", 17: "Customers reported missing receipts first",
                                21: "Customers found the frozen basket first"}},
    "judgement": {
        "values": series([10.0, 12.0, 8.0, 14.0], {7: 30.0, 11: 25.0, 16: 28.0, 23: 35.0}),
        "sample": 12, "events": {8: "Repeat of the March payment timeout; its fix was overdue", 12: "Cache stampede returned; action still open",
                                 17: "Same DNS failover gap as June; action overdue", 24: "Duplicate order bug returned; postmortem action open"}},
}


def build():
    cards = {c["id"]: c for c in DECK["cards"]}
    readings = []
    for k in range(WEEKS):
        entry = {"as_of": ts(week(k)), "deck_version": DECK["version"], "cards": {}}
        for cid, sc in SCENARIO.items():
            v = sc["values"][k]
            if v is None:
                entry["cards"][cid] = {"state": "clouded", "missing": ["Services reporting: 2 of 9 (need 5)", "To read: link requirements to tests"]}
                continue
            prev = sc["values"][k - 1] if k else None
            t = cards[cid]["threshold"]
            state = "upright" if v > t else ("reversed" if prev is not None and prev > t else "quiet")
            entry["cards"][cid] = {"state": state, "value": v, "previous": prev, "sample": sc["sample"], "threshold": t}
        readings.append(entry)
    events, n = [], 1040
    for cid, sc in SCENARIO.items():
        for k, summary in sc["events"].items():
            n += 1
            events.append({"id": f"INC-{n}", "at": ts(week(k) + timedelta(days=3, hours=14)), "cards": [cid],
                           "summary": summary, "ref": f"incidents.json#INC-{n}"})
    events.sort(key=lambda e: e["at"])
    proposals = {"proposer": "AI proposer (Claude), reading the training weeks only", "proposals": [
        {"id": 1, "card": "flaky_tower", "change": {"threshold": {"from": 3, "to": 5}},
         "why": "The tower trembled 16 times and only 6 storms followed. Most false alarms sat between 3% and 5%; teams have learned to ignore it."},
        {"id": 2, "card": "hanged_man", "change": {"threshold": {"from": 0, "to": 1}},
         "why": "Allow one suspended journey before warning. Two of its five warnings were false alarms, both with a single journey hanging."},
        {"id": 3, "card": "hermit", "change": {"threshold": {"from": 20, "to": 30}},
         "why": "Every false alarm I can see sat between 20% and 30% untested borders; every warning that came true was above 30%."},
        {"id": 4, "card": "moon", "change": {"threshold": {"from": 25, "to": 15}},
         "why": "Both storms it slept through arrived while 15% to 25% of incidents were found by customers first."},
    ]}
    OUT.mkdir(parents=True, exist_ok=True)
    files = {
        "almanac.json": {"almanac": "Quality Tea Leaves", "subject": SUBJECT, "readings": readings},
        "outcomes.json": {"note": "Fictional. Each event is tagged with the card whose trouble it was, by that card's came_true_when rule.",
                          "events": events},
        "proposals.json": proposals,
        "manifest.json": {"subject": SUBJECT, "graded_at": ts(GRADED_AT), "weeks": WEEKS,
                          "note": "Synthetic history for the Almanac demo. No real systems, incidents or people."},
    }
    for name, data in files.items():
        (OUT / name).write_text(json.dumps(data, indent=2) + "\n")
    print(f"Wrote {len(readings)} readings and {len(events)} outcome events to {OUT}")


if __name__ == "__main__":
    build()
