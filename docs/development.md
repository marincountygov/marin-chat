# Development

Marin Chat is a static MarinOS app. There is no package manager or server code. The general shell, security, and update guidance is in [marin-app-template/docs/development.md](https://github.com/marincountygov/marin-app-template/blob/main/docs/development.md). This file covers what is specific to Marin Chat.

## Run locally

```bash
python3 -m http.server 8765 --bind 127.0.0.1
```

Open `http://127.0.0.1:8765/`. Do not use `file://`: the shell fetches `security.json`.

## Guides

`scripts/sync-guides.py` has three modes:

- `--write` copies the approved guides from `../marin-skills` (or `--from <folder>`) into `content/`, then builds the pages.
- `--build` builds the pages from `content/` only. Use it after changing the script, `security.json`, or the icon in `index.html`.
- `--check` fails when the pages do not match `content/`. It needs no other repo, so `scripts/check.sh` runs it.

A guide that loses `approved` status is removed by the next `--write`. If no guide is approved, the script stops and changes nothing. A guide past its `reviewBy` date prints a warning and stays.

## Sync workflow

`.github/workflows/skills-sync.yml` runs every hour. When the approved guides have changed, it runs the checks and pushes a `skills-sync` branch. It never merges. The run summary has the link to open a pull request. For an urgent removal, run the workflow by hand from the Actions tab.

## Checks

```bash
bash scripts/check.sh
bash scripts/check.sh --browser
```

The browser option needs Playwright for Python and Chromium. It runs the starter smoke test, the guide test (`tests/browser_guides.py`), and the CSP test. Automated checks are not an accessibility audit. Review keyboard use, screen reader behavior, 400% zoom, and light and dark mode by hand.

## Automatic check

`.github/workflows/check.yml` runs `bash scripts/check.sh --browser` on every push and pull request to `main`. It fails when a page no longer matches `content/`. It has read-only access and uses no secrets.

## Security

`security.json` uses the `internal` profile. After a reviewed change, run `python3 scripts/sync-security-meta.py --write` and then `python3 scripts/sync-guides.py --build`. Marin Chat calls no outside service of its own, so `marin.yml` declares `services: none`.

## Updating the shell

Use the shell installer from a trusted `marin-app-shell` checkout, then set `platform.shell` in `marin.yml` to the installed version. Do not edit `vendor/marinos/`.

## Deployment

GitHub Pages at `https://marincountygov.github.io/marin-spec/`. Keep `.nojekyll`.
