"""Render the Almanac (how often each card came true) and the Retune page (proposals judged by the rules).

HTML, Markdown and console text. No network and no third-party packages; fonts
fall back to local faces so the pages work offline.

Quality Tea Leaves, created by Jessica Mosley | LinkedIn: https://www.linkedin.com/in/jessmosley/ | GitHub: https://github.com/j-m-o/
"""
from datetime import datetime
from html import escape

from render import BODY, DISPLAY, GOLD, GROUND, INK, LINE, MONO, MUTED, PANEL, TEXT

COPPER = "#D08A5E"
VERDICT_LABEL = {"trusted": "TRUSTED", "noisy": "TOO NOISY", "quiet": "TOO QUIET", "clouded": "OFTEN CLOUDED", "learning": "STILL LEARNING"}
VERDICT_COLOR = {"trusted": GOLD, "noisy": COPPER, "quiet": COPPER, "clouded": MUTED, "learning": MUTED}
VERDICT_MEANS = {
    "trusted": "Its warnings usually come true and it rarely misses.",
    "noisy": "Fewer than half of its warnings came true.",
    "quiet": "Too much of its trouble arrived while it was quiet.",
    "clouded": "It was clouded too often to judge.",
    "learning": "Too few settled weeks to judge yet.",
}
UNIT_WORDS = {"%": "%", "merges": " bypassed merges", "tests": " suspended journeys", "x burn": "x burn"}
GUARD_NAMES = {"guardian": "Guardian", "holdout": "Hidden weeks", "regression": "No regressions", "no_gain": "Real gain",
               "invalid": "Valid proposal", "budget": "Budget"}
x = escape


def day(stamp):
    d = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    return f"{d:%b} {d.day}, {d.year}"


def amount(value, unit):
    return f"{value:g}{UNIT_WORDS.get(unit, ' ' + unit if unit else '')}"


def change_words(a, b, unit):
    """'3% to 5%', but '0 to 1 suspended journey' rather than repeating the unit."""
    if unit in ("%", "x burn"):
        return f"{amount(a, unit)} to {amount(b, unit)}"
    words = UNIT_WORDS.get(unit, " " + unit if unit else "")
    if b == 1 and words.endswith("s"):
        words = words[:-1]
    return f"{a:g} to {b:g}{words}"


def and_list(names):
    names = [("the" + n[3:]) if i and n.startswith("The ") else n for i, n in enumerate(names)]
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def came_true(counts):
    warned = counts["hit"] + counts["false_alarm"]
    return f"{counts['hit']} of {warned}" if warned else "none"


# ---------------------------------------------------------------- shared HTML

def page(title, body):
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{x(title)}</title>
<style>
*{{box-sizing:border-box}}
body{{margin:0;background:radial-gradient(1200px 700px at 30% 0%,{INK},{GROUND});background-color:{GROUND};color:{TEXT};font-family:{BODY};}}
main{{max-width:1360px;margin:0 auto;padding:48px 40px 64px}}
.cap{{font-size:12px;letter-spacing:.18em;text-transform:uppercase;color:{MUTED}}}
h1{{font-family:{DISPLAY};color:{GOLD};font-weight:600;font-size:clamp(34px,5vw,52px);margin:8px 0 6px}}
h2{{font-family:{DISPLAY};color:{GOLD};font-weight:600;font-size:24px;margin:0}}
.lede{{font-style:italic;font-size:19px;line-height:1.45;max-width:1100px;margin:6px 0 0}}
.pills{{display:flex;gap:10px;flex-wrap:wrap;margin:22px 0 26px}}
.pill{{font-family:{MONO};font-size:14px;border:1px solid;border-radius:999px;padding:6px 14px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:18px}}
.tile{{background:{PANEL};border:1px solid {LINE};border-radius:18px;padding:18px 20px;display:flex;flex-direction:column;gap:6px}}
.row{{display:flex;justify-content:space-between;align-items:center;gap:10px}}
.num{{font-family:{DISPLAY};color:{GOLD};font-size:16px;letter-spacing:.08em}}
.tag{{font-size:11px;font-weight:600;letter-spacing:.12em;border:1px solid;border-radius:999px;padding:3px 10px;white-space:nowrap}}
.signal{{color:{MUTED};font-size:14px}}
.big{{font-family:{DISPLAY};font-size:34px;font-weight:700}}
.mono{{font-family:{MONO};font-size:13px}}
.dots{{display:flex;gap:4px;flex-wrap:wrap;margin-top:10px}}
.dot{{display:inline-block;width:11px;height:11px;border-radius:50%}}
.legend{{display:flex;gap:22px;flex-wrap:wrap;color:{MUTED};font-size:14px;align-items:center;margin-top:26px}}
.legend span{{display:inline-flex;align-items:center;gap:7px}}
.note{{color:{MUTED};font-size:14px;line-height:1.5;margin-top:14px;max-width:1150px}}
.panel{{background:{PANEL};border:1px solid {LINE};border-radius:20px;padding:24px 28px}}
table{{width:100%;border-collapse:collapse;margin-top:14px;font-size:15px}}
th{{text-align:right;font-size:12px;letter-spacing:.14em;color:{MUTED};font-weight:600;padding-bottom:6px}}
th:first-child{{text-align:left}}
td{{padding:9px 0;border-bottom:1px solid {LINE};color:{MUTED}}}
td.v{{font-family:{MONO};color:{TEXT};text-align:right}}
td.n{{font-family:{MONO};text-align:right;font-weight:600}}
.guard{{display:flex;gap:10px;align-items:flex-start;font-size:15px;margin:8px 0;line-height:1.4}}
.guard svg{{flex:none;margin-top:1px}}
.cmd{{font-family:{MONO};font-size:13.5px;background:{GROUND};border:1px solid {LINE};border-radius:12px;padding:14px 16px;white-space:pre-wrap;word-break:break-word;color:{TEXT}}}
footer{{color:{MUTED};font-size:13px;margin-top:36px}}
footer a{{color:{MUTED}}}
</style></head><body><main>
{body}
<footer>Advisory only. A human reviews this before it is shared or acted on. Quality Tea Leaves, created by Jessica Mosley · <a href="https://github.com/j-m-o/">GitHub</a></footer>
</main></body></html>
"""


def dot(outcome):
    styles = {
        "hit": f"background:{GOLD};border:2px solid {GOLD}",
        "false_alarm": f"background:transparent;border:2px solid {COPPER}",
        "miss": f"background:{COPPER};border:2px solid {COPPER}",
        "clouded": f"background:transparent;border:2px dashed {MUTED}",
        "calm": f"background:{LINE};border:2px solid {LINE}",
        "pending": f"background:transparent;border:2px dotted {LINE}",
    }
    return f'<span class="dot" style="{styles[outcome]}"></span>'


def legend():
    items = [("hit", "came true"), ("false_alarm", "false alarm"), ("miss", "missed: trouble came while the card was quiet"),
             ("clouded", "clouded, not counted"), ("calm", "quiet, and rightly so"), ("pending", "still within its 28 days")]
    return '<div class="legend">' + "".join(f"<span>{dot(k)}{x(v)}</span>" for k, v in items) + "</div>"


def mark(ok):
    color = GOLD if ok else COPPER
    path = '<path d="M5 9.4 L8 12 L13 6.5" fill="none" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>' if ok \
        else '<path d="M6 6 L12 12 M12 6 L6 12" stroke-width="1.8" stroke-linecap="round"/>'
    return (f'<svg width="18" height="18" viewBox="0 0 18 18" role="img" aria-label="{"passed" if ok else "failed"}" stroke="{color}">'
            f'<circle cx="9" cy="9" r="8" fill="none" stroke-width="1.6"/>{path}</svg>')


# ---------------------------------------------------------------- the Almanac

def tile(c):
    k, vc = c["counts"], VERDICT_COLOR[c["verdict"]]
    aria = (f"{c['name']}: {k['hit']} came true, {k['false_alarm']} false alarms, {k['miss']} missed, "
            f"{k['clouded']} clouded, {k['calm']} quiet and right")
    guardian = f'<span class="tag" style="color:{MUTED};border-color:{LINE}">GUARDIAN</span>' if c["guardian"] else ""
    return f"""<section class="tile" aria-label="{x(c['name'])}">
<div class="row"><span class="num">{x(c['numeral'])}</span><span style="display:flex;gap:6px">{guardian}<span class="tag" style="color:{vc};border-color:{vc}">{VERDICT_LABEL[c['verdict']]}</span></span></div>
<h2>{x(c['name'])}</h2>
<div class="signal">{x(c['signal'])} · warns above {x(amount(c['threshold'], c['unit']))}</div>
<div style="display:flex;align-items:baseline;gap:10px;margin-top:6px"><span class="big">{came_true(k)}</span><span class="signal">warnings came true</span></div>
<div class="mono" style="white-space:nowrap">{k['false_alarm']} false · {k['miss']} missed · {k['clouded']} clouded</div>
<div class="dots" role="img" aria-label="{x(aria)}">{''.join(dot(w['outcome']) for w in c['weeks'])}</div>
<div class="signal" style="font-size:13px;margin-top:6px">{x(VERDICT_MEANS[c['verdict']])}</div>
</section>"""


def almanac_html(card):
    t = card["totals"]
    warned = t["hit"] + t["false_alarm"]
    pills = [(f"{t['hit']} came true", GOLD, "solid"), (f"{t['false_alarm']} false alarms", COPPER, "solid"),
             (f"{t['miss']} missed", COPPER, "solid"), (f"{t['clouded']} clouded", MUTED, "dashed")]
    if t["pending"]:
        pills.append((f"{t['pending']} still pending", MUTED, "dotted"))
    pill_html = "".join(f'<span class="pill" style="color:{c};border-color:{c};border-style:{s}">{x(p)}</span>' for p, c, s in pills)
    pill_html += f'<span class="pill" style="font-family:{BODY};font-size:12px;letter-spacing:.12em;color:{MUTED};border:1px dashed {MUTED}">DRAFT · PENDING HUMAN REVIEW</span>'
    short = ("<p class=\"note\"><strong>Short history.</strong> Fewer than 26 weeks are recorded, so treat these verdicts as early. "
             "The Almanac grows more honest with every week it keeps.</p>") if card["short_history"] else \
        (f"<p class=\"note\">{card['weeks']} weeks is enough to see patterns, not to be sure of them. Misses are rare by nature, "
         "so a card can look trusted for months before its first storm. Keep recording.</p>")
    body = f"""<div class="cap">{x(card['subject'])} · {card['weeks']} weekly readings, {day(card['first'])} to {day(card['last'])} · each checked {card['window_days']} days later</div>
<h1>The Almanac</h1>
<p class="lede">{x(card['headline'])}</p>
<div class="pills" aria-label="Totals across {warned} warnings">{pill_html}</div>
<div class="grid">{''.join(tile(c) for c in card['cards'])}</div>
{legend()}
<p class="note">{x(and_list(card['not_graded']))} are not graded: they tell what already happened, not what is coming.
A warning came true when its card's trouble arrived within {card['window_days']} days. Trouble no warning foresaw is a miss,
charged to the reading on watch. Guardian cards guard against harm to customers; they may never be tuned to miss more.
Graded {day(card['graded_at'])}, deck {x(card['deck_version'])}.</p>
{short}"""
    return page(f"The Almanac: {card['subject']}", body)


def almanac_md(card):
    t = card["totals"]
    lines = [f"# The Almanac: {card['subject']}", "",
             f"*{card['headline']}*", "",
             f"{card['weeks']} weekly readings from {day(card['first'])} to {day(card['last'])}, each checked "
             f"{card['window_days']} days later. Graded {day(card['graded_at'])} with deck {card['deck_version']}.", "",
             "| Card | Verdict | Came true | False alarms | Missed | Clouded | Quiet and right |",
             "| --- | --- | --- | --- | --- | --- | --- |"]
    for c in card["cards"]:
        k = c["counts"]
        name = c["name"] + (" (guardian)" if c["guardian"] else "")
        lines.append(f"| {name} | {VERDICT_LABEL[c['verdict']].title()} | {came_true(k)} | {k['false_alarm']} | {k['miss']} | "
                     f"{k['clouded']} | {k['calm']} |")
    lines += ["", f"Totals: {t['hit']} came true, {t['false_alarm']} false alarms, {t['miss']} missed, {t['clouded']} clouded"
              + (f", {t['pending']} pending" if t["pending"] else "") + ".", "",
              "## What counts as coming true", ""]
    lines += [f"- **{c['name']}:** {c['came_true_when']}." for c in card["cards"]]
    lines += ["", f"{and_list(card['not_graded'])} are not graded: they look backward.", "",
              "> Advisory only. A human reviews the Almanac before it is shared or acted on.", ""]
    return "\n".join(lines)


# ---------------------------------------------------------------- the Retune page

def verb(r):
    return "Raise" if r["to"] > r["from"] else "Lower"


def guard_lines(r, guardian):
    failed = {f["guard"]: f["detail"] for f in r["failed"]}
    if "invalid" in failed or "budget" in failed:
        return [(False, failed.get("invalid") or failed.get("budget"))]
    b, a = r["before"], r["after"]
    out = []
    if guardian:
        out.append(("guardian" not in failed, failed.get("guardian", "A guardian card: it misses no more trouble than before")))
    out.append(("holdout" not in failed, failed.get(
        "holdout", f"The {r['holdout_weeks']} hidden weeks held: {b['holdout']['correct']} right before, {a['holdout']['correct']} now")))
    out.append(("regression" not in failed, failed.get("regression", "No week it read correctly before is read wrongly now")))
    out.append(("no_gain" not in failed, failed.get(
        "no_gain", f"{b['train']['correct']} weeks read right before, {a['train']['correct']} now")))
    return out


def proposal_card(r, guardians, units):
    ok = r["decision"] == "passed"
    color = GOLD if ok else COPPER
    status = ('<span class="tag" style="color:' + GROUND + ';background:' + GOLD + ';border-color:' + GOLD + '">PASSED · AWAITING YOU</span>') if ok \
        else f'<span class="tag" style="color:{COPPER};border-color:{COPPER}">REJECTED BY THE RULES</span>'
    unit = units.get(r["card"], "")
    title = f"{verb(r)} the warning line from {change_words(r['from'], r['to'], unit)}" \
        if isinstance(r.get("from"), (int, float)) and isinstance(r.get("to"), (int, float)) and "before" in r else "A proposal the rules could not weigh"
    table = ""
    if "before" in r:
        b, a = r["before"], r["after"]
        rows = [("Warnings that came true", b["train"]["hit"], a["train"]["hit"]),
                ("False alarms", b["train"]["false_alarm"], a["train"]["false_alarm"]),
                ("Trouble missed", b["train"]["miss"], a["train"]["miss"]),
                (f"Hidden weeks the proposer never saw ({r['holdout_weeks']})", f"{b['holdout']['correct']} right", f"{a['holdout']['correct']} right")]

        def cell(before, after, lower_is_better):
            if isinstance(before, int):
                better = after < before if lower_is_better else after > before
                worse = after > before if lower_is_better else after < before
            else:
                better = int(after.split()[0]) > int(before.split()[0])
                worse = int(after.split()[0]) < int(before.split()[0])
            return GOLD if better else (COPPER if worse else TEXT)
        body = "".join(f'<tr><td>{x(lbl)}</td><td class="v">{bv}</td><td class="n" style="color:{cell(bv, av, i in (1, 2))}">{av}</td></tr>'
                       for i, (lbl, bv, av) in enumerate(rows))
        table = (f'<table><thead><tr><th>Replayed over {r["train_weeks"]} weeks</th><th>Now</th><th>Proposed</th></tr></thead>'
                 f"<tbody>{body}</tbody></table>")
    guards = "".join(f'<div class="guard">{mark(g)}<span>{x(t)}</span></div>' for g, t in guard_lines(r, r["card"] in guardians))
    return f"""<section class="panel" style="border-color:{color}">
<div class="row"><span class="cap" style="color:{color}">Proposal {r['id']} · {x(r['name'])}</span>{status}</div>
<div style="font-family:{DISPLAY};font-size:24px;margin:12px 0 4px">{x(title)}</div>
<div style="font-style:italic;color:{MUTED};font-size:15.5px;line-height:1.45">Why: {x(r['why'])}</div>
{table}<div style="margin-top:14px">{guards}</div></section>"""


def ledger_lines(entries, card):
    out = []
    for e in entries:
        if e["kind"] == "baseline":
            t = card["totals"]
            out.append(f"#{e['seq']} deck {x(e['deck_version'])} · baseline · {t['hit']} of {t['hit'] + t['false_alarm']} came true")
        elif e["kind"] == "run":
            out.append(f"#{e['seq']} run {e['run']} · {x(e['proposer'])}")
            for r in e["results"]:
                ok = r["decision"] == "passed"
                why = "passed, awaiting a human" if ok else "rejected: " + ", ".join(GUARD_NAMES[g].lower() for g in r["failed"])
                out.append(f"&#160;&#160;{r['id']}. {x(str(r['card']))} {x(str(r['from']))} &#8594; {x(str(r['to']))} · "
                           f'<span style="color:{GOLD if ok else COPPER}">{x(why)}</span>')
        elif e["kind"] == "promotion":
            out.append(f"#{e['seq']} promoted to deck {x(e['to_version'])} by {x(e['by'])}")
    return "<br>".join(out)


def promote_command(run, deck):
    from almanac import bump
    ids = ",".join(str(r["id"]) for r in run["results"] if r["decision"] == "passed")
    nxt = bump(deck["version"])
    return f'python almanac.py promote --ledger ledger.jsonl --ids {ids} --by "your name" --out deck-{nxt}.json', nxt


def retune_html(run, card, entries, deck):
    guardians = {c["id"] for c in deck["cards"] if c.get("almanac", {}).get("guardian")}
    units = {c["id"]: c.get("unit", "") for c in deck["cards"]}
    ordered = sorted(run["results"], key=lambda r: (r["decision"] != "passed", r["id"]))
    passed = [r for r in run["results"] if r["decision"] == "passed"]
    if passed:
        cmd, nxt = promote_command(run, deck)
        move = f"""<section class="panel"><div class="cap">Your move</div>
<p style="font-size:16px;line-height:1.5;margin:10px 0 14px">{len(passed)} proposal{'s' if len(passed) != 1 else ''} passed every guard.
Nothing changes the deck by itself. If you agree, promote {'them' if len(passed) != 1 else 'it'} into deck {x(nxt)}; the current deck is left untouched.</p>
<div class="cmd">{x(cmd)}</div>
<p class="note" style="margin-top:12px">Promote some and not others by listing only those ids. Send a proposal back by simply not promoting it.</p></section>"""
    else:
        move = """<section class="panel"><div class="cap">Your move</div>
<p style="font-size:16px;line-height:1.5;margin:10px 0 0">Nothing passed. The deck stays as it is.</p></section>"""
    body = f"""<div class="cap">Judged by the rules of AI Assurance Loop · the AI proposes, the rules decide, a human promotes</div>
<h1>The Leaves Retune Themselves</h1>
<p class="lede">Each proposal was replayed over every reading in the Almanac. {len(run['holdout'])} recent weeks were hidden from the proposer
and opened only by the rules. {len(passed)} of {len(run['results'])} proposals passed.</p>
<div class="grid" style="grid-template-columns:repeat(auto-fill,minmax(520px,1fr));margin-top:26px">{''.join(proposal_card(r, guardians, units) for r in ordered)}</div>
<div class="grid" style="grid-template-columns:repeat(auto-fill,minmax(520px,1fr));margin-top:22px">
<section class="panel"><div class="cap">The ledger</div>
<div class="mono" style="line-height:1.9;margin-top:10px">{ledger_lines(entries, card)}</div>
<p class="note" style="margin-top:12px">Append-only and hash-chained: every line carries the fingerprint of the one before, so an edit shows.
Check it with <span class="mono">almanac.py verify</span>.</p></section>
{move}</div>
<p class="note">{x(run['rule'])} Status: <span class="mono">{x(run['status'])}</span>. Proposals came from: {x(run['proposer'])}.</p>"""
    return page(f"Retune: {card['subject']}", body)


def retune_md(run, card, entries, deck):
    guardians = {c["id"] for c in deck["cards"] if c.get("almanac", {}).get("guardian")}
    lines = [f"# The Leaves Retune Themselves: {card['subject']}", "",
             f"Status: **{run['status']}**. {run['rule']}", "",
             f"Proposals came from: {run['proposer']}. {len(run['holdout'])} recent weeks were hidden from the proposer.", ""]
    for r in run["results"]:
        mark_txt = "Passed, awaiting a human" if r["decision"] == "passed" else "Rejected by the rules"
        lines += [f"## {r['id']}. {r['name']}: {r['from']} to {r['to']} ({mark_txt})", "", f"*Why:* {r['why']}", ""]
        if "before" in r:
            b, a = r["before"], r["after"]
            lines += [f"| Replayed over {r['train_weeks']} weeks | Now | Proposed |", "| --- | --- | --- |",
                      f"| Warnings that came true | {b['train']['hit']} | {a['train']['hit']} |",
                      f"| False alarms | {b['train']['false_alarm']} | {a['train']['false_alarm']} |",
                      f"| Trouble missed | {b['train']['miss']} | {a['train']['miss']} |",
                      f"| Hidden weeks right ({r['holdout_weeks']}) | {b['holdout']['correct']} | {a['holdout']['correct']} |", ""]
        lines += [f"- {'Pass' if ok else 'Fail'}: {t}" for ok, t in guard_lines(r, r["card"] in guardians)] + [""]
    if any(r["decision"] == "passed" for r in run["results"]):
        cmd, _ = promote_command(run, deck)
        lines += ["## To promote", "", "Nothing changes the deck by itself. If you agree:", "", "```", cmd, "```", ""]
    lines += [f"Ledger: {len(entries)} entries, hash-chained. Check with `almanac.py verify`.", ""]
    return "\n".join(lines)


# ---------------------------------------------------------------- console

def console(card, run=None):
    out = [card["headline"], ""]
    for c in card["cards"]:
        k = c["counts"]
        out.append(f"  {c['name']:<16} {VERDICT_LABEL[c['verdict']]:<15} {came_true(k):>8} came true  "
                   f"{k['false_alarm']} false  {k['miss']} missed  {k['clouded']} clouded")
    if run:
        out.append("")
        for r in run["results"]:
            why = "passed" if r["decision"] == "passed" else "rejected: " + "; ".join(f["detail"] for f in r["failed"])
            out.append(f"  Proposal {r['id']} {r['card']} {r['from']} -> {r['to']}: {why}")
        out += ["", f"  {run['status']}. {run['rule']}"]
    return "\n".join(out)
