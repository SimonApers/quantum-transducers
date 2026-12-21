#!/usr/bin/env python3
"""Open a Zulip #papers topic for an "Add a paper" issue, then reply on the issue.

Run by .github/workflows/paper-to-zulip.yml. Uses only the Python standard library.

Environment:
  ZULIP_SITE, ZULIP_CHANNEL        e.g. https://qutra.zulipchat.com and papers
  ZULIP_CHANNEL_ID                 optional; lets the issue reply link straight to the topic
  ZULIP_BOT_EMAIL, ZULIP_BOT_API_KEY
  GITHUB_TOKEN, GITHUB_REPOSITORY  provided by GitHub Actions
  GITHUB_EVENT_PATH                provided by GitHub Actions for the "issues" event
  ISSUE_NUMBER                     set for a manual run (workflow_dispatch)
  DRY_RUN=1                        print the message instead of posting anything
"""
from __future__ import annotations

import base64
import json
import os
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

TOPIC_MAX = 60          # Zulip's topic length limit
MAX_AUTHORS_SHOWN = 6
USER_AGENT = "qtrans-paper-bot (https://github.com/SimonApers/quantum-transducers)"

ARXIV_NEW = r"\d{4}\.\d{4,5}"
ARXIV_OLD = r"[a-z][a-z.\-]*/\d{7}"
ARXIV_ID = re.compile(rf"(?:arxiv\.org/(?:abs|pdf)/|arxiv:\s*|\b)({ARXIV_NEW}|{ARXIV_OLD})(?:v\d+)?", re.IGNORECASE)
DOI = re.compile(r"\b(10\.\d{4,9}/[^\s\"<>]+)", re.IGNORECASE)


# --------------------------------------------------------------------------- HTTP

def http(url: str, data: dict | None = None, headers: dict | None = None, json_body: dict | None = None,
         method: str | None = None) -> bytes:
    req_headers = {"User-Agent": USER_AGENT, **(headers or {})}
    body = None
    if json_body is not None:
        body = json.dumps(json_body).encode()
        req_headers["Content-Type"] = "application/json"
    elif data is not None:
        body = urllib.parse.urlencode(data).encode()
        req_headers["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(url, data=body, headers=req_headers, method=method)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()


# --------------------------------------------------------------------------- the issue

def load_issue() -> dict:
    number = os.environ.get("ISSUE_NUMBER", "").strip()
    if number:
        repo = os.environ["GITHUB_REPOSITORY"]
        raw = http(f"https://api.github.com/repos/{repo}/issues/{int(number)}", headers=github_headers())
        return json.loads(raw)
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as fh:
        return json.load(fh)["issue"]


def parse_form(body: str) -> dict[str, str]:
    """Split an issue-form body ("### Label" followed by the answer) into {label: answer}."""
    fields: dict[str, str] = {}
    label = None
    lines: list[str] = []
    for line in (body or "").splitlines():
        if line.startswith("### "):
            if label is not None:
                fields[label] = "\n".join(lines).strip()
            label, lines = line[4:].strip(), []
        elif label is not None:
            lines.append(line)
    if label is not None:
        fields[label] = "\n".join(lines).strip()
    return {k: ("" if v == "_No response_" else v) for k, v in fields.items()}


def field(fields: dict[str, str], *names: str) -> str:
    for name in names:
        for label, value in fields.items():
            if label.lower().startswith(name.lower()):
                return value
    return ""


# --------------------------------------------------------------------------- metadata

def find_identifier(text: str) -> tuple[str, str] | None:
    m = ARXIV_ID.search(text or "")
    if m:
        return "arxiv", m.group(1)
    m = DOI.search(text or "")
    if m:
        return "doi", m.group(1).rstrip(".,;)")
    return None


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def fetch_arxiv(arxiv_id: str) -> dict | None:
    url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode({"id_list": arxiv_id})
    root = ET.fromstring(http(url))
    ns = {"a": "http://www.w3.org/2005/Atom"}
    entry = root.find("a:entry", ns)
    if entry is None or "api/errors" in (entry.findtext("a:id", "", ns) or ""):
        return None
    title = clean(entry.findtext("a:title", "", ns))
    if not title or title.lower() == "error":
        return None
    names = [clean(a.findtext("a:name", "", ns)) for a in entry.findall("a:author", ns)]
    return {
        "title": title,
        "authors": names,
        "surnames": [n.split()[-1] if n else "" for n in names],
        "year": (entry.findtext("a:published", "", ns) or "")[:4],
        "abstract": clean(entry.findtext("a:summary", "", ns)),
        "url": f"https://arxiv.org/abs/{arxiv_id}",
    }


def fetch_crossref(doi: str) -> dict | None:
    raw = http("https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="/"))
    msg = json.loads(raw)["message"]
    authors = msg.get("author", [])
    parts = (msg.get("issued", {}).get("date-parts") or [[None]])[0]
    abstract = re.sub(r"<[^>]+>", " ", msg.get("abstract", "") or "")
    return {
        "title": clean((msg.get("title") or [""])[0]),
        "authors": [clean(f"{a.get('given', '')} {a.get('family', '')}") for a in authors],
        "surnames": [a.get("family", "") for a in authors],
        "year": str(parts[0] or ""),
        "abstract": clean(abstract),
        "url": f"https://doi.org/{doi}",
    }


TRANSLIT = str.maketrans({"ø": "o", "Ø": "O", "æ": "ae", "Æ": "Ae", "œ": "oe", "Œ": "Oe", "ß": "ss",
                          "ł": "l", "Ł": "L", "đ": "d", "Đ": "D", "þ": "th", "Þ": "Th", "ı": "i"})


def ascii_letters(name: str) -> str:
    plain = unicodedata.normalize("NFKD", name.translate(TRANSLIT)).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z]", "", plain)


def make_key(surnames: list[str], year: str) -> str:
    """BJY24 style: initials of the surnames (first three letters for a single author) + two-digit year."""
    names = [ascii_letters(s) for s in surnames if ascii_letters(s)]
    yy = year[-2:] if year else ""
    if not names:
        return "Anon" + yy
    if len(names) == 1:
        return names[0][:3].capitalize() + yy
    if len(names) <= 5:
        return "".join(n[0].upper() for n in names) + yy
    return "".join(n[0].upper() for n in names[:3]) + "+" + yy


# --------------------------------------------------------------------------- formatting

INLINE_MATH = re.compile(r"\$\$(.+?)\$\$|(?<![\\$])\$(?=\S)([^$\n]+?)(?<=\S)\$(?!\$)")


def to_zulip_math(text: str) -> str:
    """GitHub writes inline math as $x$, Zulip as $$x$$. Existing $$...$$ is left as it is,
    and so is anything inside `code spans` or fenced code blocks."""
    out, in_fence = [], False
    for line in (text or "").split("\n"):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            out.append(line)
            continue
        if in_fence:
            out.append(line)
            continue
        parts = re.split(r"(`+[^`]*`+)", line)          # odd indices are code spans
        for i in range(0, len(parts), 2):
            parts[i] = INLINE_MATH.sub(lambda m: f"$${m.group(1) if m.group(1) is not None else m.group(2)}$$", parts[i])
        out.append("".join(parts))
    return "\n".join(out)


def author_list(authors: list[str]) -> str:
    if len(authors) > MAX_AUTHORS_SHOWN:
        return ", ".join(authors[:MAX_AUTHORS_SHOWN]) + " et al."
    return ", ".join(authors)


def short_authors(surnames: list[str]) -> str:
    """Low / Gao and Ji / Belovs et al."""
    names = [s for s in surnames if s]
    if not names:
        return ""
    if len(names) == 1:
        return names[0]
    if len(names) == 2:
        return f"{names[0]} and {names[1]}"
    return f"{names[0]} et al."


def canonical_title(meta: dict) -> str | None:
    """The issue-title convention: [Paper] Title (Author)."""
    if not meta.get("title"):
        return None
    who = short_authors(meta.get("surnames") or [])
    return f"[Paper] {meta['title']}" + (f" ({who})" if who else "")


def make_topic(kind: str, ident: str, key: str, meta: dict | None = None) -> str:
    """Topic name "[KEY] Authors: Title", cut to Zulip's length limit.

    Falls back to "arXiv:<id> KEY" (or "KEY doi:<doi>") when the paper's metadata could not be fetched.
    The same paper always gives the same topic, so a repeat submission lands in the existing topic.
    """
    meta = meta or {}
    if meta.get("title"):
        who = short_authors(meta.get("surnames") or [])
        topic = f"[{key}] {who + ': ' if who else ''}{meta['title']}"
    else:
        topic = f"arXiv:{ident} {key}" if kind == "arxiv" else f"{key} doi:{ident}"
    return topic if len(topic) <= TOPIC_MAX else topic[: TOPIC_MAX - 1].rstrip() + "…"


def zulip_hash(text: str) -> str:
    """Encode a channel or topic name the way Zulip URLs do (%XX becomes .XX)."""
    return urllib.parse.quote(text, safe="").replace(".", "%2E").replace("%", ".")


def build_message(meta: dict, kind: str, ident: str, key: str, fields: dict, issue: dict) -> str:
    summary = to_zulip_math(field(fields, "In one sentence"))
    why = to_zulip_math(field(fields, "Relevance to QTrans", "Why it matters"))
    problems = field(fields, "Related problems")
    questions = to_zulip_math(field(fields, "Questions for discussion"))
    title = to_zulip_math(meta.get("title") or "(title not found)")
    authors = author_list(meta.get("authors") or [])
    ident_line = f"arXiv:{ident}" if kind == "arxiv" else f"[doi:{ident}]({meta.get('url', 'https://doi.org/' + ident)})"
    who = issue.get("user", {}).get("login", "someone")

    out = [
        f"**[{key}] {authors + ': ' if authors else ''}{title}**",
        f"{ident_line} · bib key: {key} · proposed by {who} in [GitHub issue #{issue['number']}]({issue['html_url']})",
        "",
        f"**In one sentence:** {summary or '_to be written_'}",
        "",
        f"**Relevance to QTrans:** {why or '_to be discussed_'}" + (f" · problems: {problems}" if problems else ""),
        "",
        "**Questions for discussion**",
        questions or "_none yet_",
    ]
    if meta.get("abstract"):
        out += ["", "```spoiler Abstract", to_zulip_math(meta["abstract"]), "```"]
    out += [
        "",
        "To fill in together here: main results (with theorem numbers), open questions stated in the paper, "
        "candidate new problems.",
        "React with :check: if you have read it, :book: if you are reading it.",
    ]
    return "\n".join(out)


# --------------------------------------------------------------------------- already known?

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIB_PATH = os.environ.get("BIB_PATH", os.path.join(REPO_ROOT, "literature", "references.bib"))
BIB_ENTRY = re.compile(r"@\w+\s*\{\s*([^,\s]+)\s*,(.*?)(?=\n\s*@|\Z)", re.DOTALL)


def same_id(a: str, b: str) -> bool:
    return re.sub(r"v\d+$", "", a.strip().lower()) == re.sub(r"v\d+$", "", b.strip().lower())


def find_in_bib(kind: str, ident: str) -> str | None:
    """The key of the references.bib entry for this paper, if there is one."""
    try:
        text = open(BIB_PATH, encoding="utf-8").read()
    except OSError:
        return None
    for key, body in BIB_ENTRY.findall(text):
        if kind == "arxiv":
            hits = re.findall(r"eprint\s*=\s*[{\"]\s*(?:arxiv:)?([^}\"\s]+)", body, re.I)
            hits += re.findall(r"arxiv\.org/(?:abs|pdf)/([^}\"\s,]+)", body, re.I)
        else:
            hits = re.findall(r"doi\s*=\s*[{\"]\s*([^}\"\s]+)", body, re.I)
            hits += re.findall(r"doi\.org/([^}\"\s,]+)", body, re.I)
        if any(same_id(h, ident) for h in hits):
            return key
    return None


def find_earlier_issue(issue: dict, kind: str, ident: str) -> dict | None:
    """The oldest other "Add a paper" issue about the same paper, open or closed."""
    if os.environ.get("DRY_RUN") and not os.environ.get("TEST_ISSUES"):
        return None
    repo = os.environ["GITHUB_REPOSITORY"]
    matches = []
    for page in range(1, 11):
        batch = json.loads(http(f"https://api.github.com/repos/{repo}/issues?state=all&per_page=100&page={page}",
                                headers=github_headers()))
        for other in batch:
            if "pull_request" in other or other["number"] == issue["number"]:
                continue
            labels = {lab.get("name") for lab in other.get("labels", [])}
            if not (other.get("title", "").lower().startswith("[paper]") or "literature" in labels):
                continue
            found = find_identifier(field(parse_form(other.get("body") or ""), "arXiv ID or DOI") or other.get("title", ""))
            if found and found[0] == kind and same_id(found[1], ident):
                matches.append(other)
        if len(batch) < 100:
            break
    return min(matches, key=lambda o: o["number"]) if matches else None


def topic_of(earlier: dict) -> str | None:
    """The Zulip topic named in the bot's reply on an earlier issue."""
    repo = os.environ["GITHUB_REPOSITORY"]
    comments = json.loads(http(f"https://api.github.com/repos/{repo}/issues/{earlier['number']}/comments?per_page=100",
                               headers=github_headers()))
    for c in comments:
        text = c.get("body") or ""
        if "Discussion topic opened in Zulip" in text:
            m = re.search(r"\[#[^\]>]+? > (.+?)\]\(", text) or re.search(r"`#[^`>]+? > ([^`]+)`", text)
            if m:
                return m.group(1)
    return None


def close_as_duplicate(issue: dict) -> None:
    if os.environ.get("DRY_RUN"):
        print("\n--- issue closed as duplicate ---")
        return
    repo = os.environ["GITHUB_REPOSITORY"]
    try:
        http(f"https://api.github.com/repos/{repo}/issues/{issue['number']}/labels", headers=github_headers(),
             json_body={"labels": ["duplicate"]})
        http(f"https://api.github.com/repos/{repo}/issues/{issue['number']}", headers=github_headers(),
             json_body={"state": "closed", "state_reason": "not_planned"}, method="PATCH")
    except urllib.error.HTTPError as exc:
        print(f"warning: could not label or close the issue ({exc.code})", file=sys.stderr)


def duplicate_note(fields: dict, issue: dict, earlier: dict) -> str:
    who = issue.get("user", {}).get("login", "someone")
    out = [f"**Proposed again** by {who} in [GitHub issue #{issue['number']}]({issue['html_url']}) "
           f"(first proposed in [#{earlier['number']}]({earlier['html_url']}))."]
    summary = to_zulip_math(field(fields, "In one sentence"))
    why = to_zulip_math(field(fields, "Relevance to QTrans", "Why it matters"))
    questions = to_zulip_math(field(fields, "Questions for discussion"))
    if summary:
        out += ["", f"**In one sentence:** {summary}"]
    if why:
        out += ["", f"**Relevance to QTrans:** {why}"]
    if questions:
        out += ["", "**Questions for discussion**", questions]
    return "\n".join(out)


# --------------------------------------------------------------------------- posting

def github_headers() -> dict:
    return {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json"}


def comment_on_issue(issue: dict, text: str) -> None:
    if os.environ.get("DRY_RUN"):
        print("\n--- issue comment ---\n" + text)
        return
    repo = os.environ["GITHUB_REPOSITORY"]
    http(f"https://api.github.com/repos/{repo}/issues/{issue['number']}/comments",
         headers=github_headers(), json_body={"body": text})


def rename_issue(issue: dict, title: str | None) -> None:
    if not title or title == issue.get("title"):
        return
    if os.environ.get("DRY_RUN"):
        print(f"\n--- issue title ---\n{issue.get('title')!r} -> {title!r}")
        return
    repo = os.environ["GITHUB_REPOSITORY"]
    try:
        http(f"https://api.github.com/repos/{repo}/issues/{issue['number']}", headers=github_headers(),
             json_body={"title": title}, method="PATCH")
    except urllib.error.HTTPError as exc:  # a wrong title is cosmetic: keep going
        print(f"warning: could not rename the issue ({exc.code})", file=sys.stderr)


def post_to_zulip(topic: str, content: str) -> int | None:
    site = os.environ["ZULIP_SITE"].rstrip("/")
    channel = os.environ.get("ZULIP_CHANNEL", "papers")
    if os.environ.get("DRY_RUN"):
        print(f"--- Zulip #{channel} > {topic} ---\n{content}")
        return None
    email, key = os.environ.get("ZULIP_BOT_EMAIL", ""), os.environ.get("ZULIP_BOT_API_KEY", "")
    if not email or not key:
        sys.exit("ZULIP_BOT_EMAIL or ZULIP_BOT_API_KEY is not set: add them under Settings > Secrets and variables > Actions.")
    auth = base64.b64encode(f"{email}:{key}".encode()).decode()
    try:
        raw = http(f"{site}/api/v1/messages", headers={"Authorization": f"Basic {auth}"},
                   data={"type": "stream", "to": channel, "topic": topic, "content": content})
    except urllib.error.HTTPError as exc:
        sys.exit(f"Zulip refused the message ({exc.code}): {exc.read().decode(errors='replace')}")
    reply = json.loads(raw)
    if reply.get("result") != "success":
        sys.exit(f"Zulip refused the message: {reply}")
    return reply.get("id")


def topic_link(topic: str) -> str | None:
    site = os.environ["ZULIP_SITE"].rstrip("/")
    channel = os.environ.get("ZULIP_CHANNEL", "papers")
    channel_id = os.environ.get("ZULIP_CHANNEL_ID", "").strip()
    if not channel_id:
        return None
    return f"{site}/#narrow/channel/{channel_id}-{zulip_hash(channel)}/topic/{zulip_hash(topic)}"


def main() -> int:
    issue = load_issue()
    fields = parse_form(issue.get("body") or "")
    found = find_identifier(field(fields, "arXiv ID or DOI") or issue.get("title", ""))
    if not found:
        comment_on_issue(issue, "I couldn't find an arXiv ID or a DOI in this issue, so no Zulip topic was opened. "
                                "Edit the issue to add one, then ask a maintainer to re-run the paper-to-zulip workflow.")
        print("No arXiv ID or DOI found.", file=sys.stderr)
        return 1
    kind, ident = found
    channel = os.environ.get("ZULIP_CHANNEL", "papers")
    meta = None
    try:
        meta = fetch_arxiv(ident) if kind == "arxiv" else fetch_crossref(ident)
    except Exception as exc:  # metadata is helpful, not essential: post anyway
        print(f"warning: could not fetch metadata for {ident}: {exc}", file=sys.stderr)
    meta = meta or {"title": "", "authors": [], "surnames": [], "year": "", "abstract": ""}
    bib_key = find_in_bib(kind, ident)
    key = bib_key or make_key(meta["surnames"], meta["year"] or ("20" + ident[:2] if kind == "arxiv" and ident[:2].isdigit() else ""))
    topic = make_topic(kind, ident, key, meta)

    def where(t: str) -> str:
        url = topic_link(t)
        return f"[#{channel} > {t}]({url})" if url else f"`#{channel} > {t}` on {os.environ['ZULIP_SITE']}"

    earlier = find_earlier_issue(issue, kind, ident)
    if earlier:                                   # already proposed: add to the existing topic instead
        topic = topic_of(earlier) or topic
        post_to_zulip(topic, duplicate_note(fields, issue, earlier))
        rename_issue(issue, canonical_title(meta))
        comment_on_issue(issue, f"This paper was already proposed in #{earlier['number']}, so no new topic was opened. "
                                f"Your summary and questions were added to the existing discussion: {where(topic)}.\n\n"
                                "Closing as a duplicate; reopen it if you meant a different paper.")
        close_as_duplicate(issue)
        print(f"Duplicate of #{earlier['number']}: added to #{channel} > {topic}")
        return 0

    post_to_zulip(topic, build_message(meta, kind, ident, key, fields, issue))
    rename_issue(issue, canonical_title(meta))
    bib_line = (f"Already in `literature/references.bib` as `{bib_key}`: no bibliography change needed."
                if bib_key else f"Suggested bib key: `{key}`.")
    comment_on_issue(issue, f"Discussion topic opened in Zulip: {where(topic)}.\n\n{bib_line}")
    print(f"Posted to #{channel} > {topic}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
