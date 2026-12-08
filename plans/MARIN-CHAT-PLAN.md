# Marin Chat plan

Marin Spec becomes Marin Chat: one place for staff to pick a guide and follow its steps. Spec is one guide. Delete this plan once it is built.

## Decisions

- The app is Marin Chat (`marin-chat`). The `marin-prompt` skill is renamed `marin-chat` too.
- Icon: Lucide `messages-circle`.
- `marin-skills` owns the words. The app owns the screens.
- The spec standard moves to `marin-digital-standards`.
- Version 1 is copy and paste. The app calls no AI service, so `marin.yml` keeps `ai: used: false`.
- Only approved guides show. Only the owner marks a guide approved.
- No forwarding page for the old `/marin-spec/` address. Old links stop working after the rename.

## Not in version 1

- A chat box or any model call.
- Fill-in boxes on the page. People fill in the bracketed lines after pasting.
- Search and filters. Add them when there are more than about 12 guides.

## Guides at launch

| id | Title | Comes from | Category |
|---|---|---|---|
| `decks` | Decks | `marin-chat` skill | Writing and design |
| `describe-an-image` | Describe an image | `marin-chat` skill, images Part B | Writing and design |
| `documents` | Documents | `marin-chat` skill | Writing and design |
| `make-an-image` | Make an image | `marin-chat` skill, images Part A | Writing and design |
| `spec` | Project spec | `marin-spec` skill | Projects |

Cards run A to Z by title. `marin-brief` and developer skills have no guide file, so they stay hidden.

## Settings file

Any skill opts in by adding `<skill>/guides/<id>/guide.json`.

```text
marin-chat/
  SKILL.md
  schema/guide.schema.json
  scripts/check_guides.py
  tests/                      test log and made-up inputs
  guides/documents/
    guide.json
    steps/prepare.md
    steps/run.md
    steps/check.md
    prompts/documents.md
marin-spec/
  SKILL.md
  templates/
  interview-guide.md
  tests/
  guides/spec/
    guide.json
    steps/                    one file for each of the six steps
    prompts/                  01-analyze.md to 05-build.md
```

```json
{
  "schemaVersion": "1.0.0",
  "id": "documents",
  "title": "Documents",
  "description": "Plain, accessible rewrites of your drafts",
  "category": "Writing and design",
  "icon": { "lucide": "file-text", "markup": "<path d=\"…\"/>" },
  "owner": "Role or team, not a person's email",
  "status": "tested",
  "version": "0.3",
  "testedWith": "Microsoft 365 Copilot",
  "testedOn": "2026-12-04",
  "approvedBy": "",
  "approvedOn": "",
  "reviewBy": "2027-06-04",
  "dataWarning": "Do not paste personal information, case details, or confidential material unless your department allows it.",
  "steps": [
    { "id": "prepare", "title": "Prepare", "body": "steps/prepare.md" },
    { "id": "run", "title": "Run", "body": "steps/run.md", "prompts": ["prompts/documents.md"] },
    { "id": "check", "title": "Check", "body": "steps/check.md" }
  ]
}
```

Rules `check_guides.py` enforces:

- `status` is `draft`, `tested` or `approved`.
- `approved` needs `approvedBy` and `approvedOn`.
- `id` matches its folder and is used once.
- `description` follows the home card rule: 60 characters at most, no period.
- Every file named in `steps` exists.
- A prompt file holds only the prompt, so Copy takes the whole file.
- Each prompt stays under 7,000 characters.
- A step body is Markdown. Each `##` heading becomes a box on the step.
- `<!-- include: name.md -->` pulls in a file from the skill folder, such as the interview guide.
- Each prompt has a `file`, a `title` and an optional `note`, and shows after the step's first box.

A guide with a past `reviewBy` date prints a warning. It does not fail the check or hide the guide.

Changing a prompt's text means a new `version`, a test run, and status back to `tested` until it is approved again.

## What moves where

| Today | Goes to |
|---|---|
| `marin-spec` app: `prompts/*.md` | `marin-skills/marin-spec/guides/spec/prompts/` |
| `marin-spec` app: `standard/SPEC-STANDARD.md` | `marin-digital-standards/product-design/spec-standard.md` |
| `marin-spec` app: `standard/INTERVIEW-GUIDE.md` | `marin-skills/marin-spec/interview-guide.md` |
| `marin-spec` app: `templates/` | `marin-skills/marin-spec/templates/` |
| `marin-spec` app: `tests/test_methodology.py`, `tests/fixtures/` | `marin-skills/marin-spec/tests/` |
| `marin-spec` app: step text in `index.html` | `marin-skills/marin-spec/guides/spec/steps/` |
| `marin-skills/marin-prompt/` | `marin-skills/marin-chat/` |
| `prompts/documents.md`, `decks.md`, `images.md` | one folder per guide; "How to use" becomes the step files |

The methodology test compares the standard with the template and prompts, so its check run needs `marin-digital-standards` checked out beside `marin-skills`.

`marin-skills` has no check workflow for guides today. Add one, and require a review before merging to `main`.

## Sync

This copies the pattern `marin-data` already uses.

- `scripts/sync-guides.py` in the app replaces `scripts/sync-prompts.py`. It reads `../marin-skills`.
- It takes only `approved` guides.
- `--write` copies each guide into `content/<id>/`, then builds `home.json` and `guides/<id>/index.html`.
- `--check` fails when the pages do not match `content/`. It needs no other repo, so it runs in `scripts/check.sh`.
- `marin-skills.lock` records the commit copied.
- `.github/workflows/skills-sync.yml` runs every hour. On a change it runs the checks and pushes a `skills-sync` branch. It never merges.

So a prompt reaches staff only after two reviews: the merge in `marin-skills`, then the `skills-sync` pull request in the app.

A guide that loses `approved` status is removed from the app by the next sync. For an urgent removal, run the workflow by hand.

## Screens

### Home

- Cards in `.directory-grid`, written by the shell's `build-home.py` from the generated `home.json`.
- Each card: icon, title, one line. The title links to `./guides/<id>/`.
- No intro text, page heading, search box or action buttons.
- Works without JavaScript.
- Header: name Marin Chat, description "Guided prompts for County work".

### Guide page

- One page for each guide, using the shared steps layout. Step addresses stay as `#analyze` and so on.
- Each prompt shows in full with the shared Copy button.
- The data warning shows on the step where the person pastes material.
- The last step links to the next thing a person does, if there is one.
- Page title: "Marin Chat: Analyze (step 2 of 6)". Check how the shell builds this on a guide page, so the guide's name is not lost.

The name suggests a chat window. Keep the description and card text about prompts, so the page does not promise answers.

## Rename

### In GitHub (owner does these)

1. Rename the `marin-spec` repo to `marin-chat`.
2. Check Pages is still on for the new name.

### In the code

| Where | Change |
|---|---|
| App | name, title, header, icon, favicon, `marin.yml`, `security.json`, README, `SECURITY.md`, docs, tests, CSS and script names starting `spec-` |
| `marin-os` | `catalog.json` (id, name, URL, description, icon), `projects.json`, then regenerate `index.html`, `data/tech.json`, `data/sbom/`, `data/lighthouse.json` |
| `marin-skills` | README, `marin-chat`, `marin-spec`, `marin-new-project`, `marin-app-builder`, `plans/NEW-PROJECT-PLAN.md`, `todo.md` |
| `marin-ui` | `docs/components.md` steps layout |
| `marin-digital-standards` | `product-design/interaction-design.md`, new `spec-standard.md` |
| `marin-app-template` | `docs/development.md` |
| `marin-app-shell` | `docs/versioning.md` |

Leave changelogs and dated change notes as they are: they record history. The `marin-spec` skill keeps its name.

The icon shapes for `messages-circle` can be copied from `marin-pulse`, which already uses it.

Run the shell's `sweep-apps.py` before starting and again at the end. Search every repo for `marin-spec`, `Marin Spec`, `marin-prompt` and `Marin Prompt`.

## Build order

Each step is its own session. The live app keeps working until step 4.

1. **Format.** Done. In `marin-skills`: rename the skill, add the schema and check, convert the four prompts.
2. **Spec content.** Done. The Spec guide is `draft` until it is tested. The app's copies are frozen. Copy Spec's content into `marin-skills` and the standard into `marin-digital-standards`. Do not delete from the app yet.
3. **Approve.** Done. The owner reads the five guides and marks them approved.
4. **App.** Done. The app shows the name Marin Chat; the repo, address and catalog still say Marin Spec until step 5. Add the sync, home page and guide pages. Remove the old prompts, standard, templates, tests and sync script.
5. **Rename.** The GitHub rename, then the references.

## Done when

- The home page shows five cards, and each opens its steps.
- Each Copy button copies the same text as the file in `marin-skills`.
- An unapproved guide does not appear.
- A test change in `marin-skills` produces a `skills-sync` branch.
- Keyboard, 400% zoom and no-JavaScript checks pass.
- A search for the old names finds only history.

## Later: the chat version

Plan this on its own. It needs a server, sign-in, rules for records and privacy, County approval, a chosen model provider and an updated AI disclosure. The settings files carry over and can gain fill-in fields then.
