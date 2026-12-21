#!/usr/bin/env python3
"""Post registry events to Zulip: problem proposals, new problems and goals, and their status changes.

Run by .github/workflows/registry-to-zulip.yml in one of two modes:

  python3 tools/registry_to_zulip.py proposal   a "Propose a problem" issue was opened
                                                 -> topic "Proposal: <title>" in #Problems, reply on the issue
  python3 tools/registry_to_zulip.py bootstrap  one-off: open a topic for every existing problem and goal
  python3 tools/registry_to_zulip.py push       commits reached main
                                                 -> new problem page: topic "QT-n: <title>" in #Problems
                                                    (plus a line in the parent's topic and in each goal's topic)
                                                 -> new goal page:    topic "Gn: <title>" in #Goals
                                                 -> status, statement version or title changed: an update
                                                    in the existing topic

Environment:
  ZULIP_SITE, ZULIP_BOT_EMAIL, ZULIP_BOT_API_KEY      the same bot and secrets as the paper bot
  ZULIP_PROBLEMS_CHANNEL, ZULIP_GOALS_CHANNEL         channel names, e.g. Problems and Goals
  ZULIP_PROBLEMS_CHANNEL_ID                            optional; lets the issue reply link to the topic
  GITHUB_TOKEN, GITHUB_REPOSITORY, GITHUB_SERVER_URL   provided by GitHub Actions
  GITHUB_EVENT_PATH or ISSUE_NUMBER                    proposal mode
  BEFORE_SHA, AFTER_SHA                                push mode
  DRY_RUN=1                                            print instead of posting

Requires PyYAML (tools/requirements.txt). Shares helpers with tools/paper_to_zulip.py.
"""
from __future__ import annotations

import base64
import json
import os
import posixpath
import re
import subprocess
import sys
import urllib.error

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paper_to_zulip import (  # noqa: E402  (shared helpers)
    TOPIC_MAX, comment_on_issue, field, http, load_issue, parse_form, to_zulip_math, zulip_hash,
)

FRONT_MATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*\n?", re.DOTALL)
PROBLEM_PAGE = re.compile(r"^problems/(QT-\d+)/README\.md$")
GOAL_PAGE = re.compile(r"^goals/(G\d+)\.md$")
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
MAX_POSTS = 15            # safety limit per run, e.g. for a bulk import
EXCERPT_CHARS = 900
SECTION_CHARS = 1500


# --------------------------------------------------------------------------- settings

def repo_url() -> str:
    server = os.environ.get("GITHUB_SERVER_URL", "https://github.com")
    return f"{server}/{os.environ.get('GITHUB_REPOSITORY', 'SimonApers/quantum-transducers')}"


def problems_channel() -> str:
    return os.environ.get("ZULIP_PROBLEMS_CHANNEL", "Problems")


def goals_channel() -> str:
    return os.environ.get("ZULIP_GOALS_CHANNEL", "Goals")


# --------------------------------------------------------------------------- Zulip

def cut(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def topic_name(text: str) -> str:
    return cut(re.sub(r"\s+", " ", text).strip(), TOPIC_MAX)


def topic_mention(channel: str, topic: str) -> str:
    """Zulip markup for a link to a topic: #**channel>topic**."""
    return f"#**{channel}>{topic}**"


def post(channel: str, topic: str, content: str) -> None:
    if os.environ.get("DRY_RUN"):
        print(f"\n=== Zulip #{channel} > {topic}\n{content}")
        return
    email, key = os.environ.get("ZULIP_BOT_EMAIL", ""), os.environ.get("ZULIP_BOT_API_KEY", "")
    if not email or not key:
        sys.exit("ZULIP_BOT_EMAIL or ZULIP_BOT_API_KEY is not set: add them under Settings > Secrets and variables > Actions.")
    auth = base64.b64encode(f"{email}:{key}".encode()).decode()
    site = os.environ["ZULIP_SITE"].rstrip("/")
    try:
        raw = http(f"{site}/api/v1/messages", headers={"Authorization": f"Basic {auth}"},
                   data={"type": "stream", "to": channel, "topic": topic, "content": content})
    except urllib.error.HTTPError as exc:
        sys.exit(f"Zulip refused the message to #{channel} > {topic} ({exc.code}): {exc.read().decode(errors='replace')}")
    reply = json.loads(raw)
    if reply.get("result") != "success":
        sys.exit(f"Zulip refused the message to #{channel} > {topic}: {reply}")


# --------------------------------------------------------------------------- markdown pages

def split_page(text: str | None) -> tuple[dict, str]:
    if not text:
        return {}, ""
    m = FRONT_MATTER.match(text)
    if not m:
        return {}, text
    try:
        meta = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError:
        meta = {}
    return (meta if isinstance(meta, dict) else {}), text[m.end():]


def section(body: str, heading: str) -> str:
    m = re.search(rf"^## {re.escape(heading)}\s*$(.*?)(?=^## |\Z)", body, re.MULTILINE | re.DOTALL)
    return m.group(1).strip() if m else ""


def absolutize_links(text: str, page_path: str) -> str:
    """Turn relative links such as ../../goals/G1.md into GitHub URLs."""
    base_dir = posixpath.dirname(page_path)

    def fix(m: re.Match) -> str:
        target = m.group(2)
        if re.match(r"^[a-z]+:|^#", target):
            return m.group(0)
        path = posixpath.normpath(posixpath.join(base_dir, target))
        return f"{m.group(1)}({repo_url()}/blob/main/{path})"
    return re.sub(r"(\[[^\]]*\])\(([^)\s]+)\)", fix, text)


def excerpt(text: str, limit: int = EXCERPT_CHARS) -> str:
    """Leading paragraphs of a section, cut at a paragraph boundary and never inside a code block."""
    paragraphs = [p for p in re.split(r"\n\s*\n", text) if p.strip() and not p.lstrip().startswith(">")]
    out: list[str] = []
    for p in paragraphs:
        if out and len("\n\n".join(out + [p])) > limit:
            break
        out.append(p)
    result = "\n\n".join(out)
    if result.count("```") % 2:                       # unbalanced fence: drop the open block
        result = result[: result.rfind("```")].rstrip()
    truncated = len(result) < len("\n\n".join(paragraphs).strip())
    return result + ("\n\n…" if truncated else "")


def link(label: str, url: str) -> str:
    return f"[{label}]({url})"


def as_list(value) -> list:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


# --------------------------------------------------------------------------- git

def git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def object_exists(rev: str) -> bool:
    return subprocess.run(["git", "cat-file", "-e", f"{rev}^{{commit}}"], capture_output=True).returncode == 0


def show(rev: str, path: str) -> str | None:
    result = subprocess.run(["git", "show", f"{rev}:{path}"], capture_output=True, text=True)
    return result.stdout if result.returncode == 0 else None


def changed_pages(before: str, after: str) -> list[tuple[str, str, str]]:
    """(status letter, old path, new path) for problem and goal pages changed between two commits."""
    out = []
    for line in git("diff", "--name-status", "-M", before, after, "--", "problems", "goals").splitlines():
        parts = line.split("\t")
        letter, old = parts[0][0], parts[1]
        new = parts[2] if len(parts) > 2 else parts[1]
        if letter == "D":
            continue
        if PROBLEM_PAGE.match(new) or GOAL_PAGE.match(new):
            out.append((letter, old, new))
    return out


def last_commit(before: str, after: str, path: str) -> str:
    info = git("log", "-1", "--format=%h by %an", f"{before}..{after}", "--", path).strip()
    return f" ({info})" if info else ""


# --------------------------------------------------------------------------- problem and goal messages

def page_url(path: str) -> str:
    return f"{repo_url()}/blob/main/{path}"


def problem_topic(meta: dict, pid: str) -> str:
    return topic_name(f"{pid}: {meta.get('title') or 'untitled'}")


def goal_topic(meta: dict, gid: str) -> str:
    return topic_name(f"{gid}: {meta.get('title') or 'untitled'}")


def goal_titles(after: str) -> dict[str, str]:
    titles = {}
    for path in git("ls-tree", "--name-only", f"{after}:goals").split():
        m = re.match(r"^(G\d+)\.md$", path)
        if m:
            meta, _ = split_page(show(after, f"goals/{path}"))
            titles[m.group(1)] = meta.get("title") or ""
    return titles


def problem_intro(pid: str, path: str, meta: dict, body: str, goals: dict[str, str], after: str) -> str:
    gl = [f"{g}" + (f" ({goals[g]})" if goals.get(g) else "") for g in as_list(meta.get("goals"))]
    lines = [f"**{pid}: {meta.get('title', '')}** · `{meta.get('status', '?')}` · statement v{meta.get('statement_version', 1)}",
             " · ".join(filter(None, [
                 link("Problem page", page_url(path)),
                 "goals: " + ", ".join(gl) if gl else "",
                 f"areas: {', '.join(map(str, as_list(meta.get('areas'))))}" if meta.get("areas") else "",
                 link(f"tracking issue #{meta['tracking_issue']}", f"{repo_url()}/issues/{meta['tracking_issue']}")
                 if meta.get("tracking_issue") else "",
             ]))]
    if meta.get("parent"):
        parent_meta, _ = split_page(show(after, f"problems/{meta['parent']}/README.md"))
        lines.append(f"Sub-problem of {topic_mention(problems_channel(), problem_topic(parent_meta, meta['parent']))}"
                     f" ({meta.get('relation') or 'related'})")
    statement = excerpt(absolutize_links(section(body, "Statement"), path))
    if statement:
        lines += ["", "**Statement**", to_zulip_math(statement)]
    lines += ["", f"Full statement, known results and solution criteria: {link('problem page', page_url(path))}.",
              f"This topic is for public discussion of {pid}. When something here is worth keeping, record it on GitHub "
              "with the \"Report progress\" form (kind `digest` for a summary of this thread)."]
    return "\n".join(lines)


def problem_update(pid: str, path: str, old: dict, new: dict, commit: str) -> str | None:
    changes = []
    if old.get("status") != new.get("status"):
        changes.append(f"**Status:** `{old.get('status')}` → `{new.get('status')}`")
        res = new.get("resolution") if new.get("status") == "solved" else None
        if isinstance(res, dict):
            changes.append(f"Resolution: {res.get('answer', '?')}, by {res.get('route', '?')} ({res.get('evidence', '')}).")
    if old.get("statement_version") != new.get("statement_version"):
        changes.append(f"**Statement revised:** v{old.get('statement_version')} → v{new.get('statement_version')}. "
                       f"{link('Read the new statement', page_url(path))}.")
    if old.get("title") != new.get("title"):
        changes.append(f"**Renamed:** {old.get('title')} → {new.get('title')}. Moderators: rename this topic to "
                       f"`{problem_topic(new, pid)}` so the discussion stays together.")
    if not changes:
        return None
    return "\n".join(changes) + f"\n\n{link('Problem page', page_url(path))}{commit}"


def goal_intro(gid: str, path: str, meta: dict, body: str, problems: list[tuple[str, str]]) -> str:
    lines = [f"**{gid}: {meta.get('title', '')}** · `{meta.get('status', '?')}`", link("Goal page", page_url(path))]
    aim = excerpt(absolutize_links(section(body, "Aim"), path))
    if aim:
        lines += ["", "**Aim**", to_zulip_math(aim)]
    milestones = excerpt(absolutize_links(section(body, "Milestones"), path), 600)
    if milestones:
        lines += ["", "**Milestones**", to_zulip_math(milestones)]
    served = ", ".join(topic_mention(problems_channel(), t) for _, t in problems) or "none yet"
    lines += ["", f"**Problems serving this goal:** {served}", "",
              f"This topic is for discussing {gid}: its framing, milestones and challenges. "
              "To record a formal objection to the goal, use the \"Challenge\" form on GitHub."]
    return "\n".join(lines)


def goal_update(gid: str, path: str, old: dict, new: dict, commit: str) -> str | None:
    changes = []
    if old.get("status") != new.get("status"):
        changes.append(f"**Status:** `{old.get('status')}` → `{new.get('status')}`")
    if old.get("title") != new.get("title"):
        changes.append(f"**Renamed:** {old.get('title')} → {new.get('title')}. Moderators: rename this topic to "
                       f"`{goal_topic(new, gid)}`.")
    if not changes:
        return None
    return "\n".join(changes) + f"\n\n{link('Goal page', page_url(path))}{commit}"


AI_NOTE = re.compile(r"^ai/(QT-\d+)/\d{4}-\d{2}-\d{2}-[^/]+\.md$")


def ai_note_messages(before: str, after: str) -> list[tuple[str, str, str]]:
    """New AI notes, and AI notes newly taken up (promoted_to set), posted in their problem's topic."""
    out = []
    for line in git("diff", "--name-status", "-M", before, after, "--", "ai").splitlines():
        parts = line.split("\t")
        letter, old, new = parts[0][0], parts[1], parts[-1]
        m = AI_NOTE.match(new)
        if letter == "D" or not m:
            continue
        pid = m.group(1)
        meta, _ = split_page(show(after, new))
        old_meta, _ = split_page(show(before, old)) if letter != "A" else ({}, "")
        problem_meta, _ = split_page(show(after, f"problems/{pid}/README.md"))
        if not meta or not problem_meta:
            continue
        note = link(to_zulip_math(str(meta.get("title") or new.rsplit("/", 1)[-1])), page_url(new))
        if not old_meta:
            tools = ", ".join(str(t) for t in as_list(meta.get("tools"))) or "?"
            text = (f"New AI note ({meta.get('kind', '?')}): {note}\n"
                    f"Submitted by {meta.get('submitted_by') or '?'} · tools: {tools} · "
                    f"human check: `{meta.get('human_check', '?')}`\n"
                    "_Shared as is, not reviewed for correctness._")
        elif meta.get("promoted_to") and meta.get("promoted_to") != old_meta.get("promoted_to"):
            text = f"The AI note {note} was taken up in {link('a progress note', page_url(meta['promoted_to']))}."
        else:
            continue
        out.append((problems_channel(), problem_topic(problem_meta, pid), text))
    return out


def problems_for_goal(after: str, gid: str) -> list[tuple[str, str]]:
    found = []
    for entry in git("ls-tree", "--name-only", f"{after}:problems").split():
        if re.match(r"^QT-\d+$", entry):
            meta, _ = split_page(show(after, f"problems/{entry}/README.md"))
            if gid in as_list(meta.get("goals")) and meta.get("status") != "retired":
                found.append((entry, problem_topic(meta, entry)))
    return sorted(found, key=lambda x: int(x[0].split("-")[1]))


# --------------------------------------------------------------------------- modes

def run_push(bootstrap: bool = False) -> int:
    """Post for pages changed between BEFORE_SHA and AFTER_SHA. With bootstrap=True, open a topic for
    every existing problem and goal (one-off setup), without the cross-posted lines."""
    after = os.environ.get("AFTER_SHA") or "HEAD"
    before = os.environ.get("BEFORE_SHA", "")
    if bootstrap:
        before = EMPTY_TREE
    elif not before or set(before) == {"0"} or not object_exists(before):
        before = f"{after}~1" if object_exists(f"{after}~1") else EMPTY_TREE
    messages: list[tuple[str, str, str]] = []
    goals = goal_titles(after)

    for letter, old_path, new_path in changed_pages(before, after):
        new_meta, new_body = split_page(show(after, new_path))
        old_meta, _ = split_page(show(before, old_path)) if letter != "A" else ({}, "")
        commit = "" if bootstrap else last_commit(before, after, new_path)
        if not new_meta.get("id"):
            continue
        if m := PROBLEM_PAGE.match(new_path):
            pid = m.group(1)
            topic = problem_topic(new_meta, pid)
            if not old_meta:
                messages.append((problems_channel(), topic, problem_intro(pid, new_path, new_meta, new_body, goals, after)))
                if new_meta.get("parent") and not bootstrap:
                    parent_meta, _ = split_page(show(after, f"problems/{new_meta['parent']}/README.md"))
                    messages.append((problems_channel(), problem_topic(parent_meta, new_meta["parent"]),
                                     f"New sub-problem ({new_meta.get('relation') or 'related'}): "
                                     f"{topic_mention(problems_channel(), topic)}"))
                for g in ([] if bootstrap else as_list(new_meta.get("goals"))):
                    if g in goals:
                        messages.append((goals_channel(), goal_topic({"title": goals[g]}, g),
                                         f"New problem serving {g}: {topic_mention(problems_channel(), topic)} "
                                         f"· `{new_meta.get('status', '?')}`"))
            elif update := problem_update(pid, new_path, old_meta, new_meta, commit):
                messages.append((problems_channel(), problem_topic(old_meta, pid), update))
        elif m := GOAL_PAGE.match(new_path):
            gid = m.group(1)
            if not old_meta:
                messages.append((goals_channel(), goal_topic(new_meta, gid),
                                 goal_intro(gid, new_path, new_meta, new_body, problems_for_goal(after, gid))))
            elif update := goal_update(gid, new_path, old_meta, new_meta, commit):
                messages.append((goals_channel(), goal_topic(old_meta, gid), update))

    if not bootstrap:
        messages += ai_note_messages(before, after)

    if len(messages) > MAX_POSTS:
        print(f"warning: {len(messages)} messages, posting only the first {MAX_POSTS}", file=sys.stderr)
    for channel, topic, content in messages[:MAX_POSTS]:
        post(channel, topic, content)
    print(f"{min(len(messages), MAX_POSTS)} message(s) posted")
    return 0


def run_proposal() -> int:
    issue = load_issue()
    fields = parse_form(issue.get("body") or "")
    title = field(fields, "Short title") or re.sub(r"^\[Proposal\]\s*", "", issue.get("title", ""), flags=re.I)
    title = title.strip() or f"issue {issue['number']}"
    topic = topic_name(f"Proposal: {title}")
    who = field(fields, "Posed by") or issue.get("user", {}).get("login", "someone")

    def block(heading: str, *names: str) -> list[str]:
        text = field(fields, *names)
        return ["", f"**{heading}**", to_zulip_math(cut(text, SECTION_CHARS))] if text else []

    lines = [f"**Proposal: {title}** ({field(fields, 'Kind') or 'question'}) · proposed by {who} in "
             f"{link('GitHub issue #' + str(issue['number']), issue['html_url'])}",
             " · ".join(filter(None, [
                 "goals: " + field(fields, "Goal(s) it serves").replace("\n", ", ") if field(fields, "Goal(s) it serves") else "",
                 "parent: " + field(fields, "Parent problem") if field(fields, "Parent problem") else "",
                 "source: " + field(fields, "Source") if field(fields, "Source") else "",
                 "AI use: " + field(fields, "AI use") if field(fields, "AI use") else "",
             ]))]
    lines += block("Statement", "Statement")
    lines += block("What counts as a solution", "What counts as a solution")
    lines += block("Motivation and known results", "Motivation")
    lines += ["", "Is the statement clear, relevant, significant and feasible? Discuss it here; curators decide on the "
                  "GitHub issue. When it is accepted, moderators rename this topic to `QT-n: <title>` so the discussion "
                  "stays with the problem."]
    post(problems_channel(), topic, "\n".join(lines))

    channel_id = os.environ.get("ZULIP_PROBLEMS_CHANNEL_ID", "").strip()
    site = os.environ.get("ZULIP_SITE", "").rstrip("/")
    where = (link(f"#{problems_channel()} > {topic}",
                  f"{site}/#narrow/channel/{channel_id}-{zulip_hash(problems_channel())}/topic/{zulip_hash(topic)}")
             if channel_id else f"`#{problems_channel()} > {topic}` on {site}")
    comment_on_issue(issue, f"Discussion topic opened in Zulip: {where}.")
    print(f"Posted to #{problems_channel()} > {topic}")
    return 0


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "push":
        return run_push()
    if mode == "bootstrap":
        return run_push(bootstrap=True)
    if mode == "proposal":
        return run_proposal()
    sys.exit("usage: registry_to_zulip.py push | proposal | bootstrap")


if __name__ == "__main__":
    sys.exit(main())
