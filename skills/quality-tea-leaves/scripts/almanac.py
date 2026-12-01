"""The Almanac: Quality Tea Leaves grades its own readings and proposes better thresholds.

Every saved reading keeps each card's raw measurement. Later, real outcomes
(incidents, escaped bugs, rollbacks) show which warnings came true. The Almanac
scores every card, and a retune loop tests proposed threshold changes by
replaying the whole history. The rules decide which proposals pass. Only a
human promotes a change into a new deck.

Read-only toward your systems. No network. Same inputs, same results.

Usage:
  python almanac.py demo [--out DIR]
  python almanac.py record --reading reading.json --almanac almanac.json
  python almanac.py grade --almanac almanac.json --outcomes outcomes.json [--as-of T] [--deck D] [--out DIR]
  python almanac.py train-view --almanac almanac.json --outcomes outcomes.json [--as-of T] [--deck D]
  python almanac.py suggest --almanac almanac.json --outcomes outcomes.json [--as-of T] [--deck D] [--out proposals.json]
  python almanac.py judge --proposals proposals.json --almanac almanac.json --outcomes outcomes.json --ledger ledger.jsonl [--out DIR]
  python almanac.py promote --ledger ledger.jsonl --ids 1,4 --by "who approved" [--deck D] --out deck-next.json
  python almanac.py verify --ledger ledger.jsonl

Quality Tea Leaves, created by Jessica Mosley | LinkedIn: https://www.linkedin.com/in/jessmosley/ | GitHub: https://github.com/j-m-o/
"""
import argparse
import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
SKILL_DIR = SCRIPTS.parent
DECK_PATH = SKILL_DIR / "assets" / "deck.json"
DEMO_DIR = SKILL_DIR / "assets" / "almanac-demo"
CORRECT = {"hit", "calm"}
WRONG = {"false_alarm", "miss"}
MIN_GAIN = 2  # suggest ignores changes that fix only one week; one week is noise
GUARD_ORDER = ["budget", "invalid", "guardian", "holdout", "regression", "no_gain"]
VERDICTS = {
    "trusted": "TRUSTED",
    "noisy": "TOO NOISY",
    "quiet": "TOO QUIET",
    "clouded": "OFTEN CLOUDED",
    "learning": "STILL LEARNING",
}


class AlmanacError(Exception):
    pass


def parse_ts(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def stamp(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def load_json(path):
    return json.loads(Path(path).read_text())


def graded_cards(deck):
    return [c for c in deck["cards"] if c.get("almanac", {}).get("graded")]


# ---------------------------------------------------------------- recording

def record(almanac, reading):
    """Append one repo reading's measurements. PR readings are not recorded: they read one change, not the system."""
    if reading.get("pr"):
        raise AlmanacError("PR readings are not recorded in the Almanac; record repo readings only")
    almanac = almanac or {"almanac": "Quality Tea Leaves", "subject": reading["subject"], "readings": []}
    if almanac["subject"] != reading["subject"]:
        raise AlmanacError(f"This Almanac is for {almanac['subject']}, not {reading['subject']}")
    if any(r["as_of"] == reading["as_of"] for r in almanac["readings"]):
        raise AlmanacError(f"A reading as of {reading['as_of']} is already recorded")
    cards = {}
    for c in reading["cards"]:
        if c["state"] == "clouded":
            cards[c["id"]] = {"state": "clouded", "missing": c.get("missing", [])}
        elif c.get("measured"):
            cards[c["id"]] = {"state": c["state"], **c["measured"]}
    almanac["readings"].append({"as_of": reading["as_of"], "deck_version": reading["deck_version"], "cards": cards})
    almanac["readings"].sort(key=lambda r: r["as_of"])
    return almanac


# ---------------------------------------------------------------- grading

def warns(entry, threshold):
    """Replay one stored measurement under a threshold: None when clouded, else whether the card warns."""
    if entry is None or entry["state"] == "clouded" or entry.get("value") is None:
        return None
    return entry["value"] > threshold


def grade_card(card_id, readings, events, threshold, window_days, graded_at):
    """Grade every reading of one card. Returns (rows, event_status).

    A warning came true (hit) when the card's trouble arrives within the window.
    A warning with no trouble by the end of the window is a false alarm.
    Trouble that no warning in the window foresaw is a miss, charged to the
    reading that was on watch when it arrived. A clouded reading on watch is
    not charged; that trouble is counted as unseen.
    """
    w = timedelta(days=window_days)
    mine = sorted((e for e in events if card_id in e["cards"] and parse_ts(e["at"]) <= graded_at), key=lambda e: e["at"])
    rows = []
    for r in readings:
        t = parse_ts(r["as_of"])
        entry = r["cards"].get(card_id)
        rows.append({"as_of": r["as_of"], "t": t, "warn": warns(entry, threshold),
                     "value": None if entry is None else entry.get("value"), "events": [], "outcome": None})
    status = {}
    for e in mine:
        at = parse_ts(e["at"])
        seers = [row for row in rows if row["warn"] and row["t"] < at <= row["t"] + w]
        for row in seers:
            row["events"].append(e["id"])
        if seers:
            status[e["id"]] = "foreseen"
            continue
        watch = [row for row in rows if row["t"] < at]
        if not watch or at - watch[-1]["t"] > w:
            status[e["id"]] = "before_almanac"
            continue
        on_watch = watch[-1]
        if on_watch["warn"] is None:
            status[e["id"]] = "unseen"
        else:
            status[e["id"]] = "missed"
            on_watch["events"].append(e["id"])
            on_watch["outcome"] = "miss"
    for row in rows:
        settled = row["t"] + w <= graded_at
        if row["warn"] is None:
            row["outcome"] = "clouded"
        elif row["warn"]:
            row["outcome"] = "hit" if row["events"] else ("false_alarm" if settled else "pending")
        elif row["outcome"] != "miss":
            row["outcome"] = "calm" if settled else "pending"
        del row["t"]
    return rows, status


def holdout_weeks(readings, window_days, graded_at, weeks):
    """The most recent settled weeks. A proposer never sees them; only the rules do."""
    settled = [r["as_of"] for r in readings if parse_ts(r["as_of"]) + timedelta(days=window_days) <= graded_at]
    return set(settled[-weeks:]) if weeks else set()


def tally(rows, only=None):
    keys = ("hit", "false_alarm", "miss", "calm", "clouded", "pending")
    counts = {k: 0 for k in keys}
    for row in rows:
        if only is None or row["as_of"] in only:
            counts[row["outcome"]] += 1
    counts["correct"] = counts["hit"] + counts["calm"]
    counts["wrong"] = counts["false_alarm"] + counts["miss"]
    return counts


def verdict(counts, cfg):
    graded = counts["correct"] + counts["wrong"]
    looked = graded + counts["clouded"]
    if looked and counts["clouded"] / looked > cfg["clouded_above"]:
        return "clouded"
    if graded < cfg["min_graded"]:
        return "learning"
    trouble = counts["hit"] + counts["miss"]
    if trouble and counts["miss"] / trouble > cfg["quiet_above"]:
        return "quiet"
    warned = counts["hit"] + counts["false_alarm"]
    if warned and counts["hit"] / warned < cfg["noisy_below"]:
        return "noisy"
    return "trusted"


def context(deck, almanac, outcomes, as_of):
    import check_data
    problems = check_data.check("outcomes", outcomes)
    if problems:
        raise AlmanacError("outcomes.json fails the data contract: " + "; ".join(problems))
    cfg = deck["almanac"]
    graded_at = parse_ts(as_of) if as_of else datetime.now(timezone.utc).replace(microsecond=0)
    readings = sorted(almanac["readings"], key=lambda r: r["as_of"])
    if not readings:
        raise AlmanacError("The Almanac has no readings yet")
    hold = holdout_weeks(readings, cfg["window_days"], graded_at, cfg["holdout_weeks"])
    return cfg, graded_at, readings, outcomes.get("events", []), hold


NUMBERS = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]


def spoken(n):
    return NUMBERS[n] if n < len(NUMBERS) else str(n)


def mid(name):
    """A card name inside a sentence: 'the Flaky Tower', not 'The Flaky Tower'."""
    return "the" + name[3:] if name.startswith("The ") else name


def headline(cards, totals):
    warned = totals["hit"] + totals["false_alarm"]
    parts = [f"The leaves are read once more, this time by what came to pass. Of {warned} warnings, {totals['hit']} came true."]
    clean = [c for c in cards if c["verdict"] == "trusted" and c["counts"]["false_alarm"] == 0 and c["counts"]["hit"]]
    noisy = sorted((c for c in cards if c["verdict"] == "noisy"), key=lambda c: -c["counts"]["false_alarm"])
    quiet = sorted((c for c in cards if c["verdict"] == "quiet"), key=lambda c: -c["counts"]["miss"])
    lines = []
    if clean:
        best = max(clean, key=lambda c: c["counts"]["hit"])
        lines.append(f"{best['name']} has never cried wolf")
    if noisy:
        lines.append(f"{mid(noisy[0]['name']) if lines else noisy[0]['name']} cries it often")
    if quiet:
        n = quiet[0]["counts"]["miss"]
        name = mid(quiet[0]["name"]) if lines else quiet[0]["name"]
        lines.append(f"{name} slept through {'one storm' if n == 1 else f'{spoken(n)} storms'}")
    if lines:
        parts.append("; ".join(lines) + ".")
    return " ".join(parts)


def scorecard(deck, almanac, outcomes, as_of=None):
    cfg, graded_at, readings, events, hold = context(deck, almanac, outcomes, as_of)
    cards = []
    for card in graded_cards(deck):
        rows, status = grade_card(card["id"], readings, events, card["threshold"], cfg["window_days"], graded_at)
        counts = tally(rows)
        cards.append({
            "id": card["id"], "numeral": card["numeral"], "name": card["name"], "signal": card["signal"],
            "threshold": card["threshold"], "unit": card.get("unit", ""), "guardian": card["almanac"]["guardian"],
            "came_true_when": card["almanac"]["came_true_when"], "counts": counts,
            "verdict": verdict(counts, cfg), "weeks": [{"as_of": r["as_of"], "outcome": r["outcome"], "value": r["value"],
                                                         "events": r["events"]} for r in rows],
            "unseen": sorted(k for k, v in status.items() if v == "unseen"),
        })
    totals = {k: sum(c["counts"][k] for c in cards) for k in ("hit", "false_alarm", "miss", "calm", "clouded", "pending")}
    return {
        "almanac": "Quality Tea Leaves", "subject": almanac["subject"], "deck_version": deck["version"],
        "graded_at": stamp(graded_at), "window_days": cfg["window_days"], "weeks": len(readings),
        "first": readings[0]["as_of"], "last": readings[-1]["as_of"], "holdout": sorted(hold),
        "not_graded": [c["name"] for c in deck["cards"] if not c.get("almanac", {}).get("graded")],
        "headline": headline(cards, totals), "totals": totals, "cards": cards,
        "events": {e["id"]: {"at": e["at"], "summary": e.get("summary", ""), "ref": e.get("ref", "")} for e in events},
        "short_history": len(readings) < 26,
        "review": {"status": "pending_human_review", "note": "Advisory only. A human reviews the Almanac before it is shared or acted on."},
    }


def train_view(deck, almanac, outcomes, as_of=None):
    """What a proposer may see: every card graded on training weeks only. The holdout weeks are left out entirely."""
    card = scorecard(deck, almanac, outcomes, as_of)
    hold = set(card["holdout"])
    for c in card["cards"]:
        c["weeks"] = [w for w in c["weeks"] if w["as_of"] not in hold]
        c["counts"] = tally(c["weeks"])
    card["holdout"] = f"{len(hold)} weeks withheld"
    card.pop("headline")
    card.pop("totals")
    return card


# ---------------------------------------------------------------- retuning

def evaluate(proposal, deck, cfg, readings, events, hold, graded_at):
    """Decide one proposal by replaying history. Returns the result with every guard that failed."""
    by_id = {c["id"]: c for c in deck["cards"]}
    card = by_id.get(proposal.get("card"))
    out = {"id": proposal.get("id"), "card": proposal.get("card"), "name": card["name"] if card else proposal.get("card"),
           "why": proposal.get("why", ""), "failed": []}
    change = (proposal.get("change") or {}).get("threshold") or {}
    out["from"], out["to"] = change.get("from"), change.get("to")
    problems = []
    if card is None or not card.get("almanac", {}).get("graded"):
        problems.append("not a graded card")
    if set(proposal.get("change") or {}) - {"threshold"}:
        problems.append("only thresholds can be tuned in this version")
    if not isinstance(out["to"], (int, float)) or out["to"] < 0:
        problems.append("the new threshold must be a number of zero or more")
    if card is not None and out["from"] != card.get("threshold"):
        problems.append(f"proposal is stale: the deck threshold is {card.get('threshold')}, not {out['from']}")
    if out["from"] == out["to"]:
        problems.append("nothing changes")
    if not out["why"].strip():
        problems.append("every proposal must say why")
    if problems:
        out["failed"].append({"guard": "invalid", "detail": "; ".join(problems)})
        out["decision"] = "rejected"
        return out
    w = cfg["window_days"]
    before_rows, before_status = grade_card(card["id"], readings, events, out["from"], w, graded_at)
    after_rows, after_status = grade_card(card["id"], readings, events, out["to"], w, graded_at)
    train = {r["as_of"] for r in before_rows} - hold
    b_train, a_train = tally(before_rows, train), tally(after_rows, train)
    b_hold, a_hold = tally(before_rows, hold), tally(after_rows, hold)
    b_all, a_all = tally(before_rows), tally(after_rows)
    out["before"] = {"train": b_train, "holdout": b_hold, "all": b_all}
    out["after"] = {"train": a_train, "holdout": a_hold, "all": a_all}
    out["train_weeks"], out["holdout_weeks"] = len(train), len(hold)
    ev = {e["id"]: e for e in events}
    newly_missed = sorted((k for k, v in after_status.items() if v == "missed" and before_status.get(k) != "missed"),
                          key=lambda k: ev[k]["at"])
    if card["almanac"]["guardian"] and a_all["miss"] > b_all["miss"]:
        first = ev[newly_missed[0]] if newly_missed else None
        detail = "A guardian card may never miss more to look tidier"
        if first:
            when = parse_ts(first["at"])
            detail += f": it would have stayed silent before {first.get('summary') or first['id']} on {when:%B} {when.day}"
        out["failed"].append({"guard": "guardian", "detail": detail, "events": newly_missed})
    if a_hold["correct"] < b_hold["correct"]:
        out["failed"].append({"guard": "holdout", "detail": f"The hidden weeks fell from {b_hold['correct']} right to {a_hold['correct']}"})
    broke = [r["as_of"] for r, s in zip(before_rows, after_rows)
             if r["as_of"] in train and r["outcome"] in CORRECT and s["outcome"] in WRONG]
    if broke:
        out["failed"].append({"guard": "regression", "detail": f"{len(broke)} week(s) read correctly before are read wrongly now",
                              "weeks": broke})
    if a_train["correct"] <= b_train["correct"]:
        out["failed"].append({"guard": "no_gain", "detail": "No week is read better"})
    out["newly_missed"] = newly_missed
    out["decision"] = "rejected" if out["failed"] else "passed"
    return out


def judge(proposals, deck, almanac, outcomes, as_of=None):
    cfg, graded_at, readings, events, hold = context(deck, almanac, outcomes, as_of)
    items = proposals.get("proposals", [])
    results = []
    for i, p in enumerate(items):
        p = {**p, "id": p.get("id", i + 1)}
        if i >= cfg["max_proposals"]:
            results.append({"id": p["id"], "card": p.get("card"), "name": p.get("card"), "why": p.get("why", ""),
                            "from": None, "to": None, "decision": "rejected",
                            "failed": [{"guard": "budget", "detail": f"Only {cfg['max_proposals']} proposals are judged per run"}]})
            continue
        results.append(evaluate(p, deck, cfg, readings, events, hold, graded_at))
    for r in results:
        r["failed"].sort(key=lambda f: GUARD_ORDER.index(f["guard"]))
    passed = [r for r in results if r["decision"] == "passed"]
    return {
        "deck_version": deck["version"], "graded_at": stamp(graded_at), "proposer": proposals.get("proposer", "unnamed"),
        "holdout": sorted(hold), "results": results,
        "status": "AWAITING_HUMAN_PROMOTION" if passed else "NOTHING_TO_PROMOTE",
        "rule": "The AI may propose. The rules decide. Only a human promotes.",
    }


def suggest(deck, almanac, outcomes, as_of=None):
    """A plain, deterministic proposer. It sees training weeks only and offers the single best threshold per card
    that removes wrong readings without breaking a right one. It cannot see the holdout, so it can still be fooled."""
    cfg, graded_at, readings, events, hold = context(deck, almanac, outcomes, as_of)
    out = []
    for card in graded_cards(deck):
        values = sorted({r["cards"][card["id"]]["value"] for r in readings
                         if r["cards"].get(card["id"], {}).get("value") is not None})
        base_rows, _ = grade_card(card["id"], readings, events, card["threshold"], cfg["window_days"], graded_at)
        train = {r["as_of"] for r in base_rows} - hold
        base = tally(base_rows, train)
        best = None
        for v in values:
            if v == card["threshold"]:
                continue
            rows, _ = grade_card(card["id"], readings, events, v, cfg["window_days"], graded_at)
            score = tally(rows, train)
            broke = any(a["outcome"] in CORRECT and b["outcome"] in WRONG for a, b in zip(base_rows, rows) if a["as_of"] in train)
            if not broke and score["correct"] >= base["correct"] + MIN_GAIN and (best is None or score["correct"] > best[1]["correct"]):
                best = (v, score)
        if best:
            v, score = best
            out.append({"card": card["id"], "change": {"threshold": {"from": card["threshold"], "to": v}},
                        "why": f"On the weeks I can see, {card['name']} reads {score['correct']} right instead of {base['correct']}."})
    for i, p in enumerate(out):
        p["id"] = i + 1
    return {"proposer": "almanac.py suggest (training weeks only)", "proposals": out}


# ---------------------------------------------------------------- ledger

def _hash(entry):
    body = {k: v for k, v in entry.items() if k != "hash"}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


def read_ledger(path):
    path = Path(path)
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def append(path, entry):
    """Append-only, hash-chained. Each line carries the hash of the one before it, so edits show."""
    rows = read_ledger(path)
    entry = {"seq": len(rows) + 1, **entry, "prev": rows[-1]["hash"] if rows else None}
    entry["hash"] = _hash(entry)
    with Path(path).open("a") as f:
        f.write(json.dumps(entry, sort_keys=True) + "\n")
    return entry


def verify(path):
    prev = None
    problems = []
    for i, row in enumerate(read_ledger(path), 1):
        if row.get("seq") != i:
            problems.append(f"line {i}: sequence is {row.get('seq')}")
        if row.get("prev") != prev:
            problems.append(f"line {i}: chain broken")
        if _hash(row) != row.get("hash"):
            problems.append(f"line {i}: contents changed after writing")
        prev = row.get("hash")
    return problems


def log_run(ledger_path, run, at):
    if not read_ledger(ledger_path):
        append(ledger_path, {"kind": "baseline", "at": at, "deck_version": run["deck_version"],
                             "note": "The deck as it stands. Nothing changes without a human promotion."})
    runs = sum(1 for r in read_ledger(ledger_path) if r["kind"] == "run")
    slim = [{k: r.get(k) for k in ("id", "card", "from", "to", "why", "decision")} |
            {"failed": [f["guard"] for f in r["failed"]], "reasons": [f["detail"] for f in r["failed"]]} for r in run["results"]]
    return append(ledger_path, {"kind": "run", "run": runs + 1, "at": at, "deck_version": run["deck_version"],
                                "proposer": run["proposer"], "status": run["status"], "results": slim})


def bump(version):
    major, minor, *_ = (version.split(".") + ["0", "0"])
    return f"{major}.{int(minor) + 1}.0"


def promote(ledger_path, ids, by, deck, at):
    """A human promotes passed proposals from the latest run into a new deck version."""
    if not by or not by.strip():
        raise AlmanacError("A promotion must say who approved it (--by)")
    problems = verify(ledger_path)
    if problems:
        raise AlmanacError("The ledger does not verify: " + "; ".join(problems))
    runs = [r for r in read_ledger(ledger_path) if r["kind"] == "run"]
    if not runs:
        raise AlmanacError("No judged run to promote from")
    run = runs[-1]
    if run["deck_version"] != deck["version"]:
        raise AlmanacError(f"The latest run judged deck {run['deck_version']}, but this deck is {deck['version']}")
    by_id = {r["id"]: r for r in run["results"]}
    chosen, seen = [], set()
    for i in ids:
        r = by_id.get(i)
        if r is None:
            raise AlmanacError(f"Proposal {i} is not in run {run['run']}")
        if r["decision"] != "passed":
            raise AlmanacError(f"Proposal {i} was rejected by the rules and cannot be promoted")
        if r["card"] in seen:
            raise AlmanacError(f"Two proposals change {r['card']}; promote one")
        seen.add(r["card"])
        chosen.append(r)
    new = json.loads(json.dumps(deck))
    cards = {c["id"]: c for c in new["cards"]}
    for r in chosen:
        if cards[r["card"]]["threshold"] != r["from"]:
            raise AlmanacError(f"{r['card']} threshold is no longer {r['from']}")
        cards[r["card"]]["threshold"] = r["to"]
    new["version"] = bump(deck["version"])
    entry = append(ledger_path, {"kind": "promotion", "at": at, "run": run["run"], "by": by.strip(),
                                 "from_version": deck["version"], "to_version": new["version"],
                                 "changes": [{"id": r["id"], "card": r["card"], "from": r["from"], "to": r["to"]} for r in chosen]})
    new["promoted"] = {"from_version": deck["version"], "run": run["run"], "ids": ids, "by": by.strip(), "at": at,
                       "ledger_entry": entry["seq"], "ledger_hash": entry["hash"]}
    return new


# ---------------------------------------------------------------- command line

def write(out_dir, name, payload):
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / name
    path.write_text(payload if isinstance(payload, str) else json.dumps(payload, indent=2) + "\n")
    return path


def run_demo(out_dir):
    import almanac_render as render
    deck = load_json(DECK_PATH)
    almanac = load_json(DEMO_DIR / "almanac.json")
    outcomes = load_json(DEMO_DIR / "outcomes.json")
    proposals = load_json(DEMO_DIR / "proposals.json")
    as_of = load_json(DEMO_DIR / "manifest.json")["graded_at"]
    card = scorecard(deck, almanac, outcomes, as_of)
    run = judge(proposals, deck, almanac, outcomes, as_of)
    ledger = out_dir / "ledger.jsonl"
    out_dir.mkdir(parents=True, exist_ok=True)
    ledger.unlink(missing_ok=True)
    log_run(ledger, run, as_of)
    paths = [write(out_dir, "almanac.json", card), write(out_dir, "almanac.md", render.almanac_md(card)),
             write(out_dir, "almanac.html", render.almanac_html(card)), write(out_dir, "retune.json", run),
             write(out_dir, "retune.md", render.retune_md(run, card, read_ledger(ledger), deck)),
             write(out_dir, "retune.html", render.retune_html(run, card, read_ledger(ledger), deck)), ledger]
    return card, run, paths


def main(argv=None):
    sys.path.insert(0, str(SCRIPTS))
    ap = argparse.ArgumentParser(description="Grade Quality Tea Leaves readings and retune the deck, with a human in charge.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p, outcomes=True):
        p.add_argument("--almanac", required=True)
        if outcomes:
            p.add_argument("--outcomes", required=True)
        p.add_argument("--as-of", default=None, help="Grade as of this time (default: now)")
        p.add_argument("--deck", default=str(DECK_PATH))

    d = sub.add_parser("demo", help="Grade the bundled 26-week fictional history and judge four proposals")
    d.add_argument("--out", default="almanac")
    rec = sub.add_parser("record", help="Add a repo reading to the Almanac")
    rec.add_argument("--reading", required=True)
    rec.add_argument("--almanac", required=True)
    g = sub.add_parser("grade", help="Score every card against what came to pass")
    common(g)
    g.add_argument("--out", default="almanac")
    tv = sub.add_parser("train-view", help="Print what a proposer may see (no holdout weeks)")
    common(tv)
    sg = sub.add_parser("suggest", help="Deterministic proposer over training weeks")
    common(sg)
    sg.add_argument("--out", default=None)
    j = sub.add_parser("judge", help="Replay history to decide each proposal; append to the ledger")
    common(j)
    j.add_argument("--proposals", required=True)
    j.add_argument("--ledger", required=True)
    j.add_argument("--out", default="almanac")
    pr = sub.add_parser("promote", help="A human promotes passed proposals into a new deck")
    pr.add_argument("--ledger", required=True)
    pr.add_argument("--ids", required=True, help="Comma-separated proposal ids from the latest run")
    pr.add_argument("--by", required=True, help="Who approved this promotion")
    pr.add_argument("--deck", default=str(DECK_PATH))
    pr.add_argument("--out", required=True, help="Where to write the new deck; the current deck is never overwritten")
    pr.add_argument("--at", default=None)
    v = sub.add_parser("verify", help="Check the ledger's hash chain")
    v.add_argument("--ledger", required=True)
    args = ap.parse_args(argv)

    try:
        if args.cmd == "demo":
            card, run, paths = run_demo(Path(args.out))
            import almanac_render as render
            print(render.console(card, run))
            print(f"\nWrote {', '.join(str(p) for p in paths)}")
            return 0
        if args.cmd == "record":
            path = Path(args.almanac)
            almanac = record(load_json(path) if path.exists() else None, load_json(args.reading))
            path.write_text(json.dumps(almanac, indent=2) + "\n")
            print(f"Recorded. The Almanac holds {len(almanac['readings'])} readings.")
            return 0
        if args.cmd == "verify":
            problems = verify(args.ledger)
            print("\n".join(problems) if problems else f"Ledger verified: {len(read_ledger(args.ledger))} entries, chain intact.")
            return 1 if problems else 0
        if args.cmd == "promote":
            deck = load_json(args.deck)
            at = args.at or stamp(datetime.now(timezone.utc))
            ids = [int(x) for x in args.ids.split(",") if x.strip()]
            new = promote(args.ledger, ids, args.by, deck, at)
            if Path(args.out).resolve() == Path(args.deck).resolve():
                raise AlmanacError("Write the new deck to a new file; the current deck is never overwritten")
            Path(args.out).write_text(json.dumps(new, indent=2) + "\n")
            print(f"Promoted to deck {new['version']}. Read with: tealeaves.py read --deck {args.out} ...")
            return 0
        deck, almanac, outcomes = load_json(args.deck), load_json(args.almanac), load_json(args.outcomes)
        import almanac_render as render
        if args.cmd == "grade":
            card = scorecard(deck, almanac, outcomes, args.as_of)
            out = Path(args.out)
            write(out, "almanac.json", card)
            write(out, "almanac.md", render.almanac_md(card))
            write(out, "almanac.html", render.almanac_html(card))
            print(render.console(card))
            return 0
        if args.cmd == "train-view":
            print(json.dumps(train_view(deck, almanac, outcomes, args.as_of), indent=2))
            return 0
        if args.cmd == "suggest":
            props = suggest(deck, almanac, outcomes, args.as_of)
            text = json.dumps(props, indent=2) + "\n"
            if args.out:
                Path(args.out).write_text(text)
            print(text)
            return 0
        if args.cmd == "judge":
            card = scorecard(deck, almanac, outcomes, args.as_of)
            run = judge(load_json(args.proposals), deck, almanac, outcomes, args.as_of)
            log_run(args.ledger, run, card["graded_at"])
            entries = read_ledger(args.ledger)
            out = Path(args.out)
            write(out, "retune.json", run)
            write(out, "retune.md", render.retune_md(run, card, entries, deck))
            write(out, "retune.html", render.retune_html(run, card, entries, deck))
            print(render.console(card, run))
            return 0
    except AlmanacError as e:
        print(f"Refused: {e}", file=sys.stderr)
        return 2
    return 1


if __name__ == "__main__":
    sys.exit(main())
