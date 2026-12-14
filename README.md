# Project Wiki Template

[![CI](https://github.com/ch-geo/_second_brain/actions/workflows/ci.yml/badge.svg)](https://github.com/ch-geo/_second_brain/actions/workflows/ci.yml)

This template gives each project a knowledge base. Claude Code keeps the knowledge base current, and you read it in Obsidian. The template uses the "LLM Wiki" pattern:
- **You** add raw material, ask questions and set the direction.
- **Claude** writes a wiki from that material and keeps it current. Claude summarizes each source, links related pages, flags contradictions and updates the index and the log.

The wiki keeps what Claude learns. Thus Claude does not read all raw files again for each question.

> Obsidian is the IDE, Claude is the programmer, the wiki is the codebase.

## Layout

| Path | Owner | What |
|---|---|---|
| `raw/` | you | Your sources, in `meetings/`, `daily/`, `resources/`, `notes/` and `assets/`. Claude reads them but never changes them. |
| `wiki/` | Claude | `index.md`, `log.md` and `overview.md`, plus the folders `sources/`, `phases/`, `topics/`, `entities/`, `decisions/` and `analyses/` |
| `CLAUDE.md` | both | The schema: the conventions that Claude follows, with a pointer to each command. Change it when your needs change. |
| `.claude/commands/` | both | The slash commands `/ingest`, `/query`, `/lint`, `/refactor`, `/status`, `/triage` and `/brief` |
| `.claude/project.md` | you | The project name, the qmd collection and a short description. `CLAUDE.md` imports this file. `scripts/setup-qmd.sh` fills the name and the collection. |
| `.claude/settings.json` | both | Shared Claude Code permissions and hooks. They allow the lint script, qmd search, the qmd index refresh and read-only git commands without a prompt. They deny edits to `raw/` and reads of `.env` files (see [Claude Code guardrails](#claude-code-guardrails)). Put your own permissions in `.claude/settings.local.json`, which git ignores. |
| `.claude/tags.md` | both | The closed tag vocabulary: `client/`, `tech/`, `theme/` and `process/` tags. `wiki_lint.py` rejects any other tag. Claude adds a tag when 2+ pages need it. |
| `.claude/hooks/` | both | The Claude Code hooks: `guard_raw.py` and `lint_on_stop.py` |
| `_templates/` | you | Note templates: `New Note` (the Cmd+N router), Meeting, Standup, Note, Resource and Daily. `_templates/wiki/` holds the page skeletons that Claude uses. |
| `scripts/` | — | `init.sh` (first run), `sync-template.sh` (template updates), `wiki_lint.py` (health check), `check_secrets.py` (secret check) and `setup-qmd.sh` (search index) |
| `tests/` | — | Fixture tests for `wiki_lint.py`. Run `python3 -m unittest discover -s tests`. |
| `.githooks/` | — | Git hooks. `pre-commit` runs the secret check on the staged files and the wiki linter (see [Checks](#checks)). |
| `.github/workflows/` | — | CI: `ci.yml` runs the linter, the tests, the secret check and gitleaks (see [Checks](#checks)). |
| `Home.md`, `_bases/` | both | Your start page: Bases views over the wiki (open questions, engagements, patterns, lessons, recently updated, sources by series, stale pages, decisions, phases). The template sync overwrites them. |
| `Progress Board.md` | you (Claude only adds cards to Triage and TODO) | Kanban board. `/ingest` adds TODO cards to it (see [TODOs](#todos)). |

## Prerequisites

Install these tools before you do the steps in [After cloning](#after-cloning). Only whisper.cpp is optional.

| Tool | Needed for | Install |
|---|---|---|
| [Claude Code](https://docs.anthropic.com/en/docs/claude-code/setup) | Runs `/ingest`, `/query`, `/lint` and `/refactor` | Follow the [setup guide](https://docs.anthropic.com/en/docs/claude-code/setup) |
| [Git](https://git-scm.com/downloads) | Version control. `/ingest` uses `git config user.name` as the owner of TODO cards (see [TODOs](#todos)). | Set your name once: `git config --global user.name "<your name>"` |
| [Python](https://www.python.org/) 3.9 or newer | `scripts/wiki_lint.py`, which `/ingest`, `/lint` and `/refactor` run. It uses the standard library only. | [python.org](https://www.python.org/downloads/) or your package manager |
| [Node.js](https://nodejs.org/) with [npm](https://www.npmjs.com/) | Installs [qmd](https://github.com/tobi/qmd), the search index for `wiki/` | [nodejs.org](https://nodejs.org/), then `npm i -g @tobilu/qmd` |
| [Obsidian](https://obsidian.md/download) 1.14.4 or newer | Shows the vault. Advanced Audio Recorder needs 1.14.4 or newer. | [obsidian.md/download](https://obsidian.md/download) |
| [whisper.cpp](https://github.com/ggml-org/whisper.cpp) and a speech model (optional) | Transcribes recorded meetings on your computer | See [Recording meetings](#recording-meetings) |

### Platforms

The author tests the template on macOS. On Windows and Linux, these points are different:
- **New-note hotkey.** Press Ctrl+N where this README says Cmd+N.
- **Setup scripts.** `scripts/init.sh`, `scripts/setup-qmd.sh` and `scripts/sync-template.sh` are bash scripts. On Windows, run it in [WSL](https://learn.microsoft.com/windows/wsl/install) or [Git Bash](https://gitforwindows.org/). Install qmd in the same environment.
- **Python command.** The commands call `python3`. On Windows, this name can open the Microsoft Store instead of Python. Run Claude Code in WSL, or make sure `python3` starts Python.
- **whisper.cpp paths.** The vault presets macOS paths for the binary and the model. Replace them as step 4 of [One-time setup](#one-time-setup) describes.
- **System audio on Linux.** The recorder captures only the microphone, unless you select a loopback input device. See **System audio** after [One-time setup](#one-time-setup).

## After cloning

Do these steps once for each new project.

1. Create your project repo from the template. On GitHub, click **Use this template** > **Create a new repository**. Then clone your new repo into a folder with the project name, for example `acme-data-platform`.
   Do not `git clone` the template repo itself. A clone keeps `origin` pointed at the template, and `scripts/init.sh` stops.
2. Run `scripts/init.sh --dry-run` to see the changes. Then run `scripts/init.sh`. To use a collection name other than the folder name, give it as an argument.
   The script does these steps:
   - It stops if `origin` is the template repo or if `git config user.name` is not set. It tells you how to fix each problem.
   - It enables the git hooks (`git config core.hooksPath .githooks`). The pre-commit hook stops a commit if a staged file holds an API key, a token or a password. It also stops a commit on wiki lint errors.
   - It resets `wiki/log.md` to one `init` entry and removes the sample cards from `Progress Board.md`. It does this only when the wiki has no source pages and no `ingest` entries.
   - It adds a `template` remote for [template updates](#update-from-the-template).
   - It runs `scripts/setup-qmd.sh` if qmd is installed. This script registers `wiki/` with [qmd](https://github.com/tobi/qmd) and fills the project and the collection in `.claude/project.md`.

   A second run of `init.sh` changes nothing that the first run did.
   If a different folder already uses the collection name, `setup-qmd.sh` stops. Run it again with a different name. On a second run, `setup-qmd.sh` re-indexes all your qmd collections, because `qmd update` has no collection filter.
3. Write a one-line description of the project in `.claude/project.md`.
4. Review the changes with `git status` and `git diff`, then commit them.
5. Open the folder as an Obsidian vault. If Obsidian asks, enable community plugins. The vault includes all seven plugins (see [Obsidian setup](#obsidian-setup-preconfigured)).
6. Enable **Settings > Templater > Trigger Templater on new file creation**. Do this step on each computer.
   Templater keeps this setting in the local storage of Obsidian, not in `data.json`. Thus the vault cannot include it. Without it, Cmd+N creates an empty `Untitled` note (see [New notes](#new-notes)).
7. Optional: configure local recording and transcription of meetings (see [Recording meetings](#recording-meetings)).
8. Ask Claude: *"fill in wiki/overview.md with me"*. Claude asks you for the goal, client, role, dates and scope.

## Update from the template

`scripts/sync-template.sh` copies the newest schema from the template repo into your project. It never commits.

1. Run `scripts/sync-template.sh --dry-run`. The script fetches the `template` remote and shows a diffstat of the schema paths.
2. Run `scripts/sync-template.sh`. The script checks out the schema paths from `template/main` and stages them.
3. Review the changes with `git diff --staged`. Keep your own changes where you need them.
4. Commit the changes.

| Synced (schema) | Merged | Never synced (your project) |
|---|---|---|
| `CLAUDE.md`, `.claude/commands/`, `.claude/hooks/`, `.claude/settings.json`, `_templates/wiki/`, `scripts/`, `tests/`, `.githooks/`, `.github/`, `.obsidian/core-plugins.json`, `.obsidian/backlink.json`, `Home.md`, `_bases/` | `.gitignore`: the script adds the template lines that your file does not have. It keeps your own lines. `.claude/tags.md`: the script adds the starter file only if you have none. | `.claude/project.md`, `wiki/`, `raw/`, `Progress Board.md`, `scripts/ingest-skip.txt`, the note templates in `_templates/` |

The script stops if a schema path has uncommitted changes. It does not delete files that the template removed. Delete them yourself after you read the diffstat. The sync resets the core plugins that you turned on or off in Obsidian, and your edits to `Home.md`. New lint rules can fail on existing pages: run `/lint` before you commit. If you changed `CLAUDE.md` or `.claude/settings.json` for your project, merge your changes again after the sync. Put personal permissions in `.claude/settings.local.json`, which the sync never touches.

## Daily use

Add sources to `raw/`, then run a slash command in Claude Code. Each row shows one task.

| When you | Run |
|---|---|
| Add a source to `raw/`. For example, record a call (see [Recording meetings](#recording-meetings)). Or save a meeting note, an article or a thread. | `/ingest pending`. To ingest one file, run `/ingest raw/meetings/<file>.md`. If you edit an ingested file, `/ingest pending` updates its source page. |
| Have a question about the project | `/query <question>`. Claude can save good answers in `wiki/analyses/`. |
| Answer open questions, correct a fact, or rename or merge pages | `/refactor <what changed>`. Without an argument, Claude asks you the open questions. |
| Want a health check (once a week) | `/lint` |
| Want a digest of the last days: changes, open questions, cards and pending files | `/status`, or `/status 30` for 30 days. Claude can save the digest in `wiki/analyses/`. |
| Prepare for a meeting | `/brief <meeting series, entity or topic>`, for example `/brief steerco`. Without an argument, Claude uses the most recent meeting series. `/ingest` sets the series of each meeting (see [Meeting series](#meeting-series)). |
| Have cards in the Triage lane | `/triage`. Claude shows each card and its details. You accept, reject or edit it, and then you drag it. |

Useful commands:
```bash
python3 scripts/wiki_lint.py --pending     # raw files not ingested, or (changed) since ingest; skips scripts/ingest-skip.txt
python3 scripts/wiki_lint.py               # structural health check
python3 scripts/wiki_lint.py --fix-counts  # set open_questions: on each page (the only mode that writes)
python3 scripts/wiki_lint.py --style       # health check plus writing-style warnings
python3 scripts/wiki_lint.py --root <dir>  # check a wiki repo in another folder
python3 scripts/wiki_lint.py --hash <path>  # raw_hash value for a source page (ingest writes it)
python3 scripts/wiki_lint.py --series       # meeting series: count, last date, last page
python3 scripts/wiki_lint.py --series <name> # meeting pages of one series, oldest first
python3 scripts/wiki_lint.py --index        # index.md sections, line ranges and read mode (full or sections)
grep "^## \[" wiki/log.md | tail -5        # 5 most recent log entries
```

## Checks

Two layers of checks keep the wiki valid and keep keys out of git.

| Check | Pre-commit hook (`.githooks/pre-commit`) | CI (`.github/workflows/ci.yml`) |
|---|---|---|
| `scripts/check_secrets.py` | Staged files | All tracked files |
| `scripts/wiki_lint.py` (errors only) | Yes | Yes |
| `python3 -m unittest discover -s tests` | No | Yes, if `tests/` exists |
| [gitleaks](https://github.com/gitleaks/gitleaks) | No | All commits |

CI runs on each push and each pull request. It installs the gitleaks CLI, pinned to a version and a SHA-256, because the CLI needs no licence key. In your own repo, change the badge URL at the top of this README to your repo.

### Claude Code guardrails

`.claude/settings.json` keeps Claude from changing `raw/` and makes Claude fix lint errors before it finishes.

| Guardrail | What it does |
|---|---|
| `permissions.deny` | Stops the Edit, Write and NotebookEdit tools on `raw/**`. Stops the Read tool on `.env` and `.env.*` files. |
| PreToolUse hook `guard_raw.py` | Stops Bash commands that change `raw/`: `rm`, `mv`, `cp` onto `raw/`, `sed -i`, `>` or `>>` into `raw/`, `git rm` and `git mv`. Claude gets the reason. The hook allows reads, such as `cat` and `grep`, and commands that it cannot parse. |
| Stop hook `lint_on_stop.py` | Runs `python3 scripts/wiki_lint.py` when `git status --porcelain wiki/` shows changes. On lint errors, Claude gets the errors and must fix them before it stops. If Claude already continued once because of this hook, the hook lets Claude stop. Thus it cannot loop. |

The hooks need `python3`. To change `raw/` yourself, use Obsidian or your own shell. The guardrails apply to Claude only.

## TODOs

`/ingest` finds your action items in each source and adds them as cards to `Progress Board.md`. Each card links to its source page. You move the cards. Claude never moves, ticks or deletes them.

**Lanes.** The board has four lanes: **Triage → TODO → In Progress → Done**.
- Claude adds `#suggested` cards to Triage and all other cards to TODO. Claude writes to no other lane.
- Drag a card to the next lane when its status changes.
- Drag a card to **Done** to tick it. Done is the lane with the *Complete* marker.
- If a later source says that an action is done, Claude only tells you in the ingest summary.

**Tags.** Each card has one tag, or no tag:

| Tag | Meaning |
|---|---|
| *(none)* | An action that someone gave you, or an action that you volunteered for |
| `#follow-up` | Someone owes you something. Remind them. |
| `#ask` | A question that you must get an answer to |
| `#suggested` | Claude inferred this action, and the source does not state it. Drag the card to TODO to accept it, or archive it to reject it. |

**Details.** The source page holds the details of each card.
- Hover over the source link of a card. A popup shows why the action is important, when it is done, who gave it and the related pages.
- Click the link to open the source page at that action.

**Due dates.** Claude adds a due date (`@{YYYY-MM-DD}`) only when the source gives one.

**Board style.** The board shows a minimum of detail.
- The board hides checkboxes and collapses the Done lane.
- Tags and dates show in the card footer. Dates are relative, for example "in 3 days". Overdue dates are red.
- The CSS snippet `.obsidian/snippets/kanban-cards.css` sets the card spacing and font.
- On source pages, each details block starts with `#todo`. The CSS snippet `.obsidian/snippets/todo-blocks.css` shows this tag as a colored pill and indents the details below it. Thus TODOs look different from other bullets, without a second checkbox.

**TODO view.** `wiki/todos.md` is a Dataview view of the open cards.
- It starts with a **This week** summary: overdue cards, cards due within 7 days, cards that wait on others and cards to triage.
- Then it lists the cards by source and by type.

`.claude/commands/ingest.md` holds the full rules, under **TODOs**. `CLAUDE.md` holds a summary.

## New notes

Press **Cmd+N**, select **Meeting**, **Standup**, **Note** or **Resource**, and type a title. Standup does not ask for a title. Templater adds a date prefix to the file name, moves the note to its folder and inserts the matching template:

| Type | File | Template |
|---|---|---|
| Meeting | `raw/meetings/YYYY-MM-DD-<title>.md` | `_templates/Meeting Template.md` |
| Standup | `raw/meetings/YYYY-MM-DD-standup.md` | `_templates/Standup Template.md` |
| Note | `raw/notes/YYYY-MM-DD-<title>.md` | `_templates/Note Template.md` |
| Resource | `raw/resources/YYYY-MM-DD-<title>.md` | `_templates/Resource Template.md` |
| Daily (*Open today's daily note*) | `raw/daily/YYYY-MM-DD.md` | `_templates/Daily Note Template.md` |

The router needs the Templater trigger from step 6 of [After cloning](#after-cloning). If you cancel the prompts, an empty `Untitled` note stays in `raw/notes/`. Delete it.

**How the router works**
1. Cmd+N creates an empty note in `raw/notes/`.
2. Templater has a folder template for `raw/notes/`. It runs `_templates/New Note.md` on the new note.
3. `New Note.md` asks for the type and the title. It does not ask for a title when the type has a fixed `title` in `types`, as Standup has.
4. `New Note.md` moves the note and inserts the template of the type. It replaces `{{title}}` with the title.
5. The Templater setting *Automatic jump to cursor* puts the cursor at the `tp.file.cursor()` marker. For Meeting and Standup, the marker is under **Notes**, where the transcript of a recording goes. For Note and Resource, it is the first bullet.
6. The Templater setting *Jump to note content after creating note* moves the focus from the title to the body.

The router runs only on empty new files. Thus it does not change pasted or recorded notes.

### Meeting series

A meeting series is a recurring meeting, for example a weekly architecture review. `/brief` uses the series to find where the last meeting of the series left off.
- **Meeting note.** The Meeting template asks for the series. Pick an existing series, **+ New series** or **One-off meeting**. The Standup template always sets `series: standup`.
- **Ingest.** `/ingest` copies the series to the source page as `series:`. A note without a series gets one from its title, or from its attendees and date. Claude asks you to confirm an inferred series, and asks you for the series when nothing matches.
- **Checks.** The linter warns on a meeting source page without `series:`, and on two series names that look like one series, such as `arch-review` and `arch-reviews`. Use `/refactor` to merge them.

**Rules**
- Do not put a cursor marker in frontmatter. Live Preview shows frontmatter as Properties, and the marker stays in the note.
- To add a type, add a line to `types` in `New Note.md`. Then create the template for that type.
- If you write a meeting note on a later day, correct the date in the file name and in `date:`.

The ISO date prefix sorts the notes by date. It also matches the `YYYY-MM-DD-<slug>` names of the source pages in the wiki.

## Obsidian setup (preconfigured)

The vault includes these settings. You do not have to change them.
- **Folders.** New notes go to `raw/notes/`, and the router then moves them (see [New notes](#new-notes)). Daily notes go to `raw/daily/`, and attachments go to `raw/assets/`. Excalidraw keeps drawings, its template and its scripts in `raw/assets/excalidraw/`.
- **Dates.** Templates use the `YYYY-MM-DD` date format.
- **Graph view.** The graph shows only `wiki/`, with one color for each page type.
- **Properties and backlinks.** The Properties core plugin is on. Each note shows its backlinks at the bottom, so an entity page lists every page that links to it.
- **Aliases.** Each wiki page has plain names in `aliases:`. Quick Switcher (Cmd/Ctrl+O) finds a page by these names.
- **Tags and kind.** Tags are namespaced (`tech/gcp`, `client/acme`), so the tag pane shows one tree per namespace. `kind:` says what an entity or topic is. Each topic page lists the pages that share a tag in its `## Related` Base view.
- **Home.** `Home.md` shows Bases views over the wiki: pages with open questions (by `open_questions:`, which `wiki_lint.py --fix-counts` keeps), engagements, patterns and lessons (by `kind:`), recently updated pages, sources by meeting series, stale pages (active, no update in 90 days, the same as `wiki_lint.py`), decisions and phases. Bookmark it once per vault (Obsidian keeps bookmarks in `.obsidian/bookmarks.json`, which Git ignores).
- **Local graph (one-time step).** Obsidian keeps the sidebar layout in `.obsidian/workspace.json`, which Git ignores. Open the command palette and run *Graph view: Open local graph*. Drag the tab into the right sidebar and set the depth to 1.
- **Plugins.** The vault includes [Kanban](https://github.com/community-archive/obsidian-kanban), [Excalidraw](https://github.com/zsviczian/obsidian-excalidraw-plugin), [Dataview](https://github.com/blacksmithgu/obsidian-dataview), [Advanced Audio Recorder](https://github.com/akhmialeuski/advanced-audio-recorder), [Templater](https://github.com/SilentVoid13/Templater), [Smart Connections](https://github.com/brianpetro/obsidian-smart-connections) and [Smart Lookup](https://github.com/brianpetro/smart-lookup-obsidian). `wiki/todos.md` uses Dataview to list the open cards. `Home.md` and `overview.md` use the built-in Bases plugin instead.
- **Semantic search.** Smart Connections shows the notes that are related to the open note. Smart Lookup finds notes that match the meaning of a question. Both plugins use a local embedding model (`TaylorAI/bge-micro-v2`). Obsidian downloads the model once from Hugging Face. After that, no note content leaves your computer.
- **Search index.** The index is in `.smart-env/`. Git ignores this folder, and each computer builds its own index when it first opens the vault. Git tracks the settings file `.smart-env/smart_env.json`, which excludes `_templates/` from the index.
- **API keys.** Do not add an API key in the plugin settings. Git tracks the files that keep these keys:
  - `.smart-env/smart_env.json`: the API-based models and the chat keys of Smart Connections and Smart Lookup.
  - `.obsidian/plugins/advanced-audio-recorder/data.json`: the `*ApiKey` and `*ApiKeySecret` fields of the cloud transcription and LLM engines. Use the local whisper.cpp engine.
  - `.obsidian/plugins/obsidian-excalidraw-plugin/data.json`: the `openAIAPIToken` and `taskboneAPIkey` fields.

  The pre-commit hook (step 2 of [After cloning](#after-cloning), `scripts/init.sh`) stops a commit that puts a value in one of these fields. Run `python3 scripts/check_secrets.py` to check all tracked files.
- **Tip.** Give *Download attachments for current file* a hotkey. Then clipped images go to `raw/assets/`.

## Recording meetings

> [!IMPORTANT]
> Ask all participants for consent before you record a meeting. Laws such as the GDPR in the EU apply to recordings of people. Tell the participants that the transcript goes into a git repository. Also obey the recording rules of your employer and your client.

[Advanced Audio Recorder](https://github.com/akhmialeuski/advanced-audio-recorder) records your microphone and the sound output of your computer, which contains the other participants. You do not need a virtual audio driver. [whisper.cpp](https://github.com/ggml-org/whisper.cpp) transcribes the recording on your computer. The plugin writes the transcript into the note where you started the recording. No audio or text leaves your computer.

The vault includes the plugin settings in `.obsidian/plugins/advanced-audio-recorder/data.json`:
- Language: English.
- Transcription: starts after each recording.
- LLM post-processing, chapters and quick notes: off.

| What | Where |
|---|---|
| Audio (`meeting-YYYY-MM-DD-HHMMSS.webm`), git-ignored | `raw/assets/recordings/` |
| Timestamped transcript, under `## 📝 Transcript` | the meeting note you recorded from |
| Speech model | `/Users/Shared/whisper.cpp/` (macOS) |

### One-time setup
1. **Install whisper.cpp.** The plugin runs its `whisper-cli` binary.
   | OS | Install |
   |---|---|
   | macOS | Run `brew install whisper-cpp` with [Homebrew](https://brew.sh/). On Apple Silicon, whisper.cpp uses Metal acceleration. |
   | Windows | Download `whisper-bin-x64.zip`, or the BLAS or CUDA build, from the [whisper.cpp releases](https://github.com/ggml-org/whisper.cpp/releases). Unzip it to a permanent folder, for example `C:\Tools\whisper.cpp\`. |
   | Linux | Build it from source: `git clone https://github.com/ggml-org/whisper.cpp && cd whisper.cpp && cmake -B build && cmake --build build --config Release`. The binary is `build/bin/whisper-cli`. |
2. **Download the model** [`ggml-large-v3-turbo-q5_0.bin`](https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo-q5_0.bin) (~550 MB, multilingual). On macOS, put it in `/Users/Shared/whisper.cpp/`. The vault settings use this path:
   ```bash
   mkdir -p /Users/Shared/whisper.cpp && cd /Users/Shared/whisper.cpp
   curl -LO https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo-q5_0.bin
   ```
3. **Update Obsidian** to 1.14.4 or newer (**Settings > General > Check for updates**). The vault includes the plugin (2.5.0), and `community-plugins.json` enables it. The plugin reads its settings from `data.json` in the vault.
4. **Check the engine paths.** `data.json` sets the values in **Settings > Advanced Audio Recorder > Transcription > Engines > Local whisper.cpp**. The values are for macOS with Homebrew on Apple Silicon. They are the same for each user:
   - **whisper.cpp binary path**: `/opt/homebrew/bin/whisper-cli`. With Homebrew on Intel, use `/usr/local/bin/whisper-cli`. The path must be absolute, because Obsidian does not search your shell `PATH` or expand `~`.
   - **Model path**: `/Users/Shared/whisper.cpp/ggml-large-v3-turbo-q5_0.bin`.
   - **Extra arguments**: empty. The plugin adds these arguments after its own flags. Thus a `-l` argument here overrides **Language**.

   On Windows or Linux, replace the two paths with your own paths. Do not commit this change to `data.json`.
5. **macOS only: give Obsidian permission to record.** Open **System Settings > Privacy & Security > Screen & System Audio Recording** and allow **Obsidian**. If Obsidian is not in the list, add it with **+**. Then quit Obsidian and open it again. On the first recording, allow the microphone when macOS asks.

**System audio.** The plugin records system audio (the other participants) on macOS 14.2 or newer and on Windows. On Linux, it records only the microphone, unless you select a loopback or monitor input device. If a recording does not contain the other participants, open **System info** in the plugin settings. It shows if the plugin can record system audio and, if not, why.

**Silence (optional).** whisper.cpp can write invented text during long silences. To prevent this, follow these steps:
1. Download the [Silero VAD model](https://huggingface.co/ggml-org/whisper-vad/resolve/main/ggml-silero-v5.1.2.bin) to the folder of the speech model.
2. Make sure that `whisper-cli --help` shows `--vad`. If it does not, install a newer whisper.cpp.
3. Set **Extra arguments** to `--vad --vad-model <absolute path to ggml-silero-v5.1.2.bin>`.

**Language.** The default transcription language is English (**Settings > Advanced Audio Recorder > Transcription > Language** = `en`). Do not use `auto` with the local engine. whisper.cpp detects the language once, from the first 30 seconds, and uses it for the full transcript. Thus it can translate accented English into a different language by mistake. For a meeting in a different language, open the recording and run **Transcribe audio**. In the dialog, set the language for that run, for example `nl`.

### Use
1. Press Cmd+N and select **Meeting** (see [New notes](#new-notes)).
2. Put the cursor where the recording must go.
3. Join the call and ask all participants for consent to record. If one participant says no, do not record.
4. Press the mic icon of the plugin, or run **Start/stop recording**.
5. When the call ends, press the mic icon again. The plugin inserts the audio embed and then the transcript into the note.
6. Add the attendees to the note and run `/ingest pending`.

**Limits**
- The transcript has no speaker labels. The file mixes the microphone and the call audio, and the local engine cannot identify the speakers.
- The recording also contains all other sounds that the computer plays during the call, for example notifications and videos.
- Start the recording with the meeting note open in editing view. The plugin writes the transcript to the note that contains the recording embed, even if you open a different note during the call.
- Without such a note, the plugin writes the transcript to a file next to the audio. Git ignores that file, and `/ingest` does not read it.

## Licence

The template's own files use the MIT licence (see [`LICENSE`](LICENSE)). The vendored plugins keep their upstream licences. Each plugin folder under `.obsidian/plugins/` holds a copy of its licence in `LICENSE`.

| Plugin | Upstream repo | Licence |
|---|---|---|
| Dataview | [blacksmithgu/obsidian-dataview](https://github.com/blacksmithgu/obsidian-dataview) | MIT |
| Excalidraw | [zsviczian/obsidian-excalidraw-plugin](https://github.com/zsviczian/obsidian-excalidraw-plugin) | AGPL-3.0 |
| Kanban | [community-archive/obsidian-kanban](https://github.com/community-archive/obsidian-kanban) | GPL-3.0 |
| Templater | [SilentVoid13/Templater](https://github.com/SilentVoid13/Templater) | AGPL-3.0 |
| Advanced Audio Recorder | [akhmialeuski/advanced-audio-recorder](https://github.com/akhmialeuski/advanced-audio-recorder) | MIT |
| Smart Connections | [brianpetro/obsidian-smart-connections](https://github.com/brianpetro/obsidian-smart-connections) | Smart Plugins License Agreement |
| Smart Lookup | [brianpetro/smart-lookup-obsidian](https://github.com/brianpetro/smart-lookup-obsidian) | Smart Plugins License Agreement |

The Smart Plugins licence allows private use, internal use within one organization and client-specific work. It forbids one use only: a general-purpose product for Obsidian-like apps that competes with the licensor's commercial offering.

> [!NOTE]
> **Smart Connections and Smart Lookup in forks.** Clause 2 of their licence restricts one use. The plugins must not be a substantial part of a general-purpose product for Obsidian, or a similar app, that competes with a commercial offering of the licensor. This template includes the two plugins as optional extras. If your fork makes them a core feature, or if you sell the template, read clause 2 in `.obsidian/plugins/smart-connections/LICENSE` first. This note is not legal advice.
