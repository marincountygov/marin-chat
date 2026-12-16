#!/usr/bin/env python3
"""Copy the approved guides from marin-skills and build the app's pages from them.

    python3 scripts/sync-guides.py --write [--from ../marin-skills]   copy, then build
    python3 scripts/sync-guides.py --build                            build from content/ only
    python3 scripts/sync-guides.py --check                            fail when the pages do not match content/

marin-skills owns the words: <skill>/guides/<id>/guide.json with its steps and prompts. Only a guide whose status
is "approved" is copied. content/<id>/ holds the copies, marin-skills.lock the commit they came from, and
home.json, the home cards and guides/<id>/index.html are built from content/. Never edit any of those by hand.

Nothing from marin-skills is run. Its files are read as text, and every word is escaped on the page.
Uses only the Python standard library.
"""
from __future__ import annotations

import argparse
import datetime
import html
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# The MarinOS sites and their addresses: the catalog copy the shell ships.
SITES = json.loads((ROOT / "vendor/marinos/sites.json").read_text(encoding="utf-8"))
APP_NAME = "Marin Chat"
APP_ID = "marin-chat"  # the repository's name
# The app description is written once, in marin.yml (read by the shell's audit-descriptions.py).
_spec = importlib.util.spec_from_file_location("audit_descriptions", ROOT / "vendor/marinos/audit-descriptions.py")
_audit = importlib.util.module_from_spec(_spec)
sys.dont_write_bytecode = True
_spec.loader.exec_module(_audit)
APP_DESCRIPTION = html.escape(_audit.app_description(ROOT) or "")
LOCK = "marin-skills.lock"

NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
BODY = re.compile(r"steps/[a-z0-9-]+\.md")
PROMPT = re.compile(r"prompts/[a-z0-9-]+\.md")
INCLUDED = re.compile(r"[A-Za-z0-9_-]+(/[A-Za-z0-9_-]+)*\.md")
INCLUDE = re.compile(r"<!-- include: (\S+) -->")
# Plain Lucide shapes only: drawing attributes, never an event handler, a style or an address.
ICON = re.compile(r'(<(path|circle|rect|line|polyline|polygon|ellipse)'
                  r'( (d|cx|cy|r|rx|ry|x|y|x1|y1|x2|y2|width|height|points)="[-A-Za-z0-9 .,]*")*\s*/>)+')
LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
# Ids the shell or the page already uses, so a step may not take them.
RESERVED = {"about", "security", "accessibility", "tech", "updates", "start", "main", "app-nav", "menu-toggle",
            "app-status-message", "steps-panel", "steps-title", "steps-position"}


def require(condition: object, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _module(name: str, path: Path):
    sys.dont_write_bytecode = True  # no __pycache__ in vendor/marinos/: the install check lists every file there
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


SECURITY_META = _module("sync_security_meta", Path(__file__).with_name("sync-security-meta.py"))
BUILD_HOME = _module("build_home", ROOT / "vendor/marinos/build-home.py")


# Reading a guide ------------------------------------------------------------------------------------------------

def read_inside(base: Path, name: str) -> str:
    """The text of base/name, refusing a link or a path that leaves base."""
    path = base / name
    require(path.is_file() and path.resolve() == base.resolve() / name, f"{path}: missing, or not a plain file")
    return path.read_text(encoding="utf-8")


def guide_files(guide: dict, folder: Path, include_base: Path) -> dict[str, str]:
    """Every file the pages need, keyed by its place in content/<id>/."""
    gid = folder.name
    require(guide.get("id") == gid and NAME.fullmatch(gid), f"{gid}: the id must match the folder")
    for key in ("title", "description", "dataWarning", "reviewBy"):
        require(isinstance(guide.get(key), str) and guide[key].strip(), f"{gid}: {key} is missing")
    require(guide.get("approvedBy") and guide.get("approvedOn"), f"{gid}: approved without approvedBy and approvedOn")
    require(ICON.fullmatch(guide["icon"]["markup"]), f"{gid}: the icon holds something other than plain shapes")
    require(guide.get("steps"), f"{gid}: has no steps")
    files = {}
    step_ids: set[str] = set()
    for step in guide["steps"]:
        sid = step["id"]
        require(NAME.fullmatch(sid) and sid not in RESERVED | step_ids, f"{gid}: step id {sid!r} cannot be used")
        step_ids.add(sid)
        require(BODY.fullmatch(step["body"]), f"{gid}: {step['body']!r} is not a step file")
        files[step["body"]] = read_inside(folder, step["body"])
        for name in INCLUDE.findall(files[step["body"]]):
            require(INCLUDED.fullmatch(name), f"{gid}: cannot include {name!r}")
            files[f"include/{name}"] = read_inside(include_base, name)
        for prompt in step.get("prompts", []):
            require(PROMPT.fullmatch(prompt["file"]), f"{gid}: {prompt['file']!r} is not a prompt file")
            files[prompt["file"]] = read_inside(folder, prompt["file"])
    return files


def approved_from(skills: Path) -> dict[str, str]:
    """content/ as it should be: path below content/ -> text."""
    folders = sorted(skills.glob("*/guides/*/guide.json"))
    require(folders, f"{skills}: no guides found; is this marin-skills?")
    content: dict[str, str] = {}
    seen: set[str] = set()
    for path in folders:
        folder = path.parent
        text = read_inside(folder, "guide.json")
        guide = json.loads(text)
        if guide.get("status") != "approved":
            continue
        require(folder.name not in seen, f"{folder.name}: two approved guides use this id")
        seen.add(folder.name)
        files = {"guide.json": text, **guide_files(guide, folder, folder.parents[1])}
        content.update({f"{folder.name}/{name}": body for name, body in files.items()})
    require(content, "No guide is approved, so there is nothing to show. Nothing was changed.")
    return content


def load_content(root: Path) -> list[dict]:
    """The copied guides, A to Z by title."""
    guides = []
    for path in sorted((root / "content").glob("*/guide.json")):
        folder = path.parent
        guide = json.loads(path.read_text(encoding="utf-8"))
        require(guide.get("status") == "approved", f"content/{folder.name}: only approved guides belong here")
        guide["files"] = guide_files(guide, folder, folder / "include")
        wanted = {"guide.json", *guide["files"]}
        extra = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()} - wanted
        require(not extra, f"content/{folder.name}: files no step uses: {sorted(extra)}")
        guides.append(guide)
    require(guides, "content/ holds no guides")
    return sorted(guides, key=lambda g: g["title"].casefold())


# Markdown -------------------------------------------------------------------------------------------------------
# The small part of Markdown the guides use. Anything else stops the build rather than showing up as stray marks.

def inline(text: str, guides: dict[str, str]) -> str:
    links: list[str] = []

    def keep(match: re.Match[str]) -> str:
        label, href = match.groups()
        require(href.startswith("https://"), f"Only https links are allowed: {href}")
        site = next((s for s in SITES if href.startswith(s["url"])), None)
        if site:
            # A MarinOS site: the shell points the link at its catalog address (App Shell 3.15.0). Guide pages are
            # guides/<id>/index.html, so the relative fallback climbs out of this app's folder.
            rest = href[len(site["url"]):]
            links.append(f'<a href="../../../{site["id"]}/{html.escape(rest)}" data-marin-site="{site["id"]}">{inline(label, {})}</a>')
        else:
            links.append(f'<a href="{html.escape(href)}">{inline(label, {})}</a>')
        return f"\x00{len(links) - 1}\x00"

    text = html.escape(LINK.sub(keep, text), quote=False)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    # "the Describe an image guide" links to that guide, when it is one the app shows.
    for title, gid in guides.items():
        text = text.replace(f"the {html.escape(title, quote=False)} guide",
                            f'the <a href="../{gid}/">{html.escape(title, quote=False)} guide</a>')
    return re.sub(r"\x00(\d+)\x00", lambda m: links[int(m[1])], text)


def blocks(lines: list[str], guides: dict[str, str]) -> list[str]:
    """Paragraphs and flat lists."""
    out: list[str] = []
    kind, items = "", []

    def close() -> None:
        nonlocal kind, items
        if kind == "p":
            out.append(f"<p>{inline(' '.join(items), guides)}</p>")
        elif kind:
            out.append(f"<{kind}>")
            out.extend(f"<li>{inline(item, guides)}</li>" for item in items)
            out.append(f"</{kind}>")
        kind, items = "", []

    for line in lines:
        if not line.strip():
            close()
            continue
        require(not re.match(r"\s|#|>|\||```|<", line), f"Markdown the app cannot show: {line!r}")
        item = re.match(r"(-|\d+\.) +(.*)", line)
        wanted = ("ul" if item[1] == "-" else "ol") if item else "p"
        if wanted != kind:
            close()
            kind = wanted
        items.append(item[2] if item else line.strip())
    close()
    return out


def included(text: str, guides: dict[str, str]) -> list[str]:
    """An included file: its title and opening words are left out, and each ## heading becomes an h4."""
    out: list[str] = []
    pending: list[str] = []
    started = False
    for line in text.splitlines():
        if line.startswith("## "):
            out += blocks(pending, guides) if started else []
            out.append(f"<h4>{inline(line[3:], guides)}</h4>")
            started, pending = True, []
        elif not line.startswith("# "):
            pending.append(line)
    return out + blocks(pending, guides) if started else blocks(pending, guides)


def step_parts(body: str, files: dict[str, str], guides: dict[str, str]) -> tuple[list[str], list[tuple[str, list[str]]]]:
    """A step file as its opening words and its boxes (one for each ## heading)."""
    sections: list[tuple[str | None, list[str]]] = [(None, [])]
    for line in body.splitlines():
        if line.startswith("## "):
            sections.append((line[3:].strip(), []))
        else:
            sections[-1][1].append(line)

    def render(lines: list[str]) -> list[str]:
        out: list[str] = []
        pending: list[str] = []
        for line in lines:
            match = INCLUDE.fullmatch(line.strip())
            if match:
                out += blocks(pending, guides) + included(files[f"include/{match[1]}"], guides)
                pending = []
            else:
                pending.append(line)
        return out + blocks(pending, guides)

    return render(sections[0][1]), [(title, render(lines)) for title, lines in sections[1:]]


# Pages ----------------------------------------------------------------------------------------------------------

def prompt_box(step: dict, prompt: dict, files: dict[str, str]) -> list[str]:
    title = prompt["title"]
    pid = "prompt-" + Path(prompt["file"]).stem
    note = [f"<p>{html.escape(prompt['note'], quote=False)}</p>"] if prompt.get("note") else []
    # The prompt shows in full, with no scroll box inside the page (hard to use at 400% zoom and with a keyboard).
    text = html.escape(files[prompt["file"]].rstrip("\n"), quote=False)
    item = html.escape(f"the {title[0].lower()}{title[1:]}")
    return ['<div class="chat-prompt step-box">', f"<h3>{html.escape(title, quote=False)}</h3>", *note,
            f'<marin-actions context="section" actions="copy" copy="prompt" for="#{pid}" item="{item}"></marin-actions>',
            f'<pre class="chat-prompt__text" id="{pid}" role="region" aria-label="{html.escape(title)} text">\n{text}</pre>',
            "</div>"]


def step_section(guide: dict, step: dict, guides: dict[str, str], warn: bool) -> list[str]:
    sid, files = step["id"], guide["files"]
    intro, boxes = step_parts(files[step["body"]], files, guides)
    out = [f'<section id="{sid}" class="step" aria-labelledby="{sid}-heading">',
           f'<h2 id="{sid}-heading">{html.escape(step["title"], quote=False)}</h2>', *intro]
    if warn:
        out.append(f'<div class="app-alert app-alert--warning"><p>{html.escape(guide["dataWarning"], quote=False)}</p></div>')
    parts = [['<div class="step-box">', f"<h3>{inline(title, {})}</h3>", *body, "</div>"] for title, body in boxes]
    # The prompts follow the step's first box.
    parts[1:1] = [prompt_box(step, prompt, files) for prompt in step.get("prompts", [])]
    for part in parts:
        out += part
    return out + ["</section>"]


ABOUT = """\
<p>Marin Chat gives you steps and prompts for County work. You copy a prompt and paste it into your own AI tool.</p>
<h3>What Marin Chat does not do</h3>
<ul>
<li>It does not run an AI model or answer questions.</li>
<li>It does not upload or store your files or text.</li>
<li>It does not need an account or an API key.</li>
</ul>
<h3>Your files and AI tools</h3>
<p>What you paste or upload into an AI tool follows that tool's terms and the County's rules for using it. Marin Chat cannot see it, so it cannot remove personal information for you.</p>
<h3>Source</h3>
<p>The guides and prompts are written and approved in <a href="https://github.com/marincountygov/marin-skills">Marin Skills</a>.</p>"""

ACCESSIBILITY = """\
<p>Marin Chat aims to meet WCAG 2.2 AA. It uses the MarinOS shell and its shared components. It has not had an independent accessibility review.</p>
<p>What works today:</p>
<ul>
<li>Each guide's steps are a numbered list in a collapsible left column. Each step says in words whether it is completed, current, or up next.</li>
<li>Copy buttons report the result in a status message.</li>
<li>The full text of every prompt stays on the page, so you can select it by hand.</li>
<li>The guides can be read without JavaScript.</li>
</ul>
<p>If you find a barrier, tell us through Feedback in the footer.</p>"""


def guide_page(guide: dict, guides: dict[str, str], shell: dict[str, str]) -> str:
    title = html.escape(guide["title"], quote=False)
    steps = guide["steps"]
    # The data warning shows where the person first pastes or uploads material: the first step with a prompt.
    warned = next((s["id"] for s in steps if s.get("prompts")), steps[0]["id"])
    nav = [f'<li><a href="#{s["id"]}">{n}. {html.escape(s["title"], quote=False)}</a></li>' for n, s in enumerate(steps, 1)]
    sections: list[str] = []
    for step in steps:
        sections += step_section(guide, step, {t: i for t, i in guides.items() if i != guide["id"]}, step["id"] == warned)
    # The shell names each step after the title up to " | ": "Marin Chat: Decks: Run (step 2 of 3)".
    return "\n".join([
        "<!doctype html>",
        f"<!-- Built from content/{guide['id']}/ by scripts/sync-guides.py. Do not edit. -->",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        shell["meta"],
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{APP_NAME}: {title} | Marin County</title>",
        shell["favicon"],
        f'<meta name="description" content="{html.escape(guide["description"])}">',
        '<link rel="stylesheet" href="../../vendor/marinos/marinos.css">',
        '<link rel="stylesheet" href="../../assets/app.css">',
        '<script src="../../vendor/marinos/marinos.js" defer></script>',
        '<script src="../../assets/app.js" defer></script>',
        "</head>",
        '<body data-app-root="../../">',
        "<noscript>",
        '<div class="container app-alert app-alert--warning">',
        "JavaScript is off. Every step and prompt is on this page, but the Copy and Next buttons need JavaScript.",
        "</div>",
        "</noscript>",
        "<marin-os-banner></marin-os-banner>",
        f'<marin-app-header app-name="{APP_NAME}" app-description="{APP_DESCRIPTION}" title-heading="false">',
        shell["icon"],
        "</marin-app-header>",
        '<main id="main" class="container app-main">',
        f'<section id="start" data-tab-section="start" aria-label="{html.escape(guide["title"])}">',
        f"<h1>{title}</h1>",
        '<marin-actions context="page"></marin-actions>',
        '<div class="search-layout">',
        '<div class="search-side">',
        '<button type="button" class="filter-toggle" data-filter-toggle="steps" data-filter-label="Steps" aria-controls="steps-panel" hidden></button>',
        '<aside id="steps-panel" class="search-sidebar" data-filter-column-exempt="steps" aria-labelledby="steps-title">',
        '<div class="search-panel-header">',
        '<h2 class="search-panel-title" id="steps-title">Steps</h2>',
        "</div>",
        '<nav class="steps" data-steps aria-labelledby="steps-title">',
        "<ol>",
        *nav,
        "</ol>",
        "</nav>",
        "</aside>",
        "</div>",
        '<div class="search-results">',
        '<div class="steps-progress" hidden></div>',
        '<div class="steps-body">',
        '<div class="steps-toc-holder" data-steps-toc></div>',
        '<div class="steps-main">',
        *sections,
        "</div>",
        "</div>",
        "</div>",
        "</div>",
        "</section>",
        f'<marin-app-info app-name="{APP_NAME}" repo="{APP_ID}" security-src="../../security.json" security-contact-url="../../.well-known/security.txt">',
        "<template data-about>",
        ABOUT,
        "</template>",
        "<template data-accessibility>",
        ACCESSIBILITY,
        "</template>",
        "</marin-app-info>",
        "</main>",
        f'<marin-app-footer app-name="{APP_NAME}"></marin-app-footer>',
        "</body>",
        "</html>",
        "",
    ])


def shell_parts(root: Path, index: str) -> dict[str, str]:
    """What a guide page takes from the home page, so each is written once."""
    favicon = re.search(r'<link rel="icon"[^>]*>', index)
    icon = re.search(r"<template data-icon>.*?</template>", index, re.S)
    require(favicon and icon, "index.html needs its favicon link and header icon template")
    config = json.loads((root / "security.json").read_text(encoding="utf-8"))
    meta = "\n".join(line.strip() for line in SECURITY_META.generated_block(config).splitlines())
    return {"favicon": favicon[0], "icon": re.sub(r"\n\s+", "\n", icon[0]), "meta": meta}


def built(root: Path) -> dict[str, str]:
    """Every file made from content/: path below the app -> text."""
    guides = load_content(root)
    titles = {g["title"]: g["id"] for g in guides}
    home = {"schemaVersion": "1.0.0", "cards": [
        {"id": g["id"], "label": g["title"], "href": f"./guides/{g['id']}/", "description": g["description"],
         "icon": g["icon"]} for g in guides]}
    problems = BUILD_HOME.problems_in(home)
    require(not problems, f"home.json: {problems}")
    index = (root / "index.html").read_text(encoding="utf-8")
    shell = shell_parts(root, index)
    files = {"home.json": json.dumps(home, indent=2, ensure_ascii=False) + "\n",
             "index.html": BUILD_HOME.render(index, home)}
    for guide in guides:
        files[f"guides/{guide['id']}/index.html"] = guide_page(guide, titles, shell)
    return files


# Writing and checking -------------------------------------------------------------------------------------------

def files_under(root: Path, folder: str) -> dict[str, str]:
    base = root / folder
    return {p.relative_to(root).as_posix(): p.read_text(encoding="utf-8")
            for p in base.rglob("*") if p.is_file() and p.name != ".DS_Store"}


def replace_tree(root: Path, folder: str, wanted: dict[str, str]) -> bool:
    """Make root/folder hold exactly `wanted`. True when anything changed."""
    current = files_under(root, folder)
    if current == wanted:
        return False
    for name in current.keys() - wanted.keys():
        (root / name).unlink()
    for name, text in wanted.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    for path in sorted((root / folder).rglob("*"), reverse=True):
        if path.is_dir() and not any(path.iterdir()):
            path.rmdir()
    return True


def build(root: Path) -> bool:
    files = built(root)
    changed = replace_tree(root, "guides", {k: v for k, v in files.items() if k.startswith("guides/")})
    for name in ("home.json", "index.html"):
        path = root / name
        if not path.is_file() or path.read_text(encoding="utf-8") != files[name]:
            path.write_text(files[name], encoding="utf-8")
            changed = True
    return changed


def commit_of(skills: Path) -> str:
    git = lambda *args: subprocess.run(["git", "-C", str(skills), *args], capture_output=True, text=True, check=True).stdout.strip()
    commit = git("rev-parse", "HEAD")
    if git("status", "--porcelain"):
        print("WARNING: marin-skills has uncommitted changes; the lock names its last commit.", file=sys.stderr)
    return commit


def write(root: Path, skills: Path) -> bool:
    content = {f"content/{name}": text for name, text in approved_from(skills).items()}
    changed = replace_tree(root, "content", content)
    changed = build(root) or changed
    # The lock moves only with a change here, so a commit elsewhere in marin-skills starts no pull request.
    lock = root / LOCK
    if changed or not lock.is_file():
        lock.write_text(f"marin-skills {commit_of(skills)}\n", encoding="utf-8")
        changed = True
    return changed


def check(root: Path) -> None:
    files = built(root)
    on_disk = files_under(root, "guides")
    on_disk.update({name: (root / name).read_text(encoding="utf-8") for name in ("home.json", "index.html") if (root / name).is_file()})
    stale = sorted(name for name in files.keys() | on_disk.keys() if files.get(name) != on_disk.get(name))
    require(not stale, f"These do not match content/: {', '.join(stale)}. Run: python3 scripts/sync-guides.py --build")
    require((root / LOCK).is_file(), f"{LOCK} is missing")
    config = json.loads((root / "security.json").read_text(encoding="utf-8"))
    for name, text in files.items():
        if name.endswith(".html"):
            SECURITY_META.audit_html(text, config)


def warn_overdue(root: Path) -> None:
    for guide in load_content(root):
        if datetime.date.fromisoformat(guide["reviewBy"]) < datetime.date.today():
            print(f"WARNING: {guide['id']}: review was due {guide['reviewBy']}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="copy the approved guides, then build")
    mode.add_argument("--build", action="store_true", help="build the pages from content/")
    mode.add_argument("--check", action="store_true", help="change nothing; fail when the pages do not match content/")
    parser.add_argument("--from", dest="skills", type=Path, default=ROOT.parent / "marin-skills", help="a marin-skills checkout")
    args = parser.parse_args()
    try:
        if args.check:
            check(ROOT)
            print("Guide pages match content/: PASS")
        else:
            changed = write(ROOT, args.skills.resolve()) if args.write else build(ROOT)
            print("Guides updated." if changed else "No change.")
        warn_overdue(ROOT)
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
