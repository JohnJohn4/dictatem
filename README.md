# dictatem

<sub>Dictatem — free from [Matavex](https://matavex.com)</sub>

**Local, offline voice dictation for Windows & macOS.** Press a hotkey, speak,
and your words are typed into whatever you're writing in. It all happens on
your own computer: no cloud, no account, nothing leaves your machine.

<p align="center">
  <img src="docs/images/pill-dictation.gif" width="224"
       alt="The Dictatem pill: white bars follow your voice while you speak, then turn amber while your words are transcribed">
</p>

**Install → [Windows](#windows) · [macOS](#macos)** ·
[Your first dictation](#your-first-dictation) ·
[What the pill tells you](#what-the-pill-tells-you)

---

## Install

One command, copied and pasted. It sets up everything Dictatem needs (pinned to
the **v0.8.5** release) and starts it. The Dictatem icon appears in your tray
or menu bar a few seconds later. No admin rights or `sudo` needed.

### Windows

For **Windows 11** with about 8 GB of memory, on an **x64** (Intel or AMD) or
an **ARM** (Snapdragon) PC. Open **PowerShell** and run:

```powershell
Set-ExecutionPolicy -Scope Process Bypass -Force; irm https://raw.githubusercontent.com/JohnJohn4/dictatem/v0.8.5/install.ps1 | iex
```

The same command works for both kinds of PC:

- **x64:** if you have an NVIDIA graphics card, Dictatem uses it (faster, and a
  larger, more accurate model). Otherwise it runs on the processor.
- **ARM:** detected automatically. Dictatem runs under Windows' built-in x64
  emulation ([why](docs/adr/0017-windows-on-arm-installs-under-x64-emulation.md)).

<details>
<summary>What does that command do?</summary>

It installs [`uv`](https://docs.astral.sh/uv/) if needed, then Dictatem, and
picks the CUDA or CPU-lean dependency set for your hardware. The leading
`Set-ExecutionPolicy` clears a restrictive execution policy **for this window
only** (no admin, reverts when you close the terminal). The installer also adds
`dictatem` to your user `PATH` and a **Dictatem** entry to the Start menu.
Prefer to read the script first? Open
[the URL](https://raw.githubusercontent.com/JohnJohn4/dictatem/v0.8.5/install.ps1)
and run it once you're satisfied.
</details>

### macOS

For **macOS 12 or later**, on Apple Silicon or Intel. Open **Terminal** and run:

```sh
curl -fsSL https://raw.githubusercontent.com/JohnJohn4/dictatem/v0.8.5/install.sh | sh
```

This generates `~/Applications/Dictatem.app` and starts Dictatem in the menu bar
via a per-user LaunchAgent (which also auto-starts it at login). The installer
waits until the menu-bar icon is up — the first launch can take up to a minute.
**Setup isn't finished yet at that point:** Dictatem then asks for the two macOS
permissions it needs — **Accessibility** (to paste text) and **Input Monitoring**
(to hear the hotkey). Turn each on in System Settings, then choose **Restart**
from the menu-bar menu; the hotkey and paste work only after that restart.
**Microphone** is prompted on your first dictation. If a permission is still
missing later, Dictatem tells you when the hotkey or a paste is blocked rather
than failing silently. See
[Troubleshooting](#troubleshooting) below for the macOS details that trip people up.

Apple-Silicon Macs on macOS 14+ can also use the faster Apple GPU engine (beta,
opt-in): see [macOS: model tiers and the Apple GPU engine](#macos-model-tiers-and-the-apple-gpu-engine).

> **macOS support is new.** The core flow is validated on Apple Silicon, but a
> few secondary flows are still being confirmed on-device
> ([#94](https://github.com/JohnJohn4/dictatem/issues/94),
> [#93](https://github.com/JohnJohn4/dictatem/issues/93)). Please file anything you hit.

Hacking on Dictatem instead of just running it? See [`docs/development.md`](docs/development.md).

---

## Your first dictation

1. Click into anything you can type in: an email, a chat, a document.
2. **Hold** **Win+Alt** (on a Mac, **⌥⌘** Option+Command), say a sentence, and
   let go.
3. Your words appear where you were typing.

The very first one takes a little longer while the speech model gets ready;
after that it's quick. The **How to use Dictatem** guide opens by itself on
first run, and you can reopen it from the tray menu any time.

Want to talk for longer? **Tap** the hotkey instead of holding it, speak
hands-free, and tap again to finish. **Esc** cancels.

---

## What the pill tells you

While you dictate, a small pill sits in the corner of your screen. Its colour
says what Dictatem is doing. It's information only: you never need to click it.

| The pill | What it means |
|---|---|
| <img src="docs/images/pill-listening.png" width="200" alt="White bars"> | **Listening.** The bars follow your voice. |
| <img src="docs/images/pill-transcribing.png" width="200" alt="Amber wave"> | **Transcribing.** Turning your speech into text. |
| <img src="docs/images/pill-loading-model.png" width="200" alt="Loading Dict. Model…"> | **Loading the model.** Your dictation is pasted automatically once it's ready. |
| <img src="docs/images/pill-downloading-model.png" width="200" alt="Downloading model…"> | **Downloading the model.** Happens once, on first use. |
| <img src="docs/images/pill-still-working.png" width="200" alt="Still working — Esc cancels"> | **Still working.** You pressed the hotkey before the last dictation finished. |
| <img src="docs/images/pill-held.png" width="200" alt="Saved — say paste"> | **Saved, not pasted.** Dictatem kept your text instead of typing it into the wrong place (say, you switched windows while talking). Click where it belongs and say **"paste"**. |
| <img src="docs/images/pill-trigger-word.png" width="200" alt="Purple wave"> | **Running a [Trigger Word](#trigger-words)**, such as *polish*. |
| <img src="docs/images/pill-say-again.png" width="200" alt="Sky-blue bars"> | **Say again.** That sounded close to a trigger word, but Dictatem wasn't sure, so nothing was pasted. |
| <img src="docs/images/pill-error.png" width="200" alt="Coral bars"> | **Didn't catch that.** Nothing to paste. |

These images are rendered from the app's real pill by
[`scripts/gen_pill_images.py`](scripts/gen_pill_images.py).

---

## Using dictatem

The daemon lives in your system tray (Windows) / menu bar (macOS). Recording is
driven entirely by a global hotkey — **Win+Alt** on Windows, **Option+Command
(⌥⌘)** on macOS (both are the same configurable combo).

| Action | Gesture |
|---|---|
| **Push-to-talk** | **Hold** the hotkey, speak, release |
| **Toggle record** | **Tap** the hotkey to start; tap again (or pause) to stop |
| **Cancel** | Press **Esc** |

A tap starts hands-free recording that auto-stops **and transcribes** after a
stretch of silence (a long pause finishes your dictation rather than discarding
it); a hold records only while held. Transcribed text is pasted into the focused
window automatically. Press **Esc** to cancel without transcribing. While
recording, a small **pill** appears in the corner of the active screen with a
live waveform ([what its colours mean](#what-the-pill-tells-you)).

**Dictation is never lost.** If text lands nowhere (no window focused, or focus
drifted mid-dictation), Dictatem holds it — focus where it should go and say
**"paste"**, or use **Copy last dictation** in the tray menu.

### Trigger Words

*Optional — rewrite the last paste by voice.* Right after a dictation is pasted,
say a single **trigger word** to rewrite that text in place with a local LLM — no
typing, no cloud.

```mermaid
flowchart LR
    D["Dictate normally"] --> P["Text pasted"]
    P --> W["Say a trigger word<br/>(“polish”, “summarize”)"]
    W --> R["Local LLM rewrites<br/>the paste in place"]
```

Two triggers ship by default — **`polish`** (clean up filler and false starts)
and **`summarize`** (condense to notes). This feature is **off until you set up
[Ollama](#trigger-words-setup-ollama)** yourself. Add your own triggers by
dropping a markdown prompt file into `~/.dictatem/prompts/`.

Trigger words tolerate small mishearings when said on their own: a quick
"paste" heard as "haste", or "polish" heard as "palish", still fires. Anything
longer than a few words (or a couple of seconds of speech) is always pasted as
dictation, and dictated text itself is never altered.

If a short word only sounds *close to* a trigger word and Dictatem isn't sure,
the pill flashes a distinct sky-blue **"say again"** colour and **nothing is
pasted** — your last dictation is kept, so just say the trigger word again. If a
real one-word dictation (say, "Summer.") trips it, dictate it inside a longer
phrase. To match trigger words exactly only, add this to `config.toml`:

```toml
[trigger_words]
fuzzy_matching = false
```

If your voice consistently produces the same mishearing of **"paste"**, map it
straight to the built-in `paste` action with `paste_aliases`. They work like
"paste" itself: with Trigger Words (Ollama) off, with no recent paste, and with
the same mishearing tolerance. A `paste` alias wins over a prompt file with the
same alias (Dictatem logs a warning at startup). Your `paste` aliases are listed
in **How to use Dictatem…**.

```toml
[trigger_words]
paste_aliases = ["haste", "taste"]
```

#### Choosing trigger words

Words with more than one syllable that sound different from each other and from
everyday speech work best: `summarize` beats `sum`. Bare "paste" is short and
easily misheard ("haste", "taste"), which is why `paste_aliases` exists. Aliases
under five letters only fire when heard exactly.

At startup Dictatem checks all your trigger words (prompt files, `paste` and your
`paste_aliases`) and writes to `daemon.log`:

- a **warning** when two words of different actions sound alike (e.g. a
  `palace` prompt next to `polish`): a misheard one may run the other;
- a **note** when a word is too short for mishearing tolerance.

To rename a trigger word, edit the `aliases: [...]` line of its prompt file in
`~/.dictatem/prompts/` (or your `paste_aliases` list) and restart Dictatem.

### Tray / menu-bar menu

Right-click the icon for: **Copy last dictation**, **Unload model** (frees its
GPU/RAM now, e.g. before other AI work), **Microphone** (Windows: pick System
default or any connected input; saved to `[audio] device`), **Open config
file…**, **How to use Dictatem…** (a live in-app guide), **Check for
updates…**, **Show Log**, **Restart**, **Quit**. **Start/Stop recording** appear
only when no global hotkey is available.

**Quit it and want it back?** On Windows, search **Dictatem** in the Start
menu (or Win+R → `dictatem`). With **Start at login** on, it also starts again
at your next sign-in.

On Windows, left- or right-click the icon. Tip: if it's hidden behind the `^`
arrow, pin it next to the clock via **Settings → Personalization → Taskbar →
Other system tray icons → Dictatem**.

**Choosing a microphone** works differently per platform:

- **Windows** — use the tray's **Microphone** menu. A microphone plugged in
  while Dictatem runs is picked up from the next dictation. If the chosen
  microphone is unplugged, Dictatem uses the system default (ticked in the
  menu) and switches back automatically when it's plugged in again; choose
  **System default** to forget it.
- **macOS** — there is no Microphone menu. Dictatem records from the input
  chosen in **System Settings → Sound → Input**, so switch microphones there.
  An `[audio] device` setting is ignored on macOS (Dictatem logs a warning to
  `daemon.log` saying so).

---

## Features

- **Global hotkey** — activate from any window; push-to-talk or hands-free toggle.
- **On-device transcription** — Faster-Whisper, GPU-accelerated on NVIDIA and, via mlx-whisper, on Apple-Silicon Macs (macOS 14+); CPU elsewhere.
- **Offline after setup** — the model downloads once on first run; every dictation after that needs no network.
- **Smart paste** — saves and restores your clipboard and window focus around each paste, and never clutters clipboard history. On Windows the whole clipboard survives a dictation — screenshots, files copied in Explorer, rich text and HTML — except very large contents (over 64 MB), where only the text is kept. (On macOS only clipboard **text** is preserved yet; images and copied files are not.)
- **Trigger Words** — rewrite the last paste in place via a local Ollama model.
- **Custom vocabulary & replacements** — bias recognition toward your jargon, and rewrite words deterministically (see [Customising](#customising)).
- **Overlay pill** — corner indicator with a live waveform; encodes recording phase by colour.
- **Theme-adaptive tray icon** — stays visible on light or dark taskbars.
- **Discoverable config** — one hand-edited TOML file, no settings UI.

---

## Privacy

Your voice and your words never leave your machine. Dictatem has **no telemetry**,
no accounts, and no background listener — audio is transcribed in memory and is
**never written to disk**. Here is the *complete* list of times Dictatem touches
the network:

- **One-time model download** — the Faster-Whisper weights are fetched from
  Hugging Face at setup / on your first dictation. After that, transcription is
  fully offline.
- **Manual update check** — only when you click **Check for updates…**
  in the tray; it asks `api.github.com` for the latest release number and sends
  nothing else. There is no automatic/background check.
- **Install & upgrade** — the install one-liner fetches `uv`/CPython, Dictatem,
  and its dependencies from `astral.sh`, PyPI, and `github.com`.
- **Trigger Words** — firing a [Trigger Word](#trigger-words) sends the text
  being rewritten to `[transform].base_url`, which is your **local** Ollama
  (`http://localhost:11434`) by default. Keep it local: if you point `base_url`
  at a remote host, your text goes there.

No audio or transcript is ever transmitted, and the log file
(`%APPDATA%\Dictatem\logs\daemon.log` on Windows,
`~/Library/Logs/Dictatem/daemon.log` on macOS) records **only character counts**,
never the dictated text itself.

> **macOS clipboard caveat.** The clipboard-history exclusion markers that keep a
> dictation out of your clipboard manager are Windows-only. On macOS the
> dictation transiently sits on the pasteboard (~1.5 s) before the original
> clipboard is restored, so a clipboard-history app could capture it in that
> window.

---

## Configuration

On first launch a default `config.toml` is written to `~/.dictatem/` — open it
any time with **Open config file…** in the tray menu. There is no settings UI
([by design](docs/adr/0022-no-settings-ui-config-is-a-discoverable-file.md)); the
keys are documented here rather than in the file. The knobs you're most likely
to touch:

```toml
[hotkey]
modifiers = ["win", "alt"]      # the combo; supported: win/meta, alt, ctrl, shift,
                                #   and mouse4 / mouse5 / middle
tap_threshold_ms = 200          # below this = toggle tap; above = push-to-talk hold

[model]
name = "large-v3-turbo"         # auto-picked from your hardware on first run
device = "cuda"                 # cuda, cpu, or mlx (Apple GPU; see macOS below)
idle_unload_minutes = 30        # free the model's memory after this much idle time
# language = "zh"               # unset = English; a Whisper code pins it; "auto" detects
# languages = ["en", "zh"]      # Preferred Languages: detect only among these

[behaviour]
silence_timeout_s = 60          # auto-stop a toggle recording after this much silence

[paste]
ensure_final_period = true      # end a dictation that stops on a word with "." (false = off)

[startup]
autostart = true
preload_model = false           # load at startup vs. when you first arm a dictation
prewarm_engine = true           # Windows: pre-load engine DLLs in the background at launch (no model)
resident_engine = "auto"        # keep the engine (not the model) loaded where antivirus scanning is slow

[transform]
enabled = true                  # master switch for Trigger Words
model_name = "gemma4:e2b"       # Ollama model tag; must match `ollama list`

[trigger_words]                 # shown commented-out in the first-run file
fuzzy_matching = true           # false = trigger words must be heard exactly
paste_aliases = []              # extra words that mean `paste`, e.g. ["haste"]
```

`[audio].sample_rate` is fixed at `16000` (the transcriber needs 16 kHz). Any
other value is reported and ignored.

**Config problems are reported, and Dictatem never changes your file.** Every
value is checked against its type. A whole number is fine for a decimal setting
like `silence_timeout_s`, but `true` is not a number. A wrong or invalid value
falls back to that key's default. If `config.toml` has a syntax error, this
session runs on the defaults Dictatem would pick for your hardware on first run.
Either way you get one tray notification at startup that says what was wrong,
and the full detail goes to the log. While the file has a problem, the **Start
at login** toggle applies for that session only and is not saved. Unknown keys
are ignored quietly; they show up only in the log. Fix the file with **Open
config file…**, then use **Restart**.

### Language

<details>
<summary>English by default; how to pick or detect other languages</summary>

**Dictatem transcribes in English unless you tell it otherwise.** (Earlier
builds guessed the language on every clip, and a one-word clip like "Summer."
could come out in French or Greek.) Under `[model]`:

| Setting | What happens |
|---|---|
| no `language` key (default) | English, no detection. |
| `language = "zh"` | Always that language. Use a [Whisper language code](https://github.com/openai/whisper/blob/main/whisper/tokenizer.py) (`en`, `zh`, `de`, `ja`, `yue`, …). |
| `language = "auto"` | Detect the language of each clip, across every language. |
| `languages = ["en", "zh"]` | Your **Preferred Languages**: detect, but choose only among these. Takes precedence over `language`. |

Detection is **sure or fall back**. A clip with less than about 1.5 s of speech
is never detected, and a detection that is less than 60% sure (counted only
among your Preferred Languages, if set) isn't trusted. Either way the clip uses
the fallback: the last language confidently detected this session (if it's
allowed), else the first of your Preferred Languages, else (for `"auto"`) your
Windows or macOS display language, else English. So for one-word clips and
short Trigger Words, put the language you use most first in `languages`. An
unknown code is reported at startup like any other config problem and the
default is used. The log records each clip's chosen language and why (the code
only, never the text).
</details>

### Model loading & memory

<details>
<summary>When the model loads and unloads, and the Windows engine warm-up</summary>

Dictatem doesn't hold the model in memory at startup. The load **starts the
instant you arm a dictation**, so it overlaps the seconds you spend talking — a
short utterance hides it entirely. If you stop before it finishes, the pill shows
a **"Loading…"** caption and transcribes automatically once ready (no need to
press the hotkey again). After `[model].idle_unload_minutes` of inactivity the
model **unloads** to free its memory (~3 GB of VRAM on a GPU) and reloads on your
next dictation.

Want an instant first response instead? Set `preload_model = true` under
`[startup]` or raise `idle_unload_minutes`.

On Windows, the installer prepares the transcription engine before it first
starts Dictatem, and a second after each launch Dictatem repeats this in a
short-lived, low-priority background process (no model, no GPU memory; seconds
when already warm). On machines with endpoint antivirus that scans each new DLL, this moves
a one-off delay of up to a minute or more from your first dictation into the
background. Turn it off with `prewarm_engine = false` under `[startup]`.

If that preparation is slow, which means security software re-checks the
engine's files, Dictatem also keeps the engine (not the model, and no GPU
memory) loaded while it runs. Those checks expire after a while, and this stops
the first dictation after a break from paying for them again. It costs a few
hundred MB of RAM on those machines only. Control it with `resident_engine =
"auto" | "on" | "off"` under `[startup]`.
</details>

### macOS: model tiers and the Apple GPU engine

<details>
<summary>Which model your Mac gets, opting into the Apple GPU, and pinning back to the CPU</summary>

On first run Dictatem picks a transcription tier for your Mac
([ADR-0013](docs/adr/0013-macos-transcription-engine.md)):

| Your Mac | Tier | Engine and model |
|---|---|---|
| Apple Silicon, macOS 14+, **12 GB or more** memory | `Apple-GPU` | Apple GPU (MLX), `large-v3-turbo` |
| Apple Silicon, macOS 14+, under 12 GB (or memory unreadable) | `Apple-GPU-low` | Apple GPU (MLX), `small` |
| Apple Silicon without the GPU engine (macOS 12/13, or opted out) | `Apple-Silicon` | CPU, `small` |
| Intel | `CPU` | CPU, `base` |

The memory split exists because the Apple GPU shares memory with everything
else, including the local Transform (Ollama) model. On an 8 GB Mac the smaller
`small` model leaves room for both. The first run downloads the chosen model
(about 1.6 GB for `large-v3-turbo`) so your first dictation works offline, and
`daemon.log` records the tier, model and detected memory. The choice is written
into `~/.dictatem/config.toml` once and never re-made, so an existing config
keeps whatever it already says.

**Apple GPU engine (beta, opt-in).** On **Apple Silicon with macOS 14 or
later** you can also install the Apple GPU (MLX) transcription engine, which is
much faster for the larger models and adds about **230 MB** to the download
(torch, mlx, mlx-metal and friends). It is opt-in while it is being tested on
real Macs: run the one-liner with `DICTATEM_APPLE_GPU=1` in front of `sh`
(`… | DICTATEM_APPLE_GPU=1 sh`). Intel Macs and macOS 12/13 can't use it (its
wheels need macOS 14+ on Apple Silicon) and always get the CPU set. The
installer prints which engine set it chose. Re-running the installer later adds
the engine without touching your config. Once installed, the engine stays
through updates (including **Check for updates…**), with or without the
variable; to remove it, re-run the one-liner with `DICTATEM_APPLE_GPU=0`.

**Existing installs: opting into the Apple GPU.** A config written before the GPU
engine arrived stays on the CPU. With the engine installed (re-run the
installer), switch to the Apple GPU by setting these three lines under `[model]`
in `~/.dictatem/config.toml`, then choose **Restart** from the menu-bar menu:

```toml
[model]
name = "large-v3-turbo"         # or "small" on an 8 GB Mac, or an mlx-community repo id
device = "mlx"
compute_type = "float16"
```

In this case the first dictation fetches the MLX model; after that it loads from
the cache with no network.

**Pinning back to the CPU.** To run on the CPU instead (on a new install that
picked an Apple-GPU tier, or after opting in), set these under `[model]` and
Restart:

```toml
[model]
name = "small"
device = "cpu"
compute_type = "int8"
```

Your config is authoritative, so Dictatem keeps it that way. If the GPU engine
isn't usable on the machine (Intel Mac, macOS 12/13, the engine not installed,
or a config copied to Windows), Dictatem runs on CPU for that session, shows one notification saying
why, and leaves your config as it is. **Vocabulary caveat:** the GPU engine has
no `hotwords` support, so your `vocabulary.md` terms are fed through
`initial_prompt` instead. They still bias recognition, but more weakly than on
the CPU engine.
</details>

### Customising

Alongside `config.toml`, Dictatem reads a few optional files in `~/.dictatem/`:

| File | What it does |
|---|---|
| `vocabulary.md` | Terms (names, jargon, acronyms) that bias transcription toward your spellings — one per line. |
| `replacements.md` | Deterministic `source => target` rewrites applied to every dictation. An empty target deletes the word (drop `um`/`uh`). Opt-in — ships with only commented examples. |
| `prompts/*.md` | One [Trigger Word](#trigger-words) per file: YAML frontmatter declares its aliases, the body is the prompt sent to the LLM. |

---

<a id="ollama--transform-setup"></a>

## Trigger Words setup (Ollama)

Trigger Words run a local [Ollama](https://ollama.com) model. Dictatem talks to a
running Ollama but never installs, starts, or pulls models for you
([ADR-0008](docs/adr/0008-dictatem-does-not-manage-ollama-lifecycle.md)). Three
one-time steps:

1. **Install Ollama** — from [ollama.com](https://ollama.com).
2. **Start the server** — `ollama serve` (the desktop app does this for you). It
   listens on `http://localhost:11434`, matching `[transform].base_url`.
3. **Pull the model** — `ollama pull gemma4:e2b` (or whatever you set in
   `[transform].model_name`). Confirm with `ollama list`.

Until all three are done, firing a trigger leaves your document untouched and the
overlay flashes a message telling you which step is missing.

---

## Updating

- **Windows** — right-click the tray icon → **Check for updates…**. Dictatem
  compares against the latest GitHub release and, if newer, asks before
  re-running the installer for you (safe while running — it stops the old daemon
  first).
- **macOS** — click the menu-bar icon → **Check for updates…**. If a newer
  release exists, Dictatem shows its version and the matching install command —
  click **Copy Update Command**, paste it into **Terminal**, and press Return.
  Dictatem never runs the update itself on macOS. The command is just the
  [install one-liner](#macos) at the newer tag: it stops the old daemon,
  refreshes the tool, the `.app`, and the start-at-login entry, and restarts
  Dictatem; your config and permission grants carry over, and so does the Apple
  GPU engine if you installed it (no `DICTATEM_APPLE_GPU=1` needed). *(A
  one-click in-app update on macOS is a planned follow-up to
  [#193](https://github.com/JohnJohn4/dictatem/issues/193).)*

You can also update either platform by re-running the one-liner with a newer
version tag in the URL — see the [latest release](https://github.com/JohnJohn4/dictatem/releases/latest).

## Uninstalling

Dictatem owns its start-at-login entry, so removing it cleanly is two steps (a
bare `uv tool uninstall` would orphan that entry and hit a file lock):

```powershell
dictatem --uninstall        # removes the autostart entry and Start-menu shortcut, stops the daemon
uv tool uninstall dictatem  # removes the tool
```

The same two steps apply on macOS (in Terminal) — step 1 also removes
`~/Applications/Dictatem.app` and its LaunchAgent. Your config under
`~/.dictatem` is left untouched.

---

## Known issues

- **Trigger Words in Windows 11 Notepad.** Replacing text with a Trigger Word
  (e.g. *polish*) can come out garbled in the built-in Windows 11 Notepad,
  which mishandles typed-in keystrokes. Regular dictation works there, and
  Trigger Words work in other editors and browsers (Notepad++, Chrome, …).
  Tracked in [#278](https://github.com/JohnJohn4/dictatem/issues/278).
- **macOS is in beta.** It works on Apple Silicon, but expect rough edges: the
  permission prompts name `python3.12` rather than Dictatem until signed builds
  ship ([#91](https://github.com/JohnJohn4/dictatem/issues/91)).

## Troubleshooting

<details>
<summary><strong>The pill flashed blue and nothing was pasted</strong></summary>

That's the **"say again"** flash: what you said sounded close to a trigger word
(e.g. "haste" for **paste**), but Dictatem wasn't sure enough to run it, so it
pasted nothing rather than typing the wrong word. Your last dictation is
untouched — say the trigger word again, clearly. If you meant to dictate a single
word that sounds like a trigger word, say it inside a longer phrase.
</details>

<details>
<summary><strong>Installing on a work computer (the install is blocked or fails to download)</strong></summary>

Company computers often have security software, a web filter or a proxy that
blocks downloads from sites it doesn't know. You'll see a pop-up from the security
app, or the install stops with an error such as `Failed to fetch …
files.pythonhosted.org …` or `Socket is not connected`. That's your company's
security doing its job, not a Dictatem fault. **Don't try to get around it**: ask
your IT team to allow these sites, then run the install again.

- `github.com`, `*.githubusercontent.com`, `codeload.github.com`: the installer and Dictatem itself
- `astral.sh`: the `uv` installer (it downloads `uv` and Python from GitHub)
- `pypi.org`, `files.pythonhosted.org`: the Python packages Dictatem uses
- `huggingface.co`, `*.hf.co`: the speech model, downloaded once on first use

If your company uses a proxy, IT can tell you its address. Set it before running
the install, and add `UV_NATIVE_TLS=1` so `uv` trusts your company's certificates:

- **macOS:** `export HTTPS_PROXY=http://proxy.example:8080 UV_NATIVE_TLS=1`
- **Windows (PowerShell):** `$env:HTTPS_PROXY='http://proxy.example:8080'; $env:UV_NATIVE_TLS='1'`

After the install, Dictatem works offline: dictation needs no internet.
**Check for updates…** needs `github.com` again.
</details>

<details>
<summary><strong>The tray icon takes a few seconds to appear (or the first dictation lags)</strong></summary>

Expected on first launch, especially on managed / work machines: Windows or your
antivirus/EDR scans the freshly installed executable (and, on a GPU install, the
CUDA DLLs) once. It settles after the first run — it's the security software, not
a Dictatem fault.
</details>

<details>
<summary><strong>Forcing CPU or GPU on Windows</strong></summary>

The installer auto-detects an NVIDIA GPU. To override the **dependency set**, set
`DICTATEM_GPU` before running: `$env:DICTATEM_GPU='cpu'` (lean) or
`$env:DICTATEM_GPU='gpu'` (CUDA). This only chooses which libraries install, not
the runtime device — on a machine with an NVIDIA GPU the daemon still transcribes
on the GPU by default. Only force `cpu` on a genuinely GPU-less machine, or also
set `device = "cpu"` in your config. If you forced the set, set `DICTATEM_GPU`
again before a manual re-install (the tray update re-detects instead).
</details>

<details>
<summary><strong>macOS notes: permissions &amp; launch</strong></summary>

- **Let launchd run it.** Don't start Dictatem from Spotlight or by opening
  `Dictatem.app` (macOS then suppresses the menu-bar icon), and don't run
  `dictatem` from a bare terminal (macOS would attribute the permission grants to
  your *terminal app*, and the hotkey/paste would silently fail). To restart it:
  choose **Restart** from the menu-bar menu (it relaunches through launchd), or run
  `launchctl kickstart -k gui/$(id -u)/com.dictatem.daemon`.
- **Grant `python3.12`, not "Dictatem".** Because the daemon runs as the
  uv-managed CPython, the System Settings privacy panes list the entry as
  **`python3.12`** — grant that. A signed, "Dictatem"-labelled bundle is planned
  ([#91](https://github.com/JohnJohn4/dictatem/issues/91)).
- **Before the grants are in,** the daemon still runs — record from the menu.
- **Clipboard-history exclusion is Windows-only.** On macOS a dictation
  transiently sits on the pasteboard (~1.5 s) before your original clipboard is
  restored, so a clipboard-history app could capture it — see
  [Privacy](#privacy).
- **Updating is copy-and-paste** — **Check for updates…** finds a newer release
  and gives you the install command to run in Terminal; it never updates itself
  on macOS (see [Updating](#updating)).
</details>

<details>
<summary><strong>Trigger Words don't fire</strong></summary>

Dictatem diagnoses this from Ollama's network response and flashes the cause:

| What's wrong | Fix |
|---|---|
| Ollama unreachable at `base_url` | Make sure it's running (`ollama serve`) and the URL matches `[transform].base_url`. |
| Server running but model not pulled | `ollama pull <model>` (confirm with `ollama list`). |
| HTTP 500 — `llama-server` crashed | See *Multi-GPU HTTP 500* below. |

A Trigger Fire also only runs if the focused window is still the one you pasted
into and the paste is younger than `[transform].last_paste_ttl_s` (default 5 min).
Switching windows or waiting too long discards the trigger silently.

If the wrong trigger runs, check `daemon.log` for a startup warning that two
trigger words sound alike, and rename one (see
[Choosing trigger words](#choosing-trigger-words)).
</details>

<details>
<summary><strong>Multi-GPU HTTP 500 (<code>llama-server</code> crash)</strong></summary>

On a PC with **both an NVIDIA and an AMD GPU**, Ollama can crash `llama-server`
trying to initialise the AMD compute path. Force it onto CUDA:

```powershell
setx OLLAMA_LLM_LIBRARY "cuda"
setx OLLAMA_IGPU_ENABLE "0"
setx CUDA_VISIBLE_DEVICES "0"
setx OLLAMA_VULKAN "false"
```

Then **fully restart Ollama** (`setx` only affects newly started processes — quit
the tray app, confirm it's gone in Task Manager) and re-test with
`ollama run <model> --verbose`. Dictatem never sets these for you
([ADR-0008](docs/adr/0008-dictatem-does-not-manage-ollama-lifecycle.md)).
</details>

<details>
<summary><strong>Ollama on Windows: native vs WSL</strong></summary>

On a single-GPU machine where VRAM is tight, the **native Windows** Ollama build
beats running it in WSL: WSL's GPU-paravirtualization layer adds ~2 GB of VRAM
overhead (which can push the model to spill to CPU when Whisper is also loaded),
and native reads the model straight off NVMe (~5–10 s cold load vs ~50 s through
WSL's virtual disk). It serves on the same `http://localhost:11434`, so no
Dictatem config change is needed — install the Windows build, stop the WSL one,
and re-pull the model natively.
</details>

<details>
<summary><strong>Something else / verifying the install</strong></summary>

To confirm every dependency is wired up correctly (and check whether CUDA is
active), see the dependency-probe and end-to-end test in
[`docs/development.md`](docs/development.md#verify-the-setup).
</details>

---

## License

MIT
