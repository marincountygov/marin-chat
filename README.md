# Marin Chat

Use guided prompts for County work

Marin Chat gives staff guided prompts for County work. Pick a guide, follow its steps, and copy each prompt into your own AI tool. The app does not call an AI service, and it never receives your files.

- **Owner:** County of Marin
- **Audience:** Staff
- **Status:** Alpha
- **Repo:** marincountygov/marin-chat

## Guides

The guides are written and approved in [marin-skills](https://github.com/marincountygov/marin-skills). This repo keeps copies of the approved ones and builds a page for each. A guide reaches staff after two reviews: the merge in `marin-skills`, then the merge of the sync here.

## Repository

```text
content/            copies of the approved guides (never edit)
guides/<id>/        one page for each guide (built)
home.json           the home cards (built)
index.html          the home page
marin-skills.lock   the marin-skills commit the copies came from
scripts/            sync-guides.py, sync-security-meta.py, check.sh
tests/              checks
```

## Develop

```bash
python3 -m http.server 8765 --bind 127.0.0.1
bash scripts/check.sh
```

See [docs/development.md](docs/development.md).

## Accessibility

The target is WCAG 2.2 AA, using the MarinOS shell and its shared components. The app has had automated checks only, not an independent review. Prompts stay on the page as plain text, and every page can be read without JavaScript.

## Home screen

The app can be added to a phone's, tablet's or computer's home screen, where it opens in its own window. It always needs a connection, because its answers are live. It comes from the shared App Shell (`pwa:` in `marin.yml`).

## Security and privacy

Marin Chat:

- uploads nothing
- stores nothing
- needs no account
- asks for no API key

What you give an AI tool follows that tool's terms and the County's rules. See `security.json` and [SECURITY.md](SECURITY.md).

## AI use

Marin Chat provides prompts for outside AI tools. It never invokes a model or sends information to an AI service. `marin.yml` declares `ai: used: false`.

## License

MIT. See [LICENSE](LICENSE).
