#!/usr/bin/env python3
"""Marin Chat checks over local HTTP: the home cards, each guide's steps, Copy, keyboard, reflow and
no-JavaScript access. Reuses the starter smoke test's server and helpers."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys

from browser_smoke import configure, ready, require, serve, no_overflow

ROOT = Path(__file__).resolve().parents[1]
GUIDES = sorted((json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "content").glob("*/guide.json")),
                key=lambda g: g["title"].casefold())


def prompts(guide: dict):
    for step in guide["steps"]:
        for prompt in step.get("prompts", []):
            text = (ROOT / "content" / guide["id"] / prompt["file"]).read_text(encoding="utf-8")
            yield step["id"], "prompt-" + Path(prompt["file"]).stem, text.rstrip("\n")


def check_guide(page, base_url: str, guide: dict) -> None:
    gid, steps = guide["id"], guide["steps"]
    total = len(steps)
    page.goto(f"{base_url}guides/{gid}/", wait_until="networkidle")
    ready(page)
    require(page.locator("h1").all_text_contents() == [guide["title"]], f"{gid}: the guide title is the one h1")
    require(page.locator("a.app-title__link").get_attribute("href") == "../../", f"{gid}: the app name should link home")
    require(page.locator("nav.steps .step-name").all_text_contents()
            == [f"{n}. {s['title']}" for n, s in enumerate(steps, 1)], f"{gid}: step names differ")
    require(page.title() == f"Marin Chat: {guide['title']}: {steps[0]['title']} (step 1 of {total})",
            f"{gid}: the page title should name the guide and step: {page.title()}")
    warned = next(s["id"] for s in steps if s.get("prompts"))
    require(page.locator(".steps-main .app-alert").count() == 1
            and page.locator(f"#{warned} .app-alert").text_content().strip() == guide["dataWarning"],
            f"{gid}: the data warning belongs on the first step with a prompt")
    for step_id, pid, text in prompts(guide):
        page.locator(f"nav.steps a[href='#{step_id}']").click()
        panel = page.locator(f"#{pid}")
        require(panel.evaluate("el => el.scrollHeight <= el.clientHeight + 1"), f"{gid}: {pid} should show in full")
        group = page.locator(f"marin-actions[for='#{pid}']")
        button = group.locator("[data-marin-action=copy]")
        require(button.is_visible(), f"{gid}: no Copy button for {pid}")
        button.focus()
        page.keyboard.press("Enter")
        status = group.locator(".action-status[role=status]")
        page.wait_for_function("el => el.textContent.startsWith('Copied ')", arg=status.element_handle())
        copied = page.evaluate("() => navigator.clipboard.readText()")
        require(copied == text, f"{gid}: the clipboard differs from {pid}")
    # A step address opens that step.
    page.goto(f"{base_url}guides/{gid}/#{steps[-1]['id']}", wait_until="networkidle")
    ready(page)
    require(page.locator(f"#{steps[-1]['id']}").is_visible() and not page.locator(f"#{steps[0]['id']}").is_visible(),
            f"{gid}: a step address should open that step")
    # The footer pages work from a guide page, and read the app's own security file.
    page.locator(".app-footer__nav a[href='#security']").click()
    page.locator("[data-security-content]").get_by_text("Content Security Policy").first.wait_for()


def run() -> None:
    from playwright.sync_api import sync_playwright

    with serve() as base_url, sync_playwright() as pw:
        executable = shutil.which("chromium") or shutil.which("chromium-browser") or shutil.which("google-chrome")
        options = {"headless": True, "args": ["--no-sandbox", "--disable-dev-shm-usage"]}
        if executable:
            options["executable_path"] = executable
        browser = pw.chromium.launch(**options)
        try:
            context = browser.new_context(viewport={"width": 1280, "height": 900})
            context.grant_permissions(["clipboard-read", "clipboard-write"], origin=base_url.rsplit("/", 2)[0])
            problems, _ = configure(context, base_url)
            page = context.new_page()
            page.goto(base_url, wait_until="networkidle")
            ready(page)
            links = page.locator(".directory-grid h2 a")
            require(links.all_text_contents() == [g["title"] for g in GUIDES], "Cards differ from the guides, A to Z")
            require(page.locator("#start input, #start marin-actions, #start button").count() == 0,
                    "The home page has cards only")
            links.first.focus()
            page.keyboard.press("Enter")
            page.wait_for_url(f"{base_url}guides/{GUIDES[0]['id']}/")
            for guide in GUIDES:
                check_guide(page, base_url, guide)
            require(not problems, f"Browser errors: {problems}")
            context.close()

            # 320 px is what a 1280 px screen gives at 400% zoom.
            narrow = browser.new_context(viewport={"width": 320, "height": 800})
            narrow_problems, _ = configure(narrow, base_url)
            small = narrow.new_page()
            small.goto(base_url, wait_until="networkidle")
            ready(small)
            no_overflow(small)
            for guide in GUIDES:
                small.goto(f"{base_url}guides/{guide['id']}/", wait_until="networkidle")
                ready(small)
                for index, step in enumerate(guide["steps"]):
                    no_overflow(small)
                    if index < len(guide["steps"]) - 1:
                        small.locator(f"#{step['id']} [data-next-step]").click()
            require(not narrow_problems, f"Narrow browser errors: {narrow_problems}")
            narrow.close()

            plain = browser.new_context(java_script_enabled=False)
            nojs = plain.new_page()
            nojs.goto(base_url, wait_until="networkidle")
            require(nojs.locator(".directory-grid h2 a:visible").count() == len(GUIDES), "Cards need to work without JavaScript")
            for guide in GUIDES:
                nojs.goto(base_url, wait_until="networkidle")
                nojs.locator(".directory-grid h2 a", has_text=guide["title"]).click()
                require(all(nojs.locator(f"#{s['id']}").is_visible() for s in guide["steps"]),
                        f"{guide['id']}: a step is hidden without JavaScript")
                for _, pid, text in prompts(guide):
                    require(nojs.locator(f"#{pid}").text_content() == text, f"{guide['id']}: {pid} differs without JavaScript")
                require(nojs.locator("marin-actions .action-button:visible, [data-next-step]:visible").count() == 0,
                        "Copy and Next should stay hidden without JavaScript")
            plain.close()
        finally:
            browser.close()


if __name__ == "__main__":
    try:
        run()
        print("Marin Chat browser workflow: PASS")
    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(1)
