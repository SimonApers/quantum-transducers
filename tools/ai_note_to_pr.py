#!/usr/bin/env python3
"""Turn an "Add an AI note" issue into a pull request that adds the note to ai/QT-n/.

Run by .github/workflows/ai-note-to-pr.yml. It writes ai/QT-n/<date>-<slug>.md from the form, saves the
transcript and the files dragged into the form in ai/QT-n/<date>-<slug>/, runs the validator, pushes a branch,
opens a pull request and replies on the issue.

Environment: GITHUB_TOKEN, GITHUB_REPOSITORY (from GitHub Actions); GITHUB_EVENT_PATH or ISSUE_NUMBER;
DRY_RUN=1 writes the files but does not push, open the pull request or comment.
Requires PyYAML (tools/requirements.txt). Shares helpers with tools/paper_to_zulip.py.
"""
from __future__ import annotations

import datetime
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paper_to_zulip import (  # noqa: E402  (shared helpers)
    USER_AGENT, comment_on_issue, field, github_headers, http, load_issue, parse_form,
)
from qtrans import AI_ATTACHMENT_EXT, AI_KINDS, ROOT, load_problems, slugify  # noqa: E402

MAX_MB = ((yaml.safe_load((ROOT / "registry.yml").read_text(encoding="utf-8")) or {}).get("ai") or {}).get(
    "max_attachment_mb", 10) if (ROOT / "registry.yml").exists() else 10
HUMAN_CHECK = {"not": "none", "skimmed": "skimmed", "partially": "partial", "fully": "full"}
ATTACHMENT_LINK = re.compile(
    r"!?\[([^\]]*)\]\((https://github\.com/(?:user-attachments/(?:files|assets)/[^)\s]+|[\w.-]+/[\w.-]+/(?:files|assets)/[^)\s]+))\)")
IMG_TAG = re.compile(r"<img\b[^>]*>", re.IGNORECASE)
BARE_ATTACHMENT = re.compile(r"(?<![(\[])(https://github\.com/user-attachments/(?:files|assets)/[^\s\"'<>)]+)")
CONTENT_TYPES = {"image/png": ".png", "image/jpeg": ".jpg", "image/svg+xml": ".svg", "application/pdf": ".pdf",
                 "text/plain": ".txt", "text/markdown": ".md", "application/zip": ".zip"}


def strip_fence(text: str) -> str:
    """A textarea with `render: text` arrives wrapped in a code fence."""
    m = re.match(r"^```[\w-]*\n(.*?)\n?```\s*$", text.strip(), re.DOTALL)
    return m.group(1) if m else text.strip()


def safe_name(name: str) -> str:
    name = os.path.basename(urllib.parse.unquote(name)).strip()
    stem, ext = os.path.splitext(name)
    stem = re.sub(r"[^A-Za-z0-9._-]+", "-", stem).strip("-.") or "file"
    return stem[:80] + ext.lower()


def download(url: str) -> tuple[bytes, str]:
    """Fetch an attachment; returns (content, content type). Tries without, then with, the token."""
    for headers in ({"User-Agent": USER_AGENT}, {"User-Agent": USER_AGENT, **github_headers()}):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as resp:
                limit = MAX_MB * 1024 * 1024
                data = resp.read(limit + 1)
                if len(data) > limit:
                    raise ValueError(f"larger than {MAX_MB} MB")
                return data, resp.headers.get("Content-Type", "").split(";")[0]
        except urllib.error.HTTPError as exc:
            if exc.code not in (401, 403, 404):
                raise
    raise ValueError("could not be downloaded")


def save_attachments(text: str, folder: Path) -> tuple[list[str], list[str]]:
    saved, skipped = [], []
    text = text or ""
    links = [(label, url) for label, url in ATTACHMENT_LINK.findall(text)]
    for tag in IMG_TAG.findall(text):                     # pasted images: <img alt="name" src="url">
        src = re.search(r'src="([^"]+)"', tag)
        alt = re.search(r'alt="([^"]*)"', tag)
        if src and src.group(1) not in {u for _, u in links}:
            links.append(((alt.group(1) if alt else ""), src.group(1)))
    links += [("", url) for url in BARE_ATTACHMENT.findall(text) if url not in {u for _, u in links}]
    for label, url in links:
        name = safe_name(label or url.rsplit("/", 1)[-1])
        try:
            data, ctype = download(url)
        except Exception as exc:
            skipped.append(f"{label or url}: {exc}")
            continue
        if not os.path.splitext(name)[1] and ctype in CONTENT_TYPES:
            name += CONTENT_TYPES[ctype]
        if os.path.splitext(name)[1].lower() not in AI_ATTACHMENT_EXT:
            skipped.append(f"{name}: file type not accepted")
            continue
        base, ext = os.path.splitext(name)
        k = 2
        while name in saved:
            name = f"{base}-{k}{ext}"
            k += 1
        folder.mkdir(parents=True, exist_ok=True)
        (folder / name).write_bytes(data)
        saved.append(name)
    return saved, skipped


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def reject(issue: dict, problems: list[str]) -> int:
    comment_on_issue(issue, "I couldn't file this AI note:\n\n" + "\n".join(f"- {p}" for p in problems) +
                     "\n\nEdit the issue to fix it, then ask a maintainer to re-run the `ai-note-to-pr` workflow "
                     "with this issue's number.")
    print("Rejected: " + "; ".join(problems), file=sys.stderr)
    return 1


def main() -> int:
    issue = load_issue()
    fields = parse_form(issue.get("body") or "")
    problems = load_problems()
    errors = []

    pid = (re.search(r"QT-\d+", field(fields, "Problem") or issue.get("title", "")) or [None])[0]
    if not pid or pid not in problems:
        errors.append(f"the problem `{field(fields, 'Problem') or '?'}` is not in the registry (expected e.g. QT-1)")
    title = field(fields, "One-line title").replace("\n", " ").strip()
    if not title:
        errors.append("the one-line title is empty")
    kind = field(fields, "Kind")
    if kind not in AI_KINDS:
        errors.append(f"unknown kind `{kind}`")
    check_word = (field(fields, "How much has a human checked") or "").split(" ")[0].lower()
    human_check = HUMAN_CHECK.get(check_word)
    if not human_check:
        errors.append("the human-check level is missing")
    tools = [t.strip() for t in re.split(r"[,\n]", field(fields, "Tools used")) if t.strip()]
    if not tools:
        errors.append("no tools are listed")
    submitted_by = field(fields, "Submitted by") or issue.get("user", {}).get("login", "")
    sv_text = field(fields, "Statement version")
    sv = int(sv_text) if sv_text.strip().isdigit() else None
    if pid in problems:
        current = problems[pid].meta.get("statement_version", 1)
        if sv is None:
            sv = current
        elif sv > current:
            errors.append(f"statement version {sv} does not exist; {pid} is at v{current}")
    if errors:
        return reject(issue, errors)

    date = (issue.get("created_at") or "")[:10] or datetime.date.today().isoformat()
    slug = slugify(title)
    if len(slug) > 40:                                    # keep paths short: cut at a word boundary
        slug = slug[:41].rsplit("-", 1)[0]
    stem, k = f"{date}-{slug}", 2
    while (ROOT / "ai" / pid / f"{stem}.md").exists():
        stem, k = f"{date}-{slug}-{k}", k + 1
    note_path = ROOT / "ai" / pid / f"{stem}.md"
    folder = note_path.with_suffix("")

    attachments, skipped = save_attachments(field(fields, "Attachments"), folder)
    transcript = strip_fence(field(fields, "Transcript"))
    if transcript:
        folder.mkdir(parents=True, exist_ok=True)
        name = "transcript.md" if "transcript.md" not in attachments else "transcript-form.md"
        (folder / name).write_text(f"# Transcript\n\n```text\n{transcript}\n```\n", encoding="utf-8")
        attachments.insert(0, name)

    meta = {
        "problem": pid, "title": title, "date": date, "kind": kind, "submitted_by": submitted_by,
        "tools": tools, "statement_version": sv, "human_check": human_check, "attachments": attachments,
        "promoted_to": None, "source_issue": issue["number"],
    }
    sections = [
        ("Summary", field(fields, "Summary")),
        ("What the AI was asked", field(fields, "What the AI was asked")),
        ("What the AI produced", field(fields, "What the AI produced")),
        ("What was checked, and how", field(fields, "What was checked")),
        ("Known problems", field(fields, "Known problems")),
    ]
    body = "\n\n".join(f"## {h}\n\n{t.strip() or '_Not provided._'}" for h, t in sections)
    if attachments:
        body += "\n\n## Attachments\n\n" + "\n".join(f"- [{a}]({stem}/{urllib.parse.quote(a)})" for a in attachments)
    note_path.parent.mkdir(parents=True, exist_ok=True)
    note_path.write_text("---\n" + yaml.safe_dump(meta, sort_keys=False, allow_unicode=True) + "---\n\n" + body + "\n",
                         encoding="utf-8")

    check = subprocess.run([sys.executable, str(ROOT / "tools" / "qtrans.py"), "check"], cwd=ROOT,
                           capture_output=True, text=True)
    rel = note_path.relative_to(ROOT).as_posix()
    own = [line for line in check.stdout.splitlines() if line.startswith("ERROR") and f"ai/{pid}/{stem}" in line]
    if own:
        return reject(issue, [line.split(":", 1)[1].strip() for line in own])

    skipped_text = ("\n\nNot included: " + "; ".join(skipped) + ". Link to these files instead.") if skipped else ""
    if os.environ.get("DRY_RUN"):
        print(f"--- would open a pull request adding {rel}" + (f" and {len(attachments)} attachment(s)" if attachments else ""))
        print(note_path.read_text(encoding="utf-8"))
        if skipped:
            print("skipped:", skipped)
        return 0

    repo = os.environ["GITHUB_REPOSITORY"]
    branch = f"ai-note/issue-{issue['number']}"
    git("config", "user.name", "github-actions[bot]")
    git("config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com")
    git("checkout", "-B", branch)
    git("add", f"ai/{pid}")
    git("commit", "-m", f"AI note for {pid}: {title} (closes #{issue['number']})")
    git("push", "--force", "origin", branch)

    pr_body = (f"Adds the AI note from #{issue['number']} to `ai/{pid}/`.\n\n"
               f"- Note: `{rel}`\n- Attachments: {', '.join(attachments) or 'none'}\n"
               f"- Tools: {', '.join(tools)} · human check: {human_check} · submitted by {submitted_by}\n\n"
               "**Maintainer check (format, scope, disclosure; not correctness):**\n"
               "- [ ] It is about the problem, and the statement version is right\n"
               "- [ ] Tools and the level of human checking are stated honestly\n"
               "- [ ] Nothing confidential and no one else's unpublished work\n"
               "- [ ] Attachments are what they claim to be\n\n"
               f"Closes #{issue['number']}.{skipped_text}")
    try:
        pr = json.loads(http(f"https://api.github.com/repos/{repo}/pulls", headers=github_headers(),
                             json_body={"title": f"AI note for {pid}: {title}", "head": branch, "base": "main",
                                        "body": pr_body}))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode(errors="replace")
        if exc.code == 422 and "already exists" in detail:      # re-run: the branch was updated, the PR stays
            owner = repo.split("/")[0]
            pr = json.loads(http(f"https://api.github.com/repos/{repo}/pulls?head={owner}:{branch}",
                                 headers=github_headers()))[0]
        else:
            sys.exit(f"Could not open the pull request ({exc.code}): {detail}\n"
                     "If it says GitHub Actions is not permitted to create pull requests, enable "
                     "Settings > Actions > General > 'Allow GitHub Actions to create and approve pull requests'.")
    try:
        http(f"https://api.github.com/repos/{repo}/issues/{pr['number']}/labels", headers=github_headers(),
             json_body={"labels": ["ai-note"]})
    except urllib.error.HTTPError:
        pass
    comment_on_issue(issue, f"Thanks! Pull request #{pr['number']} adds your note to `ai/{pid}/`. A maintainer will "
                            f"check its format and disclosure (not its correctness) and merge it; this issue then "
                            f"closes by itself.{skipped_text}")
    print(f"Opened pull request #{pr['number']} for {rel}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
