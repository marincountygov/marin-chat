# Working on Marin Chat

## Architecture

Marin Chat is a static MarinOS app built from `marin-app-template`. It vendors a pinned Marin App Shell under `vendor/marinos/`; `platform.shell` in `marin.yml` must match `vendor/marinos/manifest.json`. Never edit `vendor/marinos/`.

It shows guides, and is not an AI application. It calls no AI service, uploads and stores nothing, needs no account, and has no database. `marin.yml` declares `ai: used: false` and `services: none`. Keep it that way unless the owner changes the scope.

## Source of truth

- `marin-skills` owns the words: `<skill>/guides/<id>/guide.json` with its steps and prompts. This app owns the screens.
- Only approved guides show. Only the owner marks a guide approved.
- `content/`, `guides/`, `home.json`, `marin-skills.lock` and the cards in `index.html` are made by `scripts/sync-guides.py`. Never edit them. To change a word, change it in `marin-skills`.
- To change a guide page, change `scripts/sync-guides.py`, then run `python3 scripts/sync-guides.py --build`. The About and Accessibility text is in that script and copied by hand into `index.html`.
- A guide page takes its favicon and header icon from `index.html`, and its security meta tags from `security.json`.
- The script reads files from `marin-skills` as text and never runs any. It escapes every word, accepts only `https` links and plain icon shapes, and stops on Markdown it cannot show. Keep it that way.

## UI rules

- The home page is cards only: no intro text, page heading, search box or buttons. `<main data-page-actions="script">` stops the shell adding page buttons. Add search and filters when there are more than about 12 guides.
- A guide page has one `h1` (the guide), the shell's page buttons, and the shell's steps layout (`nav.steps[data-steps]`; see "Steps layout" in `marin-ui/docs/components.md`). Do not write step, progress, Previous, Next or "On this page" code. Without JavaScript every step shows.
- Each `##` heading in a step file is a `.step-box`. The prompts follow the step's first box. The data warning shows on the first step that has a prompt.
- "the <Title> guide" in a step's text links to that guide.
- The page title is "Marin Chat: <guide> | Marin County", so the shell writes "Marin Chat: <guide>: <step> (step 2 of 3)".
- Copy is the shell's action button (`<marin-actions context="section">`), with a plain-text format the app gives it. Do not write your own copy code.
- The app stores nothing in the browser. The shell keeps its own catalog cache; that is not the app's.
- Use sentence case and plain language. No "view" in button or link text. No unprompted nested lists.

## Outside code

Do not add a library, package, font, GitHub Action, container, outside script or copied code on your own. This goes for people and tools, tests included.

1. Try without it: the browser, Node or Python, the App Shell, Marin UI, or something already on `marin-digital-standards/security/approved-dependencies.json`.
2. If that does not work, stop. Fill in the request form in `marin-digital-standards/security/dependencies.md` and give it to the platform owner.
3. Add it only after the list has it, at the exact version listed.

`.github/workflows/shared-checks.yml` checks every pull request against the list. Never change that file, or hide a file from the check, to make it pass.

## Before finishing

Run `bash scripts/check.sh`, and `bash scripts/check.sh --browser` when Playwright and Chromium are available. State anything you did not run. After editing `security.json`, run `python3 scripts/sync-security-meta.py --write` and then `python3 scripts/sync-guides.py --build`. Do not commit, push, or register the app in `marin-os` unless asked.

## References

- `marin-app-shell`, `marin-ui`, `marin-digital-standards`, `marin-skills`, `marin-app-template`, `marin-os`
