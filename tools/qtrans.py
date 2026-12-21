#!/usr/bin/env python3
"""qtrans: validate, index and scaffold the QTrans problem registry.

Commands (run from anywhere inside the repository):

  python tools/qtrans.py check                 validate goals, problems and notes
  python tools/qtrans.py index [--check]       regenerate problems/INDEX.md, CREDITS.md and
                                               the generated blocks inside problem and goal pages;
                                               --check only reports whether they are out of date
  python tools/qtrans.py new-problem --title "..." [--goal G1] [--parent QT-3 --relation special-case]
  python tools/qtrans.py new-note QT-3 --slug short-name --kind partial-result
  python tools/qtrans.py new-ai-note QT-3 --slug short-name --kind attempt
  python tools/qtrans.py from-zulip [FILE]     convert a Zulip message (stdin by default) to GitHub markdown

Requires Python 3.10+ and PyYAML (pip install -r tools/requirements.txt).
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from collections import defaultdict
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("qtrans: PyYAML is missing. Run: pip install -r tools/requirements.txt")

ROOT = Path(__file__).resolve().parent.parent
PROBLEMS = ROOT / "problems"
GOALS = ROOT / "goals"
TEMPLATES = ROOT / "templates"
AI = ROOT / "ai"

PROBLEM_STATUSES = ["proposed", "open", "under-revision", "solved", "retired"]
MAIN_LIST = {"open", "under-revision", "solved"}
PROBLEM_KINDS = {"question", "conjecture", "task"}
RELATIONS = {"special-case", "lemma", "relaxation", "step", "variant"}
RELATED_TYPES = {"implies", "implied-by", "equivalent", "generalizes", "special-case-of", "uses", "see-also"}
GOAL_STATUSES = {"active", "revised", "retired"}
NOTE_KINDS = ["idea", "partial-result", "solution", "counterexample", "verification",
              "failed-attempt", "reformulation", "literature", "digest", "challenge"]
CLAIM_KINDS = {"solution", "counterexample"}
NEEDS_UNDERSTANDING = {"solution", "counterexample", "partial-result", "verification"}
AI_USE = {"none", "assisted", "substantial", "generated"}
UNDERSTANDING = {"full", "partial"}
ANSWERS = {"positive", "negative", "other"}
ROUTES = {"publication", "verification"}
AI_KINDS = ["attempt", "idea", "proof-sketch", "counterexample-search", "computation", "formalization",
            "literature-search", "other"]
HUMAN_CHECK = ["none", "skimmed", "partial", "full"]
AI_ATTACHMENT_EXT = {".md", ".txt", ".pdf", ".py", ".ipynb", ".lean", ".tex", ".json", ".csv", ".zip",
                     ".png", ".jpg", ".jpeg", ".svg", ".jl", ".m", ".nb", ".sage"}

PROBLEM_ID = re.compile(r"^QT-[1-9][0-9]*$")
GOAL_ID = re.compile(r"^G[1-9][0-9]*$")
NOTE_FILE = re.compile(r"^(\d{4}-\d{2}-\d{2})-[a-z0-9]+(?:-[a-z0-9]+)*\.md$")
FRONT_MATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*\n?", re.DOTALL)
PLACEHOLDER = re.compile(r"\bTBD\b|QT-NEW|G-NEW|YYYY-MM-DD|ORCID or @github|Name \(@github\)")
GENERATED = re.compile(r"<!-- qtrans:begin (\w+) -->.*?<!-- qtrans:end \1 -->", re.DOTALL)


# --------------------------------------------------------------------------- loading

class Doc:
    """A markdown file with YAML front matter."""

    def __init__(self, path: Path):
        self.path = path
        self.text = path.read_text(encoding="utf-8")
        m = FRONT_MATTER.match(self.text)
        self.meta: dict = {}
        self.body = self.text
        self.error: str | None = None
        if not m:
            self.error = "missing YAML front matter (the file must start with a --- block)"
            return
        try:
            loaded = yaml.safe_load(m.group(1)) or {}
        except yaml.YAMLError as exc:
            self.error = f"front matter is not valid YAML: {exc}".replace("\n", " ")
            return
        if not isinstance(loaded, dict):
            self.error = "front matter must be a mapping of fields"
            return
        self.meta = loaded
        self.body = self.text[m.end():]

    @property
    def rel(self) -> str:
        return self.path.relative_to(ROOT).as_posix()


def load_config() -> dict:
    path = ROOT / "registry.yml"
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def load_goals() -> dict[str, Doc]:
    goals = {}
    for path in sorted(GOALS.glob("G*.md")):
        goals[path.stem] = Doc(path)
    return goals


def problem_number(pid: str) -> int:
    return int(pid.split("-")[1])


def load_problems() -> dict[str, Doc]:
    problems = {}
    for folder in sorted(PROBLEMS.iterdir() if PROBLEMS.exists() else [], key=lambda p: p.name):
        if folder.is_dir() and folder.name.startswith("QT-"):
            readme = folder / "README.md"
            if readme.exists():
                problems[folder.name] = Doc(readme)
    return dict(sorted(problems.items(), key=lambda kv: problem_number(kv[0]) if PROBLEM_ID.match(kv[0]) else 10**9))


def load_notes(pid: str) -> list[Doc]:
    folder = PROBLEMS / pid / "notes"
    if not folder.exists():
        return []
    return [Doc(p) for p in sorted(folder.glob("*.md"))]


def load_ai_notes(pid: str) -> list[Doc]:
    folder = AI / pid
    if not folder.exists():
        return []
    return [Doc(p) for p in sorted(folder.glob("*.md"))]


def as_list(value) -> list:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def as_date(value) -> dt.date | None:
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    if isinstance(value, str):
        for fmt in ("%Y-%m-%d", "%Y-%m"):
            try:
                return dt.datetime.strptime(value, fmt).date()
            except ValueError:
                pass
    return None


def text(value) -> str:
    return "" if value is None else str(value).strip()


def has_placeholder(doc: Doc) -> bool:
    """Placeholders left in field values or in hand-written text (YAML comments and
    generated blocks are ignored, since they legitimately mention the placeholders)."""
    def walk(v) -> bool:
        if isinstance(v, dict):
            return any(walk(x) for x in v.values())
        if isinstance(v, list):
            return any(walk(x) for x in v)
        return isinstance(v, str) and bool(PLACEHOLDER.search(v))
    return walk(doc.meta) or bool(PLACEHOLDER.search(GENERATED.sub("", doc.body)))


# --------------------------------------------------------------------------- checking

class Report:
    def __init__(self):
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, where: str, msg: str):
        self.errors.append(f"{where}: {msg}")

    def warn(self, where: str, msg: str):
        self.warnings.append(f"{where}: {msg}")


def check_goal(gid: str, doc: Doc, rep: Report):
    if doc.error:
        rep.error(doc.rel, doc.error)
        return
    m = doc.meta
    if m.get("id") != gid:
        rep.error(doc.rel, f"id is {m.get('id')!r}, expected {gid!r} (the file name)")
    if not GOAL_ID.match(gid):
        rep.error(doc.rel, "goal files must be named G<number>.md")
    if not text(m.get("title")):
        rep.error(doc.rel, "title is empty")
    if m.get("status") not in GOAL_STATUSES:
        rep.error(doc.rel, f"status must be one of {sorted(GOAL_STATUSES)}")


def check_problem(pid: str, doc: Doc, problems: dict, goals: dict, cfg: dict, rep: Report):
    where = doc.rel
    if doc.error:
        rep.error(where, doc.error)
        return
    m = doc.meta
    if not PROBLEM_ID.match(pid):
        rep.error(where, "problem folders must be named QT-<number> (no leading zeros)")
    if m.get("id") != pid:
        rep.error(where, f"id is {m.get('id')!r}, expected {pid!r} (the folder name)")
    if not text(m.get("title")):
        rep.error(where, "title is empty")
    status = m.get("status")
    if status not in PROBLEM_STATUSES:
        rep.error(where, f"status must be one of {PROBLEM_STATUSES}")
    if m.get("kind") not in PROBLEM_KINDS:
        rep.error(where, f"kind must be one of {sorted(PROBLEM_KINDS)}")
    sv = m.get("statement_version")
    if not isinstance(sv, int) or sv < 1:
        rep.error(where, "statement_version must be a positive integer")
    if as_date(m.get("created")) is None:
        rep.error(where, "created must be a date (YYYY-MM-DD)")

    goal_ids = as_list(m.get("goals"))
    for g in goal_ids:
        if g not in goals:
            rep.error(where, f"unknown goal {g!r} (no goals/{g}.md)")
    if status in MAIN_LIST and not goal_ids:
        rep.error(where, "an open, under-revision or solved problem must serve at least one goal")

    areas = cfg.get("areas") or {}
    for a in as_list(m.get("areas")):
        if areas and a not in areas:
            rep.error(where, f"unknown area {a!r}; add it to registry.yml first")

    parent = m.get("parent")
    if parent is not None:
        if parent == pid:
            rep.error(where, "a problem cannot be its own parent")
        elif parent not in problems:
            rep.error(where, f"parent {parent!r} does not exist")
        if m.get("relation") not in RELATIONS:
            rep.error(where, f"a sub-problem needs relation: one of {sorted(RELATIONS)}")
    elif m.get("relation") is not None:
        rep.error(where, "relation is set but parent is empty")

    for r in as_list(m.get("related")):
        if not isinstance(r, dict) or "id" not in r:
            rep.error(where, "each related entry needs the form {id: QT-<n>, type: ...}")
            continue
        if r["id"] not in problems:
            rep.error(where, f"related problem {r['id']!r} does not exist")
        if r.get("type") not in RELATED_TYPES:
            rep.error(where, f"related type must be one of {sorted(RELATED_TYPES)}")

    if m.get("ai_use", "none") not in AI_USE:
        rep.error(where, f"ai_use must be one of {sorted(AI_USE)}")

    months = (cfg.get("declarations") or {}).get("expire_after_months", 6)
    today = dt.date.today()
    for w in as_list(m.get("working_on")):
        if not isinstance(w, dict) or not text(w.get("who")):
            rep.error(where, "each working_on entry needs at least who: and since:")
            continue
        since = as_date(w.get("since"))
        if since is None:
            rep.error(where, f"working_on entry for {w['who']!r} needs since: YYYY-MM or YYYY-MM-DD")
        elif (today - since).days > 30.5 * months:
            rep.warn(where, f"working_on declaration by {w['who']!r} is older than {months} months; renew or remove it")

    if status in MAIN_LIST:
        for heading in ("## Statement", "## What counts as a solution"):
            if heading not in doc.body:
                rep.error(where, f"missing section {heading!r}")

    notes = load_notes(pid)
    names = {n.path.name: n for n in notes}
    for n in notes:
        check_note(pid, n, names, sv if isinstance(sv, int) else 1, rep)

    if status == "under-revision" and not any(n.meta.get("kind") in CLAIM_KINDS for n in notes):
        rep.error(where, "under-revision needs a note of kind solution or counterexample")

    if status == "solved":
        check_resolution(pid, doc, names, cfg, rep)
    elif m.get("resolution") not in (None, {}):
        rep.warn(where, "resolution is filled but status is not solved")

    if has_placeholder(doc):
        rep.warn(where, "contains a placeholder (TBD, QT-NEW, YYYY-MM-DD or 'Name (ORCID or @github)') to fill in")


def check_note(pid: str, n: Doc, names: dict, statement_version: int, rep: Report):
    where = n.rel
    if n.error:
        rep.error(where, n.error)
        return
    m = n.meta
    fm = NOTE_FILE.match(n.path.name)
    if not fm:
        rep.error(where, "note files must be named YYYY-MM-DD-short-slug.md (lowercase, hyphens)")
    if m.get("problem") != pid:
        rep.error(where, f"problem is {m.get('problem')!r}, expected {pid!r} (the folder)")
    d = as_date(m.get("date"))
    if d is None:
        rep.error(where, "date must be YYYY-MM-DD")
    elif fm and d.isoformat() != fm.group(1):
        rep.error(where, f"date {d} does not match the file name")
    if not text(m.get("title")):
        rep.error(where, "title is empty")
    kind = m.get("kind")
    if kind not in NOTE_KINDS:
        rep.error(where, f"kind must be one of {NOTE_KINDS}")
    if not text(m.get("responsible")):
        rep.error(where, "responsible must name the human who answers for this note")
    if m.get("ai_use") not in AI_USE:
        rep.error(where, f"ai_use must be one of {sorted(AI_USE)}")
    elif m.get("ai_use") != "none" and not text(m.get("ai_details")):
        rep.warn(where, "ai_use is not none: say in ai_details what the AI did")
    if kind in NEEDS_UNDERSTANDING and m.get("understanding") not in UNDERSTANDING:
        rep.error(where, f"a {kind} note needs understanding: full or partial")
    sv = m.get("statement_version")
    if not isinstance(sv, int) or sv < 1:
        rep.error(where, "statement_version must be a positive integer")
    elif sv > statement_version:
        rep.error(where, f"addresses statement v{sv}, but the problem is at v{statement_version}")
    if kind == "verification":
        target = m.get("verifies")
        if target not in names:
            rep.error(where, f"verifies must name a note in this folder, got {target!r}")
        if not text(m.get("method")):
            rep.error(where, "a verification note must say how the argument was checked (method)")
    if has_placeholder(n):
        rep.warn(where, "contains a placeholder (TBD, QT-NEW, YYYY-MM-DD or 'Name (ORCID or @github)') to fill in")


def check_resolution(pid: str, doc: Doc, names: dict, cfg: dict, rep: Report):
    where = doc.rel
    res = doc.meta.get("resolution")
    if not isinstance(res, dict):
        rep.error(where, "a solved problem needs a resolution block (answer, route, evidence, date)")
        return
    if res.get("answer") not in ANSWERS:
        rep.error(where, f"resolution.answer must be one of {sorted(ANSWERS)}")
    if as_date(res.get("date")) is None:
        rep.error(where, "resolution.date must be YYYY-MM-DD")
    route = res.get("route")
    if route not in ROUTES:
        rep.error(where, f"resolution.route must be one of {sorted(ROUTES)}")
        return
    evidence = text(res.get("evidence"))
    if not evidence:
        rep.error(where, "resolution.evidence is empty")
        return
    if route == "publication":
        return  # curators confirm that the peer-reviewed paper settles the problem
    claim_name = evidence.split("/")[-1]
    claim = names.get(claim_name)
    if claim is None or claim.meta.get("kind") not in CLAIM_KINDS:
        rep.error(where, "resolution.evidence must point to a solution or counterexample note in notes/")
        return
    if claim.meta.get("understanding") != "full":
        rep.error(where, "the claimed solution counts only if its responsible person claims full understanding")
    needed = (cfg.get("verification") or {}).get("independent_verifiers_required", 2)
    author = text(claim.meta.get("responsible"))
    verifiers = {
        text(n.meta.get("responsible"))
        for n in names.values()
        if n.meta.get("kind") == "verification" and n.meta.get("verifies") == claim_name
        and text(n.meta.get("responsible")) not in ("", author)
    }
    if len(verifiers) < needed:
        rep.error(where, f"solved by verification needs {needed} independent verification notes; found {len(verifiers)}")


def check_ai(problems: dict, cfg: dict, rep: Report):
    """ai/ mirrors problems/: ai/QT-n/ holds AI notes (YYYY-MM-DD-slug.md) and, next to each note,
    an optional attachment folder with the same name (YYYY-MM-DD-slug/)."""
    if not AI.exists():
        return
    max_mb = (cfg.get("ai") or {}).get("max_attachment_mb", 10)
    for entry in sorted(AI.iterdir()):
        rel = entry.relative_to(ROOT).as_posix()
        if entry.is_file():
            if entry.name not in ("README.md", "INDEX.md", ".gitkeep"):
                rep.error(rel, "only README.md and INDEX.md sit directly in ai/; AI notes go in ai/QT-<n>/")
            continue
        if not PROBLEM_ID.match(entry.name):
            rep.error(rel, "folders in ai/ are named after a problem: QT-<n>")
            continue
        if entry.name not in problems:
            rep.error(rel, f"no problem {entry.name}: ai/ mirrors problems/, so problems/{entry.name}/ must exist")
            continue
        sv = problems[entry.name].meta.get("statement_version", 1)
        stems = {f.stem for f in entry.glob("*.md")}
        for item in sorted(entry.iterdir()):
            irel = item.relative_to(ROOT).as_posix()
            if item.is_file():
                if item.name == ".gitkeep":
                    continue
                if item.suffix != ".md":
                    rep.error(irel, "AI notes are .md files; other files go in the note's attachment folder")
                    continue
                check_ai_note(entry.name, Doc(item), sv if isinstance(sv, int) else 1, rep)
            elif item.is_dir():
                if item.name not in stems:
                    rep.error(irel, "an attachment folder must have the same name as its note, without .md")
                for f in sorted(item.rglob("*")):
                    if not f.is_file():
                        continue
                    frel = f.relative_to(ROOT).as_posix()
                    if f.suffix.lower() not in AI_ATTACHMENT_EXT:
                        rep.error(frel, f"file type {f.suffix or '(none)'} is not accepted; allowed: "
                                        f"{', '.join(sorted(AI_ATTACHMENT_EXT))}")
                    if f.stat().st_size > max_mb * 1024 * 1024:
                        rep.error(frel, f"larger than {max_mb} MB; link to it instead (registry.yml: ai.max_attachment_mb)")


def check_ai_note(pid: str, n: Doc, statement_version: int, rep: Report):
    where = n.rel
    if n.error:
        rep.error(where, n.error)
        return
    m = n.meta
    fm = NOTE_FILE.match(n.path.name)
    if not fm:
        rep.error(where, "AI notes are named YYYY-MM-DD-short-slug.md (lowercase, hyphens)")
    if m.get("problem") != pid:
        rep.error(where, f"problem is {m.get('problem')!r}, expected {pid!r} (the folder)")
    d = as_date(m.get("date"))
    if d is None:
        rep.error(where, "date must be YYYY-MM-DD")
    elif fm and d.isoformat() != fm.group(1):
        rep.error(where, f"date {d} does not match the file name")
    if not text(m.get("title")):
        rep.error(where, "title is empty")
    if m.get("kind") not in AI_KINDS:
        rep.error(where, f"kind must be one of {AI_KINDS}")
    if not text(m.get("submitted_by")):
        rep.error(where, "submitted_by must name the human who ran the AI and shares this note")
    if not as_list(m.get("tools")):
        rep.error(where, "tools must list the models or tools used")
    if m.get("human_check") not in HUMAN_CHECK:
        rep.error(where, f"human_check must be one of {HUMAN_CHECK}")
    sv = m.get("statement_version")
    if not isinstance(sv, int) or sv < 1:
        rep.error(where, "statement_version must be a positive integer")
    elif sv > statement_version:
        rep.error(where, f"refers to statement v{sv}, but the problem is at v{statement_version}")
    folder = n.path.with_suffix("")
    for a in as_list(m.get("attachments")):
        if not (folder / str(a)).is_file():
            rep.error(where, f"attachment {a!r} not found in {folder.relative_to(ROOT).as_posix()}/")
    promoted = m.get("promoted_to")
    if promoted:
        target = ROOT / str(promoted)
        if not str(promoted).startswith(f"problems/{pid}/notes/") or not target.is_file():
            rep.error(where, f"promoted_to must be an existing note in problems/{pid}/notes/, got {promoted!r}")
    if has_placeholder(n):
        rep.warn(where, "contains a placeholder (QT-NEW, YYYY-MM-DD or 'Name (@github)') to fill in")


def detect_cycles(problems: dict, rep: Report):
    for pid, doc in problems.items():
        seen, cur = {pid}, doc.meta.get("parent")
        while cur is not None and cur in problems:
            if cur in seen:
                rep.error(doc.rel, f"parent chain loops back to {cur}")
                break
            seen.add(cur)
            cur = problems[cur].meta.get("parent")


def cmd_check(_args) -> int:
    cfg = load_config()
    rep = Report()
    goals = load_goals()
    problems = load_problems()
    for gid, doc in goals.items():
        check_goal(gid, doc, rep)
    for pid, doc in problems.items():
        check_problem(pid, doc, problems, goals, cfg, rep)
    detect_cycles(problems, rep)
    check_ai(problems, cfg, rep)
    for w in rep.warnings:
        print(f"warning  {w}")
    for e in rep.errors:
        print(f"ERROR    {e}")
    n_ai = sum(len(load_ai_notes(pid)) for pid in problems)
    print(f"qtrans check: {len(goals)} goals, {len(problems)} problems, {n_ai} AI notes, "
          f"{len(rep.errors)} errors, {len(rep.warnings)} warnings")
    return 1 if rep.errors else 0


# --------------------------------------------------------------------------- indexing

def link(pid: str) -> str:
    """Link to a problem folder from problems/INDEX.md."""
    return f"[{pid}]({pid}/)"


def note_title(n: Doc) -> str:
    return text(n.meta.get("title")) or n.path.stem


def last_activity(pid: str, doc: Doc) -> str:
    dates = [as_date(n.meta.get("date")) for n in load_notes(pid)]
    dates += [as_date(doc.meta.get("last_reviewed")), as_date(doc.meta.get("created"))]
    dates = [d for d in dates if d]
    return max(dates).isoformat() if dates else ""


def children_of(problems: dict) -> dict[str, list[str]]:
    kids = defaultdict(list)
    for pid, doc in problems.items():
        parent = doc.meta.get("parent")
        if parent in problems:
            kids[parent].append(pid)
    return kids


def render_index(problems: dict, goals: dict, cfg: dict) -> str:
    kids = children_of(problems)
    counts = defaultdict(int)
    for doc in problems.values():
        counts[doc.meta.get("status")] += 1
    out = [
        "# Problem index",
        "",
        "> Generated by `python tools/qtrans.py index`. Do not edit by hand.",
        "",
        " · ".join(f"**{counts[s]}** {s}" for s in PROBLEM_STATUSES),
        "",
        "## Main list",
        "",
        "Problems that curators have checked for clarity, relevance, significance and feasibility.",
        "",
    ]

    def tree(pid: str, depth: int):
        doc = problems[pid]
        m = doc.meta
        rel = f" *({m.get('relation')} of {m.get('parent')})*" if m.get("parent") else ""
        goals_s = ", ".join(as_list(m.get("goals"))) or "no goal"
        n_notes = len(load_notes(pid))
        n_ai = len(load_ai_notes(pid))
        ai_s = f" · {n_ai} AI note{'s' if n_ai != 1 else ''}" if n_ai else ""
        out.append(f"{'  ' * depth}- **{link(pid)}** {text(m.get('title'))} · `{m.get('status')}` · "
                   f"{goals_s} · {n_notes} note{'s' if n_notes != 1 else ''}{ai_s}{rel}")
        for child in kids.get(pid, []):
            if problems[child].meta.get("status") in MAIN_LIST:
                tree(child, depth + 1)

    roots = [pid for pid, d in problems.items()
             if d.meta.get("status") in MAIN_LIST
             and not (d.meta.get("parent") in problems and problems[d.meta["parent"]].meta.get("status") in MAIN_LIST)]
    if roots:
        for pid in roots:
            tree(pid, 0)
    else:
        out.append("*No curated problems yet.*")
    out.append("")

    out += ["## By goal", ""]
    for gid, gdoc in goals.items():
        members = [pid for pid, d in problems.items() if gid in as_list(d.meta.get("goals"))
                   and d.meta.get("status") != "retired"]
        out.append(f"### [{gid}](../goals/{gid}.md) · {text(gdoc.meta.get('title'))}")
        out.append("")
        if not members:
            out += ["*No problems yet.*", ""]
            continue
        out += ["| Problem | Title | Status | Areas | Last activity |", "| --- | --- | --- | --- | --- |"]
        for pid in members:
            m = problems[pid].meta
            out.append(f"| {link(pid)} | {text(m.get('title'))} | `{m.get('status')}` | "
                       f"{', '.join(as_list(m.get('areas')))} | {last_activity(pid, problems[pid])} |")
        out.append("")

    proposals = [pid for pid, d in problems.items() if d.meta.get("status") == "proposed"]
    out += ["## Proposals awaiting curation", ""]
    if proposals:
        out += ["| Problem | Title | Source | Created |", "| --- | --- | --- | --- |"]
        for pid in proposals:
            m = problems[pid].meta
            out.append(f"| {link(pid)} | {text(m.get('title'))} | {text(m.get('source'))} | {text(m.get('created'))} |")
    else:
        out.append("*None.*")
    out.append("")

    out += ["## Work declarations", "",
            "Public and non-exclusive: anyone may work on any problem. Details stay in private working-group channels.", ""]
    rows = []
    for pid, d in problems.items():
        for w in as_list(d.meta.get("working_on")):
            if isinstance(w, dict):
                rows.append(f"| {link(pid)} | {text(w.get('who'))} | {text(w.get('since'))} | {text(w.get('contact'))} |")
    out += (["| Problem | Who | Since | Contact |", "| --- | --- | --- | --- |"] + rows) if rows else ["*None.*"]
    out.append("")

    retired = [pid for pid, d in problems.items() if d.meta.get("status") == "retired"]
    if retired:
        out += ["## Retired", ""]
        out += [f"- {link(pid)} {text(problems[pid].meta.get('title'))}" for pid in retired]
        out.append("")
    return "\n".join(out)


def render_ai_table(pid: str, prefix: str) -> list[str]:
    rows = ["| Date | Kind | AI note | Submitted by | Tools | Human check | Promoted to |",
            "| --- | --- | --- | --- | --- | --- | --- |"]
    for n in sorted(load_ai_notes(pid), key=lambda x: x.path.name, reverse=True):
        m = n.meta
        promoted = text(m.get("promoted_to"))
        promoted_s = f"[note]({prefix}../{promoted})" if promoted else ""
        rows.append(f"| {text(m.get('date'))} | {text(m.get('kind'))} | [{note_title(n)}]({prefix}{pid}/{n.path.name}) | "
                    f"{text(m.get('submitted_by'))} | {', '.join(map(str, as_list(m.get('tools'))))} | "
                    f"{text(m.get('human_check'))} | {promoted_s} |")
    return rows


def render_notes_block(pid: str) -> str:
    ai_notes = load_ai_notes(pid)
    ai_part = (["", f"**AI notes** ({len(ai_notes)}): material produced with AI and shared as is, not reviewed "
                    "for correctness. See [ai/README.md](../../ai/README.md).", ""]
               + render_ai_table(pid, "../../ai/")) if ai_notes else []
    notes = load_notes(pid)
    if not notes:
        return "\n".join(["*No notes yet.*"] + ai_part)
    names = {n.path.name: n for n in notes}
    verified = defaultdict(list)
    for n in notes:
        target = n.meta.get("verifies")
        if n.meta.get("kind") == "verification" and target in names:
            who = text(n.meta.get("responsible"))
            if who and who != text(names[target].meta.get("responsible")):  # self-checks do not count
                verified[target].append(who)
    lines = ["| Date | Kind | Note | Responsible | AI use | Verified by |", "| --- | --- | --- | --- | --- | --- |"]
    for n in sorted(notes, key=lambda x: x.path.name, reverse=True):
        m = n.meta
        lines.append(f"| {text(m.get('date'))} | {text(m.get('kind'))} | [{note_title(n)}](notes/{n.path.name}) | "
                     f"{text(m.get('responsible'))} | {text(m.get('ai_use'))} | {', '.join(verified.get(n.path.name, []))} |")
    return "\n".join(lines + ai_part)


def render_subproblems_block(pid: str, problems: dict) -> str:
    kids = children_of(problems).get(pid, [])
    if not kids:
        return "*None yet.*"
    return "\n".join(f"- [{k}](../{k}/) {text(problems[k].meta.get('title'))} · "
                     f"*{problems[k].meta.get('relation')}* · `{problems[k].meta.get('status')}`" for k in kids)


def render_goal_block(gid: str, problems: dict) -> str:
    rows = [f"- [{pid}](../problems/{pid}/) {text(d.meta.get('title'))} · `{d.meta.get('status')}`"
            for pid, d in problems.items()
            if gid in as_list(d.meta.get("goals")) and d.meta.get("status") != "retired"]
    return "\n".join(rows) if rows else "*None yet.*"


def replace_block(content: str, name: str, inner: str) -> str:
    pattern = re.compile(rf"(<!-- qtrans:begin {name} -->)(.*?)(<!-- qtrans:end {name} -->)", re.DOTALL)
    if not pattern.search(content):
        return content
    return pattern.sub(lambda m: f"{m.group(1)}\n{inner}\n{m.group(3)}", content, count=1)


def render_credits(problems: dict, goals: dict) -> str:
    roles = defaultdict(lambda: defaultdict(list))
    for gid, g in goals.items():
        for s in as_list(g.meta.get("stewards")):
            roles[text(s)]["stewarded goal"].append(gid)
    for pid, d in problems.items():
        for p in as_list(d.meta.get("posed_by")):
            roles[text(p)]["posed"].append(pid)
        for c in as_list(d.meta.get("curators")):
            roles[text(c)]["curated"].append(pid)
        for n in load_notes(pid):
            kind = text(n.meta.get("kind"))
            ref = f"{pid}/{n.path.stem}"
            people = [n.meta.get("responsible")] + as_list(n.meta.get("contributors"))
            for person in people:
                roles[text(person)][kind].append(ref)
    roles.pop("", None)
    roles.pop("TBD", None)
    out = ["# Credits", "", "> Generated by `python tools/qtrans.py index` from problem pages and notes. "
           "Do not edit by hand.", ""]
    if not roles:
        return "\n".join(out + ["*No contributions recorded yet.*", ""])
    out += ["| Person | Contributions |", "| --- | --- |"]
    for person in sorted(roles, key=str.lower):
        parts = [f"{role}: {', '.join(items)}" for role, items in sorted(roles[person].items())]
        out.append(f"| {person} | {'; '.join(parts)} |")
    return "\n".join(out + [""])


def render_ai_index(problems: dict) -> str:
    out = ["# AI notes index", "",
           "> Generated by `python tools/qtrans.py index`. Do not edit by hand.", "",
           "AI notes are shared as they are and are not reviewed for correctness. They count as progress only "
           "once a human takes one up in a note in the problem's `notes/` folder (see [README.md](README.md)).", ""]
    total = 0
    for pid, doc in problems.items():
        notes = load_ai_notes(pid)
        if not notes:
            continue
        total += len(notes)
        out += [f"## [{pid}](../problems/{pid}/) · {text(doc.meta.get('title'))}", ""]
        out += render_ai_table(pid, "")
        out.append("")
    if not total:
        out += ["*No AI notes yet.*", ""]
    return "\n".join(out)


def cmd_index(args) -> int:
    cfg = load_config()
    goals = load_goals()
    problems = load_problems()
    broken = [d.rel for d in list(goals.values()) + list(problems.values()) if d.error]
    if broken:
        print("qtrans index: fix these files first (run check):\n  " + "\n  ".join(broken))
        return 1
    targets: dict[Path, str] = {
        PROBLEMS / "INDEX.md": render_index(problems, goals, cfg),
        ROOT / "CREDITS.md": render_credits(problems, goals),
    }
    if AI.exists():
        targets[AI / "INDEX.md"] = render_ai_index(problems)
    for pid, doc in problems.items():
        new = replace_block(doc.text, "notes", render_notes_block(pid))
        new = replace_block(new, "subproblems", render_subproblems_block(pid, problems))
        targets[doc.path] = new
    for gid, doc in goals.items():
        targets[doc.path] = replace_block(doc.text, "problems", render_goal_block(gid, problems))

    stale = []
    for path, content in targets.items():
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current != content:
            stale.append(path.relative_to(ROOT).as_posix())
            if not args.check:
                path.write_text(content, encoding="utf-8")
    if args.check:
        if stale:
            print("qtrans index --check: out of date:\n  " + "\n  ".join(stale))
            print("Run: python tools/qtrans.py index")
            return 1
        print("qtrans index --check: up to date")
        return 0
    print(f"qtrans index: updated {len(stale)} file(s)" + ("".join(f"\n  {s}" for s in stale)))
    return 0


# --------------------------------------------------------------------------- scaffolding

def set_field(content: str, field: str, value: str) -> str:
    pattern = re.compile(rf"^({re.escape(field)}:)[^\n#]*?(\s*#.*)?$", re.MULTILINE)
    return pattern.sub(lambda m: f"{m.group(1)} {value}{m.group(2) or ''}", content, count=1)


def cmd_new_problem(args) -> int:
    problems = load_problems()
    goals = load_goals()
    numbers = [problem_number(p) for p in problems if PROBLEM_ID.match(p)]
    pid = f"QT-{max(numbers, default=0) + 1}"
    if args.parent and args.parent not in problems:
        sys.exit(f"qtrans: parent {args.parent} does not exist")
    if args.parent and args.relation not in RELATIONS:
        sys.exit(f"qtrans: a sub-problem needs --relation, one of {sorted(RELATIONS)}")
    for g in args.goal:
        if g not in goals:
            sys.exit(f"qtrans: unknown goal {g}")
    today = dt.date.today().isoformat()
    content = (TEMPLATES / "problem.md").read_text(encoding="utf-8")
    title = args.title.replace('"', "'")
    content = set_field(content, "id", pid)
    content = set_field(content, "title", f'"{title}"')
    content = set_field(content, "created", today)
    content = set_field(content, "last_reviewed", today)
    if args.goal:
        content = set_field(content, "goals", "[" + ", ".join(args.goal) + "]")
    if args.parent:
        content = set_field(content, "parent", args.parent)
        content = set_field(content, "relation", args.relation)
    content = content.replace("# QT-NEW · Short descriptive title", f"# {pid} · {title}")
    content = content.replace("YYYY-MM-DD", today)
    folder = PROBLEMS / pid
    (folder / "notes").mkdir(parents=True)
    (folder / "notes" / ".gitkeep").write_text("", encoding="utf-8")
    (folder / "README.md").write_text(content, encoding="utf-8")
    print(f"Created problems/{pid}/README.md. Fill in the statement, then run: python tools/qtrans.py index")
    return 0


def slugify(s: str) -> str:
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", s.lower())).strip("-") or "note"


def cmd_new_note(args) -> int:
    problems = load_problems()
    if args.problem not in problems:
        sys.exit(f"qtrans: unknown problem {args.problem}")
    if args.kind not in NOTE_KINDS:
        sys.exit(f"qtrans: --kind must be one of {NOTE_KINDS}")
    today = dt.date.today().isoformat()
    sv = problems[args.problem].meta.get("statement_version", 1)
    content = (TEMPLATES / "note.md").read_text(encoding="utf-8")
    content = set_field(content, "problem", args.problem)
    content = set_field(content, "date", today)
    content = set_field(content, "kind", args.kind)
    content = set_field(content, "statement_version", str(sv))
    path = PROBLEMS / args.problem / "notes" / f"{today}-{slugify(args.slug)}.md"
    if path.exists():
        sys.exit(f"qtrans: {path.relative_to(ROOT)} already exists; pick another --slug")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    print(f"Created {path.relative_to(ROOT).as_posix()}")
    return 0


def cmd_new_ai_note(args) -> int:
    problems = load_problems()
    if args.problem not in problems:
        sys.exit(f"qtrans: unknown problem {args.problem}")
    if args.kind not in AI_KINDS:
        sys.exit(f"qtrans: --kind must be one of {AI_KINDS}")
    today = dt.date.today().isoformat()
    sv = problems[args.problem].meta.get("statement_version", 1)
    content = (TEMPLATES / "ai-note.md").read_text(encoding="utf-8")
    content = set_field(content, "problem", args.problem)
    content = set_field(content, "date", today)
    content = set_field(content, "kind", args.kind)
    content = set_field(content, "statement_version", str(sv))
    path = AI / args.problem / f"{today}-{slugify(args.slug)}.md"
    if path.exists():
        sys.exit(f"qtrans: {path.relative_to(ROOT)} already exists; pick another --slug")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    print(f"Created {path.relative_to(ROOT).as_posix()}; put attachments in {path.with_suffix('').relative_to(ROOT).as_posix()}/")
    return 0


# --------------------------------------------------------------------------- Zulip conversion

INLINE_MATH = re.compile(r"\$\$(.+?)\$\$")
MENTION = re.compile(r"@_?\*\*([^*|]+)(?:\|\d+)?\*\*")
STREAM_LINK = re.compile(r"#\*\*([^*>]+)(?:>([^*@]+))?(?:@\d+)?\*\*")
FENCE_OPEN = re.compile(r"^(\s*)(`{3,}|~{3,})\s*([\w-]*)\s*(.*)$")
INLINE_CODE = re.compile(r"(`+[^`]*`+)")


def zulip_to_github(src: str) -> str:
    """Convert Zulip markdown to GitHub markdown.

    Zulip writes inline math as $$...$$ and GitHub as $...$; display math in a
    ```math block works on both. Mentions and channel links become plain text,
    and ```quote / ```spoiler blocks become a blockquote / <details> element.
    """
    out: list[str] = []
    stack: list[tuple[str, str]] = []  # (fence, kind) where kind is quote, spoiler or code
    for line in src.splitlines():
        m = FENCE_OPEN.match(line)
        if m and stack and m.group(2) == stack[-1][0] and not m.group(3) and not m.group(4):
            fence, kind = stack.pop()
            if kind == "spoiler":
                out += ["", "</details>"]
            elif kind == "code":
                out.append(line)
            continue
        if m and m.group(3) in ("quote", "spoiler") and not (stack and stack[-1][1] == "code"):
            kind = m.group(3)
            stack.append((m.group(2), kind))
            if kind == "spoiler":
                out += [f"<details><summary>{m.group(4).strip() or 'Details'}</summary>", ""]
            continue
        if m and not (stack and stack[-1][1] == "code"):
            stack.append((m.group(2), "code"))
            out.append(("> " if any(k == "quote" for _, k in stack[:-1]) else "") + line)
            continue
        in_code = bool(stack and stack[-1][1] == "code")
        if not in_code:
            parts = INLINE_CODE.split(line)  # odd indices are `code spans`, left untouched
            for i in range(0, len(parts), 2):
                p = INLINE_MATH.sub(lambda mm: f"${mm.group(1).strip()}$", parts[i])
                p = MENTION.sub(lambda mm: mm.group(1), p)
                parts[i] = STREAM_LINK.sub(lambda mm: f"#{mm.group(1)}" + (f" > {mm.group(2)}" if mm.group(2) else ""), p)
            line = "".join(parts)
        if any(k == "quote" for _, k in stack):
            line = "> " + line if line else ">"
        out.append(line)
    return "\n".join(out) + ("\n" if src.endswith("\n") else "")


def cmd_from_zulip(args) -> int:
    src = Path(args.file).read_text(encoding="utf-8") if args.file else sys.stdin.read()
    sys.stdout.write(zulip_to_github(src))
    return 0


# --------------------------------------------------------------------------- main

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="qtrans", description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check", help="validate the registry")
    p_index = sub.add_parser("index", help="regenerate index, credits and generated blocks")
    p_index.add_argument("--check", action="store_true", help="only report whether files are out of date")
    p_new = sub.add_parser("new-problem", help="create the next problem folder from the template")
    p_new.add_argument("--title", required=True)
    p_new.add_argument("--goal", action="append", default=[], help="goal id, repeatable")
    p_new.add_argument("--parent", help="parent problem for a sub-problem, e.g. QT-3")
    p_new.add_argument("--relation", help=f"relation to the parent: {', '.join(sorted(RELATIONS))}")
    p_note = sub.add_parser("new-note", help="create a dated note for a problem")
    p_note.add_argument("problem")
    p_note.add_argument("--slug", required=True)
    p_note.add_argument("--kind", required=True, choices=NOTE_KINDS)
    p_ai = sub.add_parser("new-ai-note", help="create a dated AI note for a problem in ai/")
    p_ai.add_argument("problem")
    p_ai.add_argument("--slug", required=True)
    p_ai.add_argument("--kind", required=True, choices=AI_KINDS)
    p_z = sub.add_parser("from-zulip", help="convert Zulip markdown to GitHub markdown")
    p_z.add_argument("file", nargs="?")
    args = parser.parse_args(argv)
    return {
        "check": cmd_check,
        "index": cmd_index,
        "new-problem": cmd_new_problem,
        "new-note": cmd_new_note,
        "new-ai-note": cmd_new_ai_note,
        "from-zulip": cmd_from_zulip,
    }[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
