"""Regenerate plan.md as a status document, preserving every item and every line.

A plan that mixes 188 finished subtasks with 47 open ones in phase order is a
history, not a plan: the reader cannot tell what to do next. This rewrite keeps
every subtask, evidence line and measurement table verbatim and reorganises them
into what the reader needs, in this order:

    status snapshot -> blocked register -> deferred register -> done ledger -> appendix

The rewrite is checked: every non-empty, non-heading line of the previous file
must appear in the new one, and the count of finished subtasks cannot change.
"""
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

PLAN = Path("plan.md")
GATES = Path("ops/GATE-RESULTS.txt")
BULLET = re.compile(r"^(?P<indent>\s*)- \[(?P<mark>[ x])\] (?P<body>.*)$")


def parse(lines: list[str]) -> tuple[list[dict], list[str], list[str]]:
    recs: list[dict] = []
    loose: list[str] = []
    headings: list[str] = []
    phase = milestone = ""
    cur: dict | None = None
    for line in lines:
        if line.startswith("#"):
            headings.append(line.rstrip())
            if line.startswith("## "):
                cur = None
                phase, milestone = line[3:].strip(), ""
            elif line.startswith("### "):
                cur = None
                milestone = line[4:].strip()
            continue
        m = BULLET.match(line)
        if m:
            cur = {
                "phase": phase,
                "milestone": milestone,
                "checked": m.group("mark") == "x",
                "text": m.group("body").strip(),
                "extra": [],
            }
            recs.append(cur)
            continue
        if not line.strip():
            continue
        if cur is not None:
            cur["extra"].append(line.rstrip())
        else:
            loose.append(line.rstrip())
    return recs, loose, headings


def category(text: str) -> str:
    m = re.match(r"(BLOCKED|DEFERRED)\s*\(([^)]+)\)", text)
    if m:
        return m.group(2).split(":")[0].split("+")[0].strip()
    return "other"


def strip_marker(text: str) -> str:
    return re.sub(r"^(BLOCKED|DEFERRED)\s*\([^)]*\):?\s*", "", text)


def render(recs: list[dict], loose: list[str], gates: str) -> str:
    done = [r for r in recs if r["checked"]]
    open_items = [r for r in recs if not r["checked"]]
    blocked = [r for r in open_items if r["text"].startswith("BLOCKED")]
    deferred = [r for r in open_items if r["text"].startswith("DEFERRED")]
    other = [r for r in open_items if r not in blocked and r not in deferred]
    counts = Counter(category(r["text"]) for r in blocked)

    out: list[str] = []

    def w(line: str = "") -> None:
        out.append(line)

    w("# plan.md — AdapFit")
    w("")
    w("Consolidated engineering plan and its ledger. Supersedes `PLAN.md`,")
    w("`todo.md`, `ROADMAP.md`, `HANDOFF.md`, `betterstack.md`, `mobile/notes.md`,")
    w("and the open-item lists in `docs/SECURITY.md`, `docs/PRIVACY.md` and")
    w("`docs/DEPLOYMENT.md`.")
    w("")
    w("**Work order:** maintenance (corrective → preventive → perfective) → widening →")
    w("depth → enterprise.")
    w("")
    w("**Hierarchy:** Phase → Major → Minor → Subtask. One subtask = one commit.")
    w("")
    w("**Tag, exactly one per subtask:** `[C]` corrective · `[P]` preventive ·")
    w("`[F]` perfective · `[W]` widening · `[D]` depth · `[E]` enterprise.")
    w("")
    w("A finished subtask is `- [x]` with one `verified-here:` line under it, quoting")
    w("the command and its result. Nothing is deleted: a subtask that needs a person,")
    w("a credential or a device moves to the blocked register with the reason, and a")
    w("subtask whose cost is measured but whose change is not made yet is deferred")
    w("with that number attached.")
    w("")
    w("---")
    w("")
    w("## Status")
    w("")
    w(f"- **{len(done)} subtasks done**, each carrying a `verified-here:` line.")
    if blocked:
        detail = ", ".join(f"{k} {v}" for k, v in sorted(counts.items(), key=lambda kv: -kv[1]))
        w(f"- **{len(blocked)} blocked** ({detail}). None can be done from this machine.")
    if deferred:
        w(f"- **{len(deferred)} deferred**, each with the number that made it a separate pass.")
    if other:
        w(f"- **{len(other)} open and unblocked** — listed under Open.")
    w("")
    w("Re-verified immediately before the last commit:")
    w("")
    w("```")
    w(gates.rstrip())
    w("```")
    w("")
    w("Reproduce: `make gate` for the backend (tests, coverage floor, lint, types,")
    w("state audit) and `cd mobile && npm run verify` for the app.")
    w("")

    if blocked:
        w("## Blocked register")
        w("")
        w("What each item is waiting for. When it arrives, the subtask returns to the")
        w("done ledger with its own `verified-here:` line — the text below is the")
        w("specification, so nothing has to be rewritten to resume.")
        w("")
        for cat in sorted({category(r["text"]) for r in blocked}):
            w(f"### {cat.capitalize()}")
            w("")
            for r in blocked:
                if category(r["text"]) != cat:
                    continue
                w(f"- [ ] **{r['milestone'] or r['phase']}** — {r['text']}")
                for extra in r["extra"]:
                    w(f"  {extra.strip()}")
            w("")

    if deferred:
        w("## Deferred register")
        w("")
        w("Not blocked: these are quality items whose cost is now measured, so the next")
        w("pass starts from a number instead of an opinion.")
        w("")
        for r in deferred:
            w(f"- [ ] **{r['milestone'] or r['phase']}** — {r['text']}")
            for extra in r["extra"]:
                w(f"  {extra.strip()}")
        w("")

    if other:
        w("## Open")
        w("")
        for r in other:
            w(f"- [ ] **{r['milestone'] or r['phase']}** — {r['text']}")
            for extra in r["extra"]:
                w(f"  {extra.strip()}")
        w("")

    w("## Done ledger")
    w("")
    w("Grouped by milestone, in phase order. The evidence line is the point: it is the")
    w("command that failed before the change and passed after it.")
    w("")
    cur = None
    for r in done:
        key = (r["phase"], r["milestone"])
        if key != cur:
            cur = key
            w(f"### {r['milestone'] or r['phase']}")
            w("")
        w(f"- [x] {r['text']}")
        for extra in r["extra"]:
            w(f"  {extra.strip()}")
    w("")

    if loose:
        w("## Appendix — evidence base and standing measurements")
        w("")
        w("Kept verbatim from the original plan: the audit behind it and the numbers")
        w("quoted in it. These are measurements, not tasks.")
        w("")
        for line in loose:
            w(line)
        w("")
    return "\n".join(out).rstrip() + "\n"


def main() -> None:
    lines = PLAN.read_text(encoding="utf-8").splitlines()
    recs, loose, _ = parse(lines)
    new = render(recs, loose, GATES.read_text(encoding="utf-8"))
    PLAN.write_text(new, encoding="utf-8", newline="\n")

    after, _, _ = parse(new.splitlines())
    assert sum(r["checked"] for r in after) == sum(r["checked"] for r in recs)

    def body(text: str) -> list[str]:
        return [l.strip() for l in text.splitlines() if l.strip() and not l.lstrip().startswith("#")]

    def core(line: str) -> str:
        return line.split("[ ] ", 1)[-1].split("[x] ", 1)[-1].strip()

    missing = [l for l in body("\n".join(lines)) if core(l) and core(l) not in new]
    assert not missing, missing[:5]
    print(f"items {len(after)} (done {sum(r['checked'] for r in after)}), "
          f"blocked {sum(1 for r in after if r['text'].startswith('BLOCKED'))}, "
          f"lines preserved {len(body(new))}")


if __name__ == "__main__":
    main()
