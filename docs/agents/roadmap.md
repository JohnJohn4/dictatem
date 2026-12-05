# Architectural Roadmap & Session Protocol

This document is the **ground truth** for agents working the Dictatem backlog. It
exists so any fresh agent can open a session, read one block, and know exactly
*where it is, what to do, when it's done, and how to hand off* — without
re-deriving the whole plan.

**How to use it**
1. Read **▶ Current Session Prompt** below — it tells you which session to run and
   why it matters in the bigger picture.
2. Read **Working principles** and your session's row in **The roadmap**.
3. Do the work. Honour the **Definition of Done**.
4. Before you stop, run the **Handoff protocol**: update the ledger, rewrite the
   Current Session Prompt for the next agent, and flag/export any manual QA.

The backlog itself lives in GitHub Issues (`JohnJohn4/dictatem`). This doc
*orchestrates* those issues; it does not replace them. Issue bodies + the
named ADR remain the per-feature spec.

---

## ▶ Current Session Prompt

> _The closing agent of each session rewrites this block using the template in
> the Handoff protocol. It is the first thing the next agent reads._

**Next up: Session DQ — Dictation quality: #332, #333, #334 (one issue per session).**

The owner's 2026-12-05 log deep-dive (v0.8.3, Windows, a close-talk lapel mic on
the PC jack) found three independent defects; see the 2026-12-05 ledger entry.
**#332** (bug, do first; it's the one hurting most): the Silence Timeout averages
RMS over the whole window against a fixed `0.01` floor, so quiet speech reads as
silence. Faster-whisper's VAD saw speech through every "silent" window. Make the
idle decision speech-aware (VAD on the tail, frame-based fallback).
**#333**: append a full stop to regular dictation that ends in a letter or digit.
**#334**: stop Whisper repetition hallucinations ("yeah yeah yeah") with decoder
settings plus a pure tail-repetition trimmer. The three are **independent**: run
them in any order or in parallel worktrees, one issue per session.

**Settled — do NOT reopen:** #333 is **on by default with a config opt-out** (owner
decision 2026-12-05); record it against ADR-0024 as the issue says. Logs stay
content-free (S-2 / #188): diagnostics are counts and levels only. Pure decision +
thin adapter, per the working principles. Release planning beyond this lives in
the wayfinder map **#313**. The older macOS gates (#95/#94/#93/#193/#91) are still
open but not linked from #313; reconcile them there when macOS work resumes.

Skills: `tdd`, `diagnose`, `code-review`. Your role: autonomous build; each issue
ends with a short **owner manual-QA** on Windows with the lapel mic (listed in the
issue's acceptance criteria). Give the owner the in-chat checklist, and leave the
issue open until they confirm.

---

## Working principles

These are durable. They override convenience; don't relitigate them mid-session.

- **The architecture seam: pure logic is unit-tested; Qt + native adapters are
  manual-QA.** Keep every new *decision* (classifiers, parsers, reconcile/marker
  gates, no-target decisions, permission mappers) pure and tested. Keep the OS
  hook / tray / pill / install wiring thin. This split is *why* features are
  sliced into pure-core vs adapter issues — preserve it in new work.
- **Local-first.** No cloud anything, ever.
- **Thin uv-tool install; no settings UI.** Config is a hand-edited
  `~/.dictatem/config.toml` made *discoverable* (ADR-0022), never a config-editing
  window. `config.toml` is **never rewritten by the app** (ADR-0009); per-feature
  state uses sentinel markers, not config flags.
- **Windows-first for native hooks; macOS is a labelled follow-up.** Mac-only work
  carries `needs-real-mac-qa` and follows the Manual-QA handoff.
- **ADRs are the spec.** Read the ADR named in an issue before coding. Do **not**
  re-grill or reverse a settled ADR; if your work contradicts one, surface it
  (per `docs/agents/domain.md`) rather than silently overriding.
- **Use the glossary's vocabulary** (`CONTEXT.md`) in issue titles, tests, commits.
- **Branch per issue. Commit before spawning worktree agents** (worktrees branch
  from committed HEAD; uncommitted work gets recreated by parallel agents). Run
  `/code-review` before each PR. PRs target `main`.
- **Lead with a recommendation** when reporting options to the user.

## Roles

| | The agent (you) | The user (HITL) |
|---|---|---|
| **AFK sessions** | Implement end-to-end, write tests, run `/code-review`, open the PR | Review & merge the PR |
| **Grill / design sessions** | Ask, challenge, draft the ADR + spun-out issues | Make the calls; the decisions are theirs |
| **Manual-QA** | Prepare the build & checklist; QA yourself if you have the device; else **export a QA handoff** | Run the checklist on real Windows/Mac hardware, or kick off a fresh QA agent from the handoff |
| **Spend / accounts** | Lay out the trade-off | Owns the decision (e.g. Apple Developer $99/yr) |

The user is **not** expected to babysit AFK sessions. They *are* expected to:
make decisions in grill sessions, run (or delegate) manual QA, approve PRs, and
own anything that costs money or needs their identity.

## Session types

- **AFK** — autonomous code. Agent runs the whole loop; user reviews the PR. May
  still produce a *Manual-QA* tail (see below).
- **Grill / Design (HITL)** — interactive, code-free. Produces an **ADR** + a set
  of spun-out implementation issues. User makes the decisions. Uses the
  grill-session handoff.
- **Manual-QA** — needs a human on real hardware (Windows for hooks/tray/overlay,
  a Mac for the macOS track). The agent prepares; if the user can't QA now (or
  lacks the device), the agent **exports a QA handoff file** so a fresh agent can
  drive it later. **Never report manual-QA as passed without a human having run it.**

---

## The roadmap

Ordered so cheap / high-value / independent work comes first, dependencies are
respected, and each session is one coherent skill mode. Sizes: **S** ≈ part of a
session · **M** ≈ one focused session · **L** ≈ may span more than one.

| # | Session | Type | Size | Issues | Skills | Depends on |
|---|---|---|---|---|---|---|
| ~~**S1**~~ | ~~Triage & close-out~~ | AFK | S | ✅ #82 #83 #34 #51 — closed | `triage` | done 2026-06-11 |
| ~~**S2**~~ | ~~Pure-logic feature cores~~ | AFK | M | ✅ PR #133 (#118) · PR #134 (#125 #126) | `tdd`, `code-review` | done 2026-06-11 |
| **S3** | Docs & discoverability | AFK | S–M | #67 #127 #122 #123 | `run`/`verify`, `code-review` | — |
| **S4** | CI keystone + install hardening | AFK | M | #81 #90 ~~#92~~ | `code-review`, `diagnose` | done 2026-06-22 (#156/#157 merged) |
| ~~**S5**~~ | ~~Clutter-proof clipboard + last-dictation recovery~~ | AFK | M | ✅ PR #141 (#138) · #142 (#119) · #146 (#139) — merged | `tdd`, `run`/`verify`, `code-review` | done 2026-06-14; Win QA PASS |
| **S6** | Windows mouse hook | AFK | M | #120 | `run`/`verify`, `diagnose`, `code-review` | done 2026-06-22 (PR #159, QA PASS) |
| ~~**S7**~~ | ~~Cold-start latency **design**~~ | Grill | — | ✅ #101 → ADR-0025/0026; spun #161 #162 #163 #164 #165 (#96/#97 re-scoped) | `grill-with-docs` | done 2026-06-22 |
| **S8** | Cold-start latency **implementation** | AFK | M | #161 #162 #164 | `tdd`, `run`/`verify`, `code-review` | done 2026-06-22 (PRs #167/#168/#169 merged; Win QA PASS) |
| **S9** | Overlay & focus UX | AFK | M | #96 #97 #163 #171 | `run`/`verify`, `code-review` | done 2026-06-23 (PRs #173/#174/#175 merged; #96/#97/#163/#171 closed; Windows QA PASS; +#177 follow-up) |
| **S10** | macOS QA & polish | Manual-QA + AFK | L | #121 #95 #94 #93 | `verify`/`run`, `tdd`, `diagnose` | S2 (#118), S4 |
| **S11** | Signing decision | Grill | — | #91 | `grill-me` | user spend call |
| **DQ** | Dictation quality (silence, full stop, hallucinations) | AFK + owner QA | M each | #332 #333 #334 | `tdd`, `diagnose`, `code-review` | — (all independent) |
| **—** | Parked backlog | — | — | #72 #80 #129 #130 #131 | `prototype` (#130 spike) | fresh go-ahead |

**Critical path:** S1 → S2 (#118) → S6 / S10 (mouse hooks). **Slot S4 early** — it
is the CI verification surface that turns most macOS work into machine-checkable
work. **S7 (cold-start design) is done** — it unblocks **S8** (latency) and **S9**
(overlay & focus), which are independent of each other (run in either order or
parallel).

### Per-session detail

**S1 — Triage & close-out.** Close #82 and #83 (verified shipped). Audit #34 and
#51 slice-by-slice against their ADRs (0006/0007/0008/0009 and 0011–0018); post a
residual checklist on each; close fully-shipped slices, rescope the rest, and
spin out genuinely-untracked residual as focused issues. *DoD:* tracker reflects
only real remaining work; ledger + prompt updated. *No QA.*

**S2 — Pure-logic feature cores (TDD).** #118 mouse-button classifier core
(ADR-0020), #125 Replacements parser (ADR-0024), #126 custom Vocabulary →
faster-whisper hints (ADR-0024). All pure, fully unit-testable. Independent →
candidate for three parallel worktree agents (commit first). #118 unblocks
#120/#121. *DoD:* modules + tests green, pyright clean, PR per issue. *No QA.*

**S3 — Docs & discoverability.** #67 lazy-load/idle-unload docs (docs-only now),
#127 default Polish prompt + cleanup docs, #122 auto-open Usage Guide on first run
(sentinel marker, ADR-0021), #123 config discoverability (tray "Open config…" +
Guide section, ADR-0022). *QA:* light Windows eyeball of tray + first-run — flag
to user or export a QA handoff.

**S4 — CI keystone + install hardening.** #81 GitHub Actions matrix
(`macos-latest` + `windows-latest`, py3.11–3.13; ruff/pyright/pytest +
import-safety) — there is **no CI today**; this is the verification surface for
the whole macOS track. #90 pin a uv-managed CPython on Windows x64 + a test
asserting pinned versions appear in the matrix (pairs with #81). #92
cross-platform single-instance guard (`QLockFile`). *QA:* Windows boot smoke for
#92.

**S5 — Clutter-proof clipboard + last-dictation recovery.** Fully specced by the
**ADR-0023 amendment (2026-06-14)**. #138 clutter-proof clipboard write
(history/cloud exclusion markers on the win32 adapter's `set_text` + `restore`);
#119 Most-recent dictation buffer + tray "Copy last dictation"; #139 built-in
`paste` Trigger Word that re-pastes the buffer (blocked by #119). Keep the buffer
+ detection logic pure and tested; thin win32/tray wiring. **Do not re-grill** —
the no-target auto-dump (#124) and the paste-last hotkey (#128) were considered
and rejected (see ADR-0023; both closed). *QA:* Windows — Win+V stays clean, tray
copy, and "paste" recovery.

**S6 — Windows mouse hook.** #120 `WH_MOUSE_LL` adapter feeding the S2 classifier
(ADR-0020). *QA:* Windows — physically click mouse4/mouse5/middle.

**S7 — Cold-start latency design (grill). ✅ Done 2026-06-22.** #101 → **ADR-0025**
(load-on-arm + first-run model fetch) and **ADR-0026** (focus-drift detect-and-hold
+ overlay phase-by-colour). Spun #161 #162 #163 #164 (`ready-for-agent`) + #165
(parked cloud/BYO, `needs-triage`); re-scoped #96/#97 to ADR-0026; CONTEXT.md
updated. The **new docs issue #164** supersedes #67's framing (#67 stays closed).

**S8 — Cold-start latency implementation.** #161 load-on-arm (start the Whisper load
at record-start, overlapping speech; reuse `preload()`), #162 first-run model fetch
(download the tier model to disk on first run, best-effort, lazy-fallback — the
first dictation then works offline) + its honest signalling, #164 docs refresh
(README "Model loading & VRAM" + Usage Guide). Per **ADR-0025**. Keep lifecycle /
gating pure + tested; daemon/install/native wiring thin. *QA:* Windows **offline
first-dictation** (install online → disconnect → first dictation works) +
load-overlaps-speech eyeball.

**S9 — Overlay & focus UX.** #96 remove the dot → pill-colour phase, purely
informational (drop the Tap/Hold cue); #97 polite **detect-and-hold** (anchor
`target_id` at record-start for comparison only; changed target → hold in the
Most-recent buffer + quiet flash, no sound, never refocus); #163 make the pill never
steal activation. Per **ADR-0026**. **Plus #171** (folded in from S8 QA, not in
ADR-0026): a lone Alt-up on a Win+Alt chord release activates the app menu bar /
deactivates the caret — fix via a neutralizing keystroke on modifier release. *QA:*
Windows overlay + focus-drift + the #171 Win+Alt check.

**S10 — macOS QA & polish.** #121 macOS mouse hook (after #118), #95 first-run
onboarding (pure permission mapper is testable; dialog copy + re-prompt-on-use),
#94 finish the QA runbook, #93 diagnose intermittent paste-not-landing. CI (S4)
makes the pure parts machine-checkable; the rest is **real-Mac Manual-QA** — if no
Mac is available, export a QA handoff.

**S11 — Signing decision (grill).** #91 clean TCC identity — a **decision**, not a
ticket: pay for a Developer-ID + notarization pipeline vs. accept the `python3.12`
label (ADR-0014 amendment). Needs the user's spend call.

**Parked — do not build without a fresh go-ahead:** #129
auto-cleanup-every-dictation, #131 tracking issue, #72 PyPI publish, #80 native
Windows-ARM. #130 speech-helper is a **spike** — when picked up, use `prototype`
(ties to the speech-helper direction memory). (#128 paste-last hotkey was closed
as superseded by the ADR-0023 amendment / #139.)

---

## Definition of Done (every session)

Before you run the handoff, confirm:

- [ ] The session's issues are implemented to their acceptance criteria, or the
      grill produced its ADR + spun-out issues.
- [ ] Pure logic has unit tests; `pytest` + `pyright` + `ruff` are green.
- [ ] `/code-review` was run on the diff (for code sessions).
- [ ] Docs/ADRs/CONTEXT.md updated where the work changed behaviour or vocabulary.
- [ ] **Manual-QA is either done by a human, or exported as a QA handoff** — and
      never silently skipped or claimed-passed.
- [ ] **Session Ledger** appended; **Current Session Prompt** rewritten for the
      next agent.
- [ ] Branch/PR conventions followed (branch per issue, PR to `main`).

---

## Handoff protocol

### Generic (end of every session)

1. Append a **Session Ledger** entry (template below): what shipped, PRs, issues
   closed/opened, follow-ups, and any QA still owed.
2. Rewrite **▶ Current Session Prompt** using the template below so the next agent
   has context + their starting point.
3. Commit the doc change. Report to the user: what landed, any PRs to review, and
   **any manual QA they (or a QA agent) need to run**.

### Grill / design-session handoff

A grill session's output is *decisions*, not a PR. It is done when:

- The **ADR** is written in `docs/adr/` (next free number) and records the
  decision, the considered-and-rejected options, and the consequences — in the
  house style (see existing ADRs).
- **CONTEXT.md** terms are added/updated for any new vocabulary the decision
  introduces.
- **Implementation issues are spun out** (`gh issue create`), each naming its ADR
  as the spec and carrying acceptance criteria + any Blocked-by, labelled
  `ready-for-agent`.
- The Current Session Prompt points implementers at the new ADR + issues and
  **states the decision plainly so the next agent does not re-grill it.**

### Manual-QA handoff

If a session has a manual-QA tail and the user can run it now (right device on
hand), give them a tight in-chat checklist and let them confirm. **If they can't**
(no Windows / no Mac, or deferring), write a QA handoff file so a fresh agent can
drive it later:

- Path: `docs/agents/qa-handoffs/<NN>-<slug>.md` (e.g. `09-macos-v0.5-qa.md`).
  Create the `qa-handoffs/` directory lazily on first use.
- Use the **QA Handoff template** below.
- Tell the user the file path and that they can start a fresh agent with:
  *"Run the QA handoff at `docs/agents/qa-handoffs/<NN>-<slug>.md`."*
- Leave the relevant issues open with a note that QA is pending; do **not** close
  them on unverified work.

### Next-Session-Prompt template

```
**Next up: Session <N> — <title>.**

<2–4 sentences: what just landed and why it matters; what this session must do;
any decision the previous session settled that this one should NOT reopen;
where to look first (ADR / files / ledger entry).>

Skills: <list>. Your role: <autonomous / decisions-needed / manual-QA on <device>>.
<If a QA handoff is owed: "QA pending — see docs/agents/qa-handoffs/<file>.">
```

### QA Handoff template

```
# QA Handoff — Session <N>: <title>

**Device required:** <Windows 11 / macOS arm64 (+Intel if possible)>
**Build under test:** <branch / tag / commit> · install: <one-liner or steps>
**Why this is manual:** <native adapter / Qt / TCC — not machine-verifiable>

## Prerequisites
- <Ollama + `ollama pull …`, GPU, permissions granted, etc.>

## Checklist (tick on a real device)
- [ ] <Step> → **Expect:** <observable result> · **Issue:** #<n>
- [ ] …

## What to capture
- <screenshots / log lines / the exact failure text>

## On result
- PASS → comment the evidence on each issue and close it.
- FAIL → comment the captured evidence; reopen/keep the issue; note the hypothesis.
```

---

## Guardrails (do-not)

- Don't build **parked** issues (#72 #80 #129 #130 #131) without a fresh
  user go-ahead.
- Don't **re-grill or reverse a settled ADR.** Surface conflicts instead.
- Don't **rewrite `config.toml`** from the app — use sentinel markers.
- Don't **claim manual QA passed** without a human running it on the device.
- Don't **add a settings UI** — discoverability over configurability (ADR-0022).

---

## Session Ledger

> Append-only. Newest entry on top. One block per completed session.

### Template
```
### S<N> — <title> — <YYYY-MM-DD>
- **Shipped:** <what landed>
- **Issues:** closed #… · opened #… · rescoped #…
- **PRs:** #…
- **QA owed:** <none / handoff file / who's running it>
- **Follow-ups / notes:** <anything the next agents need>
```

<!-- entries below -->

### Dictation-quality log deep-dive + ticketing — 2026-12-05
- **Shipped:** diagnosis only, no code. Owner reported early "silence" cut-offs that still pasted text, "yeah yeah yeah" tails, and missing final full stops.
- **Findings:** (1) the Silence Timeout checks one RMS over the whole window against a fixed `0.01` floor. The owner's lapel mic ("Microphone (Realtek(R) Audio)") reads ambient ≈0.0027 RMS, so quiet speech averages under the floor while the VAD removed only 0.016–0.34 s of 7–10 s clips. That gave 5 false timeouts on 2026-12-05 vs 1 in the prior week, with the version and config unchanged. (2) No code strips punctuation; the omitted full stop comes from the model. (3) Transcription runs on faster-whisper defaults (`condition_on_previous_text=True`, no hallucination guards), a likely cause of repetition loops on low-SNR audio. No text example exists (logs are content-free by design).
- **Issues:** opened #332 (Silence Timeout), #333 (final full stop, default on), #334 (repetition hallucinations), all `ready-for-agent` and independent.
- **PRs:** this roadmap update only.
- **QA owed:** per issue, owner on Windows with the lapel mic.
- **Follow-ups / notes:** the owner's config has `silence_timeout_s = 6` (default 60). The OBSBOT Meet 2 mic delivered zero samples to an MME stream during diagnosis (not the device in use; noted only).

### Pre-launch fixes #188–#192 — 2026-07-16
- **Shipped:** the five pre-launch must-fixes from the deep review, one branch +
  PR each (all **open, awaiting user review/merge**):
  - **#188** (PR **#194**) stop logging dictated text — the regular-dictation
    completion line logs the **char count only** (was `%r` of the first 80 chars,
    retained ~7 days). New `test_daemon_logging_privacy.py` drives a dictation +
    Trigger Fire with a secret phrase and asserts it appears in no log record,
    formatting each record incl. `exc_info` tracebacks.
  - **#190** (PR **#195**) recovery buffer written **before** the paste attempt
    (regular dictation only, #119 preserved). Clipboard failure
    (`ClipboardContentionError`/`OSError` only — genuine bugs still propagate)
    flashes + settles without re-raising; Last Paste still armed only on success.
    Shared `_flash_error_and_settle()` tail.
  - **#189** (PR **#196**, **stacked on #195**) Trigger-Fire paste-time
    same-target rail — `_do_paste` re-checks the Last Paste target (via pure
    `focus_drifted`) before backspaces; discards on drift, Last Paste unchanged.
    `CONTEXT.md#trigger-fire` documents the twice-checked rail.
  - **#191** (PR **#197**) silence timeout **stops-and-transcribes** (mirrors
    `MAX_DURATION`) instead of discarding; all-silence → `EMPTY_RESULT →
    FLASH_ERROR`; adds a tray notification for the involuntary cutoff.
  - **#192** (PR **#198**, docs-only) README truth pass (config-not-commented,
    clipboard-text-only, silence-transcribes) + new **Privacy** section
    (outbound-call inventory, review §4.2) + macOS notes (clipboard-exclusion is
    Windows-only, no in-app updater #193).
- **Merge order:** **#188 → #190 → #189 → #191 → #192.** #196 stacked on #195
  (merge #195 first; #196's diff self-reduces once #195 lands). #198's
  Privacy/silence wording depends on #194/#197 landing. Squash-merge bottom-up.
- **Issues:** each PR `Closes #…`; close #188–#192 on merge.
- **PRs:** **#194 #195 #196 #197 #198** — all open, base `main`.
- **Verification:** combined tree (all five merged into a scratch branch)
  **1149 passed, 4 skipped**, `ruff` clean, `pyright` 0 errors. All five branches
  merge into `main` with **no conflicts**. `/code-review` (high, workflow-backed)
  run per PR; every CONFIRMED finding fixed. Decisions on the deliberately
  **not-taken** options recorded in the PR bodies: #189 leaves the paste-time
  rail **target-only** (no TTL re-check — the residual is same-window, hence
  non-destructive); #191 does **not** re-add a silence-specific discard for the
  stale-caret-same-window paste (inherent to the window-granular model, ADR-0026;
  already true of max-duration/tap-stop) nor guard whisper-hallucination-on-silence
  (pre-existing across all stop paths — a future hallucination-filter concern).
- **QA owed:** **none gating** — all five are pure/daemon logic with fakes (+
  docs), covered by tests. **Optional** Windows eyeball (defense-in-depth, **NOT
  run here — no hardware**): after #189/#190, alt-tab away during a Trigger Word
  generation → expect error flash + nothing typed in the new window.
- **Follow-ups / notes:** **latent test-isolation bug (not fixed — out of scope):**
  `tests/test_state.py::TestImportPurity.test_no_io_imports` does
  `importlib.reload("dictatem.state")`, swapping that module's enum identities, so
  any daemon test running **after** it in the same process fails `is`-comparisons.
  Harmless under CI's alphabetical order (`test_state` runs last) but would break
  under `pytest-randomly`/`-p no:randomly` reordering — worth a one-line
  snapshot/restore of `sys.modules` around the reload. Verify per-file or full-suite,
  never an ad-hoc order that puts `test_state` before the daemon tests.

### Pre-launch deep review + issue filing — 2026-07-08
- **Shipped:** no code. A four-track pre-launch deep review (architecture/decisions
  over all 27 ADRs + src; security & privacy audit incl. a complete
  outbound-network-call inventory; full tracker sweep — 105 issues, 82 PRs; market +
  local-STT + trigger-word research) written to
  [`docs/reviews/2026-07-08-prelaunch-review.md`](../reviews/2026-07-08-prelaunch-review.md).
  Verdict: Windows launch-ready; macOS functional but not public-polish; the privacy
  claim is substantially true (no telemetry, nothing transmitted, audio never on
  disk) **except** dictated text logged to `daemon.log` (→ #188); the trigger-word
  mishearing ("paste"→"haste", "summarise"→"some of us") is diagnosed (no LM context
  for lone words + clipped onset + VAD trim; exact-match detector can't recover)
  with a ranked, field-evidenced fix plan (review §6) — recommended as the first
  post-launch release.
- **Issues:** opened **#188** (stop logging dictated text, S-2) · **#189**
  (Trigger-Fire paste-time rail, F-1) · **#190** (recovery buffer before paste,
  F-2) · **#191** (silence timeout transcribes, F-3) · **#192** (README truth pass +
  Privacy section) · **#193** (macOS update path — the v0.6.3/v0.6.4 ledger
  follow-up, now filed). All `ready-for-agent`; #193 also `needs-real-mac-qa`.
- **PRs:** none (review + tracker only).
- **QA owed:** none for the review itself. #188–#192 need no hardware QA to merge
  (one optional Windows eyeball noted in the handoff); #193 and the macOS track
  carry real-Mac QA.
- **Follow-ups / notes:** implementation handoff:
  [`handoffs/prelaunch-fixes-188-192.md`](handoffs/prelaunch-fixes-188-192.md).
  Review findings deliberately **not** filed as issues (documented in review
  §3–§5; file each as it gets picked up): F-4 non-text clipboard preservation,
  F-5 grapheme backspace count, F-6 queue generation counter, F-7 idle-unload
  race, F-9 tick-perf, F-10 dead OOM path, F-11/F-12 config validation, F-13
  drift-hold caption, F-14 hotkey-dead-while-transcribing cue, F-15 hook-install
  failure detection; S-1 updater confirm + release checksums, S-3 `base_url`
  non-loopback warn (doc side lands in #192), S-4 control-char strip in
  `normalize_pasted_text`, version-at-startup log line. macOS launch gates
  unchanged: #95 (blocking), #91/S11 signing (review recommends paying), #94
  runbook refresh, #93. Market/model directions (review §7–§8): Parakeet TDT v3
  backend via onnx-asr, distil-large-v3.5 interim swap, the #130 speech-coaching
  loop as the flagship differentiator.

### v0.6.4 — README rewrite + install/error-string consistency — 2026-07-06
- **Shipped:** **v0.6.4** (release + `chore(release)`). Rewrote `README.md` as a
  user-facing guide: punchy intro + a core-flow Mermaid diagram, per-platform install
  sections up top, a Trigger Words flow diagram, and all debugging folded into
  `<details>` at the bottom. Moved developer install / dependency-verify / architecture
  out to the new **`docs/development.md`**. Renamed the Ollama section to **"Trigger
  Words setup (Ollama)"** and updated the matching pointers in `install.ps1`/`install.sh`
  (post-install echo) and the HTTP-500 message in `transform/failure_classifier.py` to
  the new section name/anchor; kept a hidden `#ollama--transform-setup` anchor so the
  already-shipped v0.6.3 installers' printed link still resolves.
- **Nature:** docs + minor user-facing strings — **no change to dictation/transcription
  behaviour**. Cut as a release so the updated install scripts + error string actually
  reach users (the one-liners fetch scripts from the pinned tag). Built on the README
  commit `174eb81`.
- **QA owed:** none (docs/string-only; `test_transform_failure_classifier` green, `ruff` clean).
- **Follow-ups:** the **macOS in-app-updater gap** (see the v0.6.3 entry) still stands;
  the macOS track (S10/S11) is unchanged by this release.

### v0.6.3 — macOS 12/13 clean-install fix (av wheel floor) — 2026-07-06
- **Shipped:** **v0.6.3** ([release](https://github.com/JohnJohn4/dictatem/releases/tag/v0.6.3),
  `chore(release)` `f473e0c`) fixing a clean-Mac install failure surfaced testing
  v0.6.2 on a fresh **macOS 13.5** machine: the install tried to **compile `av`
  (PyAV) from source** (`pkg-config is required`), triggering a ~15 GB Xcode-tools
  prompt. Root cause: `faster-whisper` requires only `av>=11`, so uv picked `av` 18,
  whose Apple-Silicon wheel floor is **macOS 14** — on macOS 12/13 no wheel matched
  → source build → broke the wheel-only posture (ADR-0011). **Fix (PR #186, squash
  `1e9f63f`):** pin **`av==14.2.0` on macOS** (`sys_platform == 'darwin'`) — newest
  `av` with a `macosx_12` arm64 wheel (installs on macOS 12+); Windows/Linux keep
  latest. `av` is only faster-whisper's file-decode dep, **unused on dictatem's
  numpy-array path** (validated: faster-whisper 1.2.1 + av 14.2.0 imports +
  transcribes). Not caused by the audio fix — a pre-existing dep issue the v0.6.2 QA
  (on macOS 26.5) couldn't see.
- **QA — PASS:** confirmed on the **real macOS 13.5** machine — install now pulls the
  `av` wheel (no compiler / no Xcode prompt) and dictation works. CI green (6/6).
- **Issues:** filed + closed **#187** (the install bug) on the v0.6.3 evidence.
- **Follow-up (new, worth an issue):** **macOS has no in-app updater.** The tray
  "Check for Updates…" item is Windows-only (`daemon.py` `set_upgrade_available(
  sys.platform == "win32")`; in-app upgrade re-runs `install.ps1`). macOS users must
  re-run the `install.sh` one-liner to update — worth either a macOS updater
  (re-run `install.sh` from the tray) or at least a README "updating on macOS" note.
- **Note:** the QA machine's low free disk (~3 GB) was a secondary blocker, not the
  root cause; the source-build attempt was.

### macOS #161 freeze — option-D native AVAudioEngine capture (build) — 2026-07-03
- **Shipped:** the production **`MacAudioCapture`** (native macOS mic capture via
  AVAudioEngine/PyObjC, `src/dictatem/audio/mac_audio_capture.py`) behind the
  `AudioCapture` protocol, wired into `_start_macos_daemon` via a new
  `_make_macaudio_capture` factory (**Windows unchanged — still sounddevice**).
  Plus a **pure, unit-tested polyphase resampler** (`audio/resampler.py`,
  24 tests: rate pairs, length, tone fidelity, **anti-alias rejection >20 dB**,
  DC gain, and a bit-identical **streaming==batch** invariant) — shared with the
  Windows WASAPI switch (#184). **`close()` re-added** to the `AudioCapture`
  protocol + both backends (+ `SoundDeviceCapture._close_stream`) + the fake, and
  **wired into daemon shutdown** (`try/finally: audio_capture.close()` around
  `app.exec()`) — the deferral from #183 is closed (safe now: AVAudioEngine can't
  deadlock, Windows MME never did). New Darwin dep `pyobjc-framework-AVFoundation`
  (+ ruff E402 / pyright / import-safety wiring). **ADR-0027** written. Suite
  **1139 passed, 4 skipped** on Windows; `ruff` clean; `pyright` 0 errors.
- **Decisions (settled — do NOT reopen):** **D is built and shipped** behind the
  protocol; deletes the `Pa_StopStream` deadlock class rather than avoiding it
  (ADR-0027). The one design call (brief §4e): **stop() runs on the Qt main
  thread as-is (option i)** — AVAudioEngine stop is bounded (≤~1.5 s under load,
  usually ~10–40 ms), a UI hitch not a freeze; moving it off-thread (ii/iii) is a
  noted follow-up only if the first-dictation hitch is felt in QA. Resampling is a
  **pure numpy polyphase FIR** (not on-device AVAudioConverter) so it's
  CI-testable + shareable. Native rate is **read at start()** (varies run-to-run),
  resampled **per tap block** so the daemon's live level/idle/duration reads work.
- **Issues:** **#161 stays OPEN** until the real-Mac QA lands. #184 (Windows
  WASAPI) already filed and shares the resampler.
- **PRs / release:** **PR #185** squash-**merged** to `main` (`ddcdfcb`) after CI
  green + real-Mac QA PASS; **released as [v0.6.2](https://github.com/JohnJohn4/dictatem/releases/tag/v0.6.2)**
  (`chore(release)` `4cf3e2e`: bumped the pinned tag in `install.sh`/`install.ps1`/
  `README` + `pyproject`/`uv.lock` — the latter also picked up the previously-unlocked
  `pyobjc-framework-AVFoundation`; tag pushed; GitHub release live; install one-liners
  re-pinned + verified HTTP 200). Superseded `v0.6.2-rc1`. QA evidence commented on
  **#161** (which is *load-on-arm*, already closed — the freeze had no dedicated issue).
- **QA — PASS ✅ 2026-07-05** on the exact repro device (Apple M3 / macOS 26.5 /
  25F71), option-D build installed as the real launchd daemon + `Dictatem.app` via
  `DICTATEM_REF`. All 5 checks passed: **5/5 cold-first-dictation-under-load with no
  freeze** (daemon log shows `Model loaded → Processing audio → Transcription
  complete → Paste: sent` every round — the post-"Model loaded" silence signature is
  gone), records/transcribes/pastes exact, mic-off between dictations, TCC capture
  works under the packaged `.app`/launchd identity, 41 s dictation → 329 chars no
  hang. Honest caveats (non-blocking): Round 1 one-time 11.5 s cold-disk load hitch
  (recovered/typed — not a freeze); TCC prompt not freshly re-observed (pre-granted).
  Ran on ctranslate2 4.8.1 → the `<4.8` pin is confirmed unneeded. Runbook
  [`qa-handoffs/09-*`](qa-handoffs/09-macos-native-audio-capture-161-qa.md) STATUS:
  PASS; evidence in `docs/diagnostics/dictatem-161-qa/` (kept local — tester home
  paths). **Release next** — see [`handoffs/release-v0.6.2-macos-audio-fix.md`](handoffs/release-v0.6.2-macos-audio-fix.md).
- **Follow-ups / notes:** (1) **Superseded work — user action recommended (not done
  here, it's an outward-facing/destructive git op):** delete the stale remote
  branch `fix/macos-coldstart-deadlock-161` and the misdiagnosed `v0.6.2-rc1` tag
  (only rc1 was ever tagged — no final `v0.6.2`). ADR-0027 annotates them as
  superseded (ctranslate2 cross-thread theory — wrong layer). (2) **Public-repo
  hygiene:** large untracked local diagnostics under `docs/diagnostics/`
  (`20260630-193659/` incl. a full source-tree copy + daemon logs + `config.toml`
  + plist, `dictatem-161-spike-20260702-2206/`, and the untracked `audio-repro/` /
  `fix/` / `round4-*.txt` / `*.zip` under the FIX-PACKAGE) carry home paths — left
  **local, not committed** (RESOLUTION.md + the spike are already committed);
  delete or keep local, your call. (3) The unrelated `ctranslate2>=4.7,<4.8` pin
  from the superseded work was **not** re-applied (optional hygiene, unrelated to
  the PortAudio cause). (4) load-on-arm (ADR-0025) **stands** — per-dictation stop
  is safe again, so its latency win is kept.

### macOS #161 freeze — de-leak seam + option-D decision + build handoff — 2026-07-03
- **Shipped:** **PR #183** (merged to `main`, squash `75303ae`) — de-leaked the
  `AudioCapture` seam so the macOS native-capture backend (option D) swaps in behind
  the protocol: a `_PlatformAdapters.make_audio_capture` factory, the shared
  `AudioBuffer` injected into both the backend and DaemonCore (killed the private
  `capture._buffer` reach-through), and a thread-safe `AudioBuffer`
  (snapshot-under-lock). Windows unchanged (provably the only `SoundDeviceCapture`
  caller). `/code-review` (high, workflow-backed) applied — lock priority-inversion,
  a `-0` tail bug, required-buffer, identity assert. `close()`/shutdown-release was
  **deferred to the D build** (an unguarded PortAudio stop-on-shutdown re-introduced
  the deadlock).
- **Decisions (settled — do NOT reopen):** root cause is a **PortAudio↔CoreAudio stop
  deadlock**, macOS-only (RESOLUTION.md §1). Chosen fix is **option D — native
  AVAudioEngine capture** (deletes the deadlock class, restores per-dictation
  mic-off, keeps Windows on sounddevice). **B** (keep-open+idle-close) is the reserve.
  **Spike-proven viable** on the affected HW (Apple M3 / macOS 26.5 / pyobjc 12.2.1):
  **0/11 deadlocks under real model load** (PortAudio was 2/100 unbounded), mic-off,
  TCC prompt, word-for-word transcript; `floatChannelData` PRIMARY read works; native
  rate varies (44.1/48k → read at `start()`); `stop()` bounded ≤~1.45 s under load.
- **Issues:** filed **#184** (Windows MME→WASAPI, `enhancement`/`needs-triage` —
  shares the D resampler). **#161 stays open** until the D build + real-Mac QA land.
- **PRs:** **#183** merged. **Next PR** builds `MacAudioCapture` + a pure resampler +
  `close()` + the ADR — see **[`handoffs/macos-native-audio-capture-161.md`](handoffs/macos-native-audio-capture-161.md)** (the full build brief).
- **QA owed:** the **final real-Mac QA of `MacAudioCapture`** (brief §6) —
  no-freeze-on-cold-first-dictation-under-load, records/transcribes/pastes, mic-off,
  **TCC under the `.app`/launchd identity** (the one item the spike didn't cover).
  #183's Windows capture smoke PASSED live (injected buffer + concurrent lock).
- **Follow-ups / notes:** superseded `v0.6.2-rc1`/`v0.6.2` warm-up + stall-watchdog
  (failed QA, misdiagnosed the ctranslate2 layer) live on branch
  `fix/macos-coldstart-deadlock-161` — **NOT on `main`**; reconcile/delete in the D
  cleanup. The #161 fix-package (RESOLUTION, `audio-repro/`, the B patch,
  `spike-macaudiocapture/` + the AGENT-RUNBOOK) is **untracked** — preserve in `main`
  during the D cleanup (**SANITIZE first: public repo, tester home paths in raw logs**).

### S9 — Overlay & focus UX — 2026-06-22
- **Shipped:** three PRs, one per slice, each `/code-review`'d (high, 8 angles) before
  opening. **#96 + #163 overlay** (PR **#173**): retired the **Status Dot** — recording
  **phase is the pill colour** now (`OverlayState.PillColor` + `current_color()`, a pure
  phase→colour map; the Qt pill paints the waveform in the phase hue: blue recording /
  amber transcribing / violet computing / red error-flash, no dot, Tap/Hold mode cue
  dropped). The warm-LLM **"LLM Model Computing" caption became the computing colour**
  (`show_computing()`/`OverlayPhase.COMPUTING`) per ADR-0026 — **refines ADR-0016**
  (noted in it); model loading/downloading stay text captions. #163: the pill gained
  `WindowDoesNotAcceptFocus` + `WA_ShowWithoutActivating` so *showing* it can't deactivate
  the user's window/caret. **#97 detect-and-hold** (PR **#174**): anchor the foreground
  `target_id` at record-start, compare at paste via a pure `paste/focus_drift.focus_drifted()`;
  a regular dictation whose foreground changed is **held** in the Most-recent buffer with the
  existing (silent) error flash, **no refocus** — recovered by `paste`/tray. Trigger Fire
  (replace>0) is exempt (its own rail already gates it). **#171 Win+Alt mask** (PR **#175**):
  the pure classifier decides a neutralizing keystroke (`pending_mask`) when a key-up **breaks**
  a held combo while a side-effect modifier (Alt/Meta) is still down; the Windows keyboard hook
  injects a **generic Ctrl tap** (`Win32KeystrokeSender.send_modifier_release_mask`). The
  keyboard handler return type became `bool` across the `KeyboardHook` protocol + both platform
  hooks (macOS ignores it).
- **Decisions (settled in S7 — ADR-0026 is the spec; not reopened):** phase-by-colour +
  detect-and-hold-never-refocus + pill-never-activates. New this session (accepted, from
  `/code-review`): (a) **#96** the warm-computing signal is a colour, not the old caption
  (ADR-0026 §Decision; ADR-0016 refined). (b) **#97** thread one captured `target_id` through
  `pipeline.paste()` so the drift check, the focus restore, and the Last Paste are one source
  of truth (was a paste-time double-`capture()` race). (c) **#171** the injected mask is a
  **generic `VK_CONTROL` (0x11)** → `vk_to_key` → `Key.OTHER` (inert, like the paste rail's
  Ctrl+V), so **no guard against Ctrl-containing combos is needed**; gating on the combo
  *break* (not "any side-effect key still held") both extended the fix to `ctrl+win`/`ctrl+alt`
  and removed a spurious mid-hold Ctrl tap on doubled-modifier release — this dropped
  `_combo_was_armed`/`_ctrl_is_trigger` and simplified the classifier. **No error sound**
  for the drift hold is honest: Dictatem has **no sound surface at all** (grep-verified).
- **Issues:** #96, #97, #163, #171 — **implemented, not yet closed** (close on PR merge + QA).
  Opened: none.
- **PRs:** **#173** (#96+#163 → `main`) · **#174** (#97 → `main`) · **#175** (#171 → `main`).
  All **open**, independent (cut from `main`, not stacked). All three touch `daemon.py` in
  **disjoint methods**; verified locally with an octopus merge of all three into `main` — **no
  conflicts**, combined suite **1112 passed, 4 skipped**, `ruff` clean, `pyright` 0 errors.
  Merge in any order. Each PR's `/code-review` applied fixes (see Decisions); PR #173 also
  hoisted the pill's per-frame QColor map to a module constant + covered `show_computing` in
  `test_interfaces`.
- **QA — PASS (2026-06-23), Windows 11 dev clone on `main`.** All four sections passed and
  **#96/#163/#97/#171 closed** with evidence. Highlights: phase-by-colour renders (blue/amber/
  violet/red + loading caption, no dot — machine-verified via `QWidget.grab()` + live, Tap/Hold
  OK); pill never steals focus (foreground watcher: Notepad held through recording; Win32
  `WS_EX_NOACTIVATE`/`TRANSPARENT`/`TOPMOST` land; paste `target_id` tracks the real window);
  focus-drift **held + recovered** via voice `paste` *and* tray copy (`Focus drifted … holding
  … for recovery`); Win+Alt staggered release (both orders) activated **no** menu, Alt-alone
  still does. Handoff [`qa-handoffs/07-…`](qa-handoffs/07-s9-overlay-focus-qa.md) now STATUS:
  PASS. Carried over: **#126** vocabulary recognition-lift — `qa-handoffs/02-…`.
- **Follow-ups / notes:** Post-QA on `main`: (a) recording hue reverted **blue→white** per
  user preference — `QColor(255,255,255,195)`, the pre-#96 value (commit **06765e0**, via
  `fix/overlay-recording-white-pill`); phase-by-colour preserved (amber/violet/red transitions
  intact). (b) **#177** (new, `needs-triage`, **hypothesis**): a Win+Alt **delayed** second-
  modifier release (~1–2s) still fires the OS side-effect — the one-shot Ctrl tap isn't durable
  across a long hold; low priority, may not be worth fixing unless it recurs in normal use.
  **Known limitation (#171):** a *single* side-effect-modifier combo (e.g. `["alt"]` alone)
  can't be pre-neutralized (no second key to leave held) — distinct from #177. The native
  injection + no-activate flags were the only un-unit-tested bits (now manual-QA'd). The S6
  "harden both native hooks together" follow-up still stands. **Next: S10 — macOS QA & polish**
  (needs a Mac) or **S11 — signing grill** (needs the user's spend call) — both gated on
  external things; confirm availability with the user before picking.

### S8 — Cold-start latency implementation — 2026-06-22
- **Shipped:** three PRs implementing **ADR-0025**. **#161 load-on-arm** (PR **#167**):
  `_do_record_start` kicks the existing background `TranscribeLifecycle.preload()`, so
  the Whisper load starts at record-start and overlaps speech (strictly dominates
  lazy-at-transcribe — the load can only ever start *earlier*). Esc leaves the
  in-flight load running (a faster-whisper load can't be cancelled — ADR-0016);
  idle-unload stays the sole reaper. `_background_load` now swallows+logs a load
  failure instead of leaking an unhandled thread exception (the transcribe path still
  surfaces a *persistent* failure and retries a *transient* one within the dictation).
  **#162 first-run fetch** (PR **#168**, stacked on #161): new
  `TranscriberBackend.download_to_disk()` (faster-whisper `download_model` → HF
  snapshot into the same cache the load reads, **no VRAM**) + `prefetch_to_disk()` on
  the lifecycle (`is_downloading`/`last_download_succeeded`, background, best-effort,
  **never raises into startup**); the daemon fetches the resolved tier's weights to
  disk on first run (captured as `not config_path.exists()` **before** `load_config`),
  so the first *dictation* works offline. Signalled via a tray notification, a distinct
  **"Downloading model…"** pill caption, and a **success-only** "ready" notification.
  **#164 docs** (PR **#169**): README "Model loading & VRAM" + Usage Guide rewritten;
  fixed two stale lazy-load-at-transcribe lines; **supersedes #67's framing** (#67 stays
  closed).
- **Decisions (settled in S7 — ADRs are the spec; not reopened):** load-on-arm (not
  preload-on-launch); first-run fetch lives in the **daemon** (only it knows the exact
  tier — ADR-0011 thin install); best-effort + silent lazy-fallback if offline;
  download-to-disk-only. New this session (accepted, low-risk, from `/code-review`):
  (a) `_background_load` now catches+logs (was an unhandled thread exception) — an
  improvement load-on-arm motivated; (b) the first-run start notification makes **no
  per-run offline promise** (honest if offline at first run); (c) `prefetch_to_disk`
  returns whether it kicked, so the "ready" flag can't dangle. A "double-download"
  candidate was **refuted** (HF file locks coordinate the concurrent load-on-arm load —
  the intended overlap).
- **Issues:** #161, #162, #164 — **implemented, not yet closed** (close on PR merge +
  QA). Opened: none. Real download-% via the stubbed `on_download_progress` seam is a
  **noted follow-up** inside #162 (out of scope).
- **PRs:** **#167** (#161 → `main`) · **#168** (#162 → stacked on #167) · **#169** (#164
  → `main`, docs-only). All **open**. **Merge order: #167 → #168 → #169** — #168 is
  stacked, so GitHub retargets it to `main` once #167 merges; if `--delete-branch` on
  #167 auto-closes #168 (the S5 #143 hazard), reopen it — the commits are intact.
  Verified locally: all three merge into `main` with **no conflicts**; combined suite
  **1073 passed, 4 skipped**, `ruff` clean, `pyright` 0 errors. Each PR ran
  `/code-review` (high): #161 applied test-determinism cleanups (a fake load-gate +
  shared `tests/support.wait_until`, replacing fixed sleeps); #162 applied the honesty +
  flag-robustness fixes; #169 fixed two stale README lines a finder caught.
- **QA owed:** **S8 Windows QA — PASS ✅ 2026-06-22** (`qa-handoffs/06-s8-cold-start-qa.md`,
  dev clone on `main` @ `65637ec`, Win 11 + NVIDIA GPU, `large-v3-turbo`): **A** offline-
  after-setup, **B** first-run download + signalling (throwaway `HF_HOME`), **C** load-
  overlaps-speech, **D** offline-first-run lazy fallback — **all pass**; **#161/#162 closed**
  with log evidence. Test **D** simulated an unreachable Hub via `HF_HUB_OFFLINE=1` (a literal
  disconnect would sever the QA agent's own API link; identical model-fetch path). Carried
  over: **#126** vocabulary recognition-lift — `qa-handoffs/02-vocabulary-recognition-qa.md`.
- **Follow-ups / notes:** real download-% via `on_download_progress` (stubbed today) is
  the optional follow-up in #162. The "Downloading model…" pill caption is latched once
  at transcribe-time (cosmetic: it can persist through the brief VRAM-load phase after
  the download finishes) — not worth tick-refresh complexity. The S8 split (#161 latency
  + #162 fetch + #164 docs) shipped as three PRs rather than the roadmap's hinted
  parallel worktrees, because #161/#162 share `daemon.py`/`fake_transcriber.py` hunks —
  stacking #162 on #161 was the lower-conflict path. **QA surfaced two follow-ups:**
  (1) **#171** — a Win+Alt hotkey bug where a lone Alt-up on chord release activates the app
  menu bar and deactivates the caret (S9-focus-adjacent but a distinct root cause from
  #97/#163; `needs-triage`); (2) minor — the offline first-run fetch WARNING logs a full
  chained `exc_info` traceback, noisy for an expected-offline condition (could log without
  the stack trace). Next: **S9 — Overlay & focus UX (#96/#97/#163)** per ADR-0026 — consider
  folding **#171** into that session.

### S7 — Cold-start latency design (grill) — 2026-06-22
- **Shipped:** no code — design decisions. **ADR-0025** (cold-start: the model loads
  on arm, and is fetched on first run) and **ADR-0026** (focus drift holds the
  dictation; the overlay shows phase by colour). **CONTEXT.md** updated: *Overlay
  Pill* (phase-by-colour, informational, "Downloading model…" caption), *Status Dot*
  (**retired** → pill colour), *Most-recent dictation* (now also holds a regular
  dictation when focus drifted between record-start and paste).
- **Decisions (settled — do not reopen; the ADRs are the spec):** (1) **Load-on-arm**
  — start the Whisper load at record-start, overlapping speech (reuse `preload()`);
  Esc lets it finish (a faster-whisper load can't be cancelled — ADR-0016);
  idle-unload (30 min) stays the sole reaper; **not** preload-on-launch by default.
  (2) **First-run fetch** — download the tier model **to disk only** on the daemon's
  first run (which the installer triggers), best-effort, lazy-fallback if offline →
  the first *dictation* works offline; lives in the daemon (only it knows the exact
  tier); signalled via tray notification + Usage Guide + a "Downloading model…" pill
  caption; real % is a follow-up on the existing `on_download_progress` seam.
  (3) **#97 detect-and-hold** — anchor `target_id` at record-start for comparison
  only; changed target → hold in the Most-recent buffer + quiet flash, **no sound,
  never refocus** (sidesteps the Mac `activateWithOptions_` app-granular/soft-
  deprecated fragility; *less* pushy than today's per-paste `restore()`). (4) **#96
  overlay** — remove the dot, pill colour carries phase, purely informational (a
  clickable control would break click-through + reintroduce focus-stealing — the
  ADR-0026 interlock); drop the Tap/Hold cue. **Cloud/BYO (#165) rejected as a
  cold-start fix**, parked as its own future grill.
- **Issues:** opened **#161** (load-on-arm) **#162** (first-run fetch) **#163** (pill
  never steals activation) **#164** (docs refresh — supersedes #67's framing; #67
  stays closed) — all `ready-for-agent`; **#165** (parked cloud/BYO, `needs-triage`).
  Re-scoped + relabelled `ready-for-agent`: **#96** (overlay phase-by-colour) **#97**
  (detect-and-hold). #101 (design parent) left **open** — close on the docs PR merge.
- **PRs:** none yet (design docs on branch `docs/s7-cold-start-design`).
- **QA owed:** none for S7 itself. **S8** carries a Windows **offline first-dictation**
  check; **S9** carries overlay + focus-drift QA. Carried over: **#126** vocabulary
  recognition-lift — `qa-handoffs/02-vocabulary-recognition-qa.md`.
- **Follow-ups / notes:** the latency implementation became its own session — the old
  "Overlay & focus UX" S8 split into **S8 (latency)** + **S9 (overlay/focus)**; macOS
  → **S10**, signing → **S11**. Real download-% via `on_download_progress` (stubbed
  today) is an optional follow-up inside #162. #163 (pill never steals activation) is
  a likely root-cause for the "caret deactivates while talking" drift — fix at source;
  it **complements**, not replaces, #97's detect-and-hold.

### S6 — Windows mouse hook — 2026-06-22
- **Shipped:** the **#120 `WH_MOUSE_LL` adapter** (one PR, **#159**), feeding the
  S2 mouse classifier (#118, ADR-0020) so a mouse side button / wheel click arms
  dictation. **Pure keymap** `hotkey/win32_mouse_keymap.py` (`WM_*` + xbutton →
  `(Key, KeyAction)`: X1=mouse4, X2=mouse5, middle=wheel; left/right/move/wheel →
  `None`). **Live hook** `hotkey/wh_mouse_ll.py` mirrors `wh_keyboard_ll.py` but
  applies the classifier's `HookDecision` **synchronously** (returns non-zero from
  the hook proc to swallow a trigger button — a low-level hook can only suppress
  from its proc on the hook thread). New `install_mouse_hook` on `_PlatformAdapters`,
  wired in `_run_daemon`/`_start_windows_daemon` (macOS = `None`, that's #121).
  Also: `format_hotkey` now renders mouse buttons (a standalone `["mouse4"]` shows
  "Mouse4 to dictate", not a blank chord) + the Usage Guide notes the click-only-
  mice graceful degrade (ADR-0020 consequence).
- **Design (settled — do not reopen):** a mouse button can share one combo with
  keyboard modifiers (`ctrl+mouse4`), so **both hooks feed ONE classifier**, and
  the mouse decision needs current keyboard state. So `_HotkeyBridge` now
  **advances the classifier eagerly under a lock** (on whichever hook thread
  delivered the event) and **defers the state-machine/Qt dispatch to the GUI
  tick** — keyboard dispatch timing is unchanged (the old bridge tests, which
  encode that behaviour, all still pass). The two scary-looking concurrency
  candidates from `/code-review` (spurious HOLD_START at tick; unpaired KEY_DOWN
  when a combo breaks) were traced and **refuted** (`classifier.tick` gates on live
  `combo_held`/`_combo_pressed_at`; the "combo breaks with event=None" reset is the
  pre-existing path and unreachable when a held combo breaks).
- **Issues:** **#120 — implemented + physical-QA PASS; CLOSED on PR #159 merge
  (2026-06-22).** Opened: none. *(S4's #156/#157 merged; #81/#90 closed.)*
- **PRs:** **#159** (#120) — **merged to `main`** 2026-06-22 (all 6 CI legs green,
  win+mac × 3.11–3.13). Full suite **1054 passed, 4 skipped** locally (+29);
  `ruff` clean, `pyright` 0 errors. `/code-review` (high, 5 finder angles) run —
  fixed two cleanups (hoisted the `HotkeyEvent` import out from under the bridge
  lock; deduped `_MOUSE_LABELS` into `_WORD_NAMES`); the native-plumbing
  duplication + latent items were documented as an out-of-scope follow-up.
- **QA owed:** none — **#120 physical click-QA PASSED on real hardware 2026-06-22**
  (Windows 11, Logitech MX Master 3S; run from the dev clone, evidence on #120):
  keyboard regression (tap+hold, no change); default-inert mouse (unconfigured
  buttons do their normal OS action, hook passes through); standalone `["mouse4"]`
  (tray "Mouse4 to dictate", tap+hold arm, back-nav suppressed); combined
  `["ctrl","mouse4"]` (bare press still navigates back, Ctrl+ arms **and**
  suppresses); `["middle"]` (wheel-click arms + suppressed). mouse5 not physically
  clicked — same `WM_XBUTTON` path as mouse4. A **synthetic `SendInput` smoke test
  also PASSED** earlier (the live hook decoded injected middle/X1/X2 to the exact
  `(Key, action)` — confirms the `MSLLHOOKSTRUCT` HIWORD decode against real OS
  event delivery). Checklist: [`qa-handoffs/05-windows-mouse-hook-qa.md`](qa-handoffs/05-windows-mouse-hook-qa.md).
  Carried over: **#126** vocabulary recognition-lift (S2) —
  `qa-handoffs/02-vocabulary-recognition-qa.md`.
- **Follow-ups / notes:** **harden both native hooks together** (the `wh_mouse_ll`
  /`wh_keyboard_ll` shared ctypes plumbing: `SetWindowsHookExW` restype, `uninstall`
  posting `WM_QUIT`, the first-event handle race) — benign today, worth a dedicated
  pass with re-QA on both. The mouse hook installs inside the keyboard-hook-present
  branch (it needs the shared bridge/classifier — correct per ADR-0020's "one
  combo"); revisit only if a mouse-only platform ever appears. Next: **S7 — cold-
  start latency design grill (#101)** (code-free, parallel-safe, unblocks S8); see
  the per-session detail. macOS mouse hook (#121) reuses this session's pure
  classifier path when the macOS QA day comes (S9).

### S4 — CI keystone + install hardening — 2026-06-22
- **Shipped:** two issues, one PR each (independent branches off `main`, file-disjoint). **Key discovery:** the CI matrix #81 describes (`windows-latest` + `macos-latest` × py3.11–3.13; `uv sync --extra runtime` + ruff + pyright + pytest, PR-gated) **already existed** — it landed with the arm64-windows work (PR **#79**, `19dc2b8`) and has been green on every PR since; the roadmap/handoff overstated it as "no CI today," so S4 was much smaller than framed. **#81** (PR **#156**) adds the one missing acceptance criterion: a *positive* import-safety test (`TestNativeAdaptersImport`) that, per platform, glob-discovers every native adapter (`win32_*`/`wh_*` on Windows, `mac_*` + `macapp.activation` on macOS) and imports it, so a broken pywin32/PyObjC binding fails in CI not at runtime — the existing inverse purity guard is kept. **#90** (PR **#157**) pins `--managed-python --python 3.12` on Windows **x64** (x64 previously let uv discover any system Python ≥3.11 — the reproducibility hazard) and **aligns the pin to 3.12 across x64 + ARM + macOS** (ARM was an arbitrary 3.11 with no wheel/arch rationale — **ADR-0017 amendment**); new `tests/test_install_python_pin.py` parses both installers and asserts every pin appears in the CI matrix so they can't drift.
- **Decision (settled — do not reopen):** **3.12 everywhere.** The user chose it after confirming 3.11 was arbitrary on ARM (ADR-0017 carried no version rationale; #78 just copied an example). ARM 3.11→3.12 is CI-tested + reasoned-safe but **not re-verified on real ARM hardware** (no device) — re-run the Snapdragon smoke test when one is available.
- **Issues:** #81, #90 — **implemented, not yet closed** (close on PR merge). Opened: none.
- **PRs:** **#156** (#81) · **#157** (#90) — **both open, all 6 CI legs green**, awaiting review/merge; merge either order. Each: full suite **1025 passed, 4 skipped** locally, ruff clean, pyright 0 errors; `/code-review` (high) run — #157's review hardened the pin parser (an example *comment* could masquerade as a pin and defeat the vacuous-pass guard) and documented the x64 managed-fetch consequence.
- **QA owed:** **none of S4's own** beyond CI green — plus a **real Windows x64 install QA PASS** (2026-06-22): `uv tool install --managed-python --python 3.12 dictatem[runtime]@v0.5.7` into a throwaway tool dir (real install untouched) resolved 42 pkgs, env = Python 3.12.13, dictatem + win32 adapter imported clean. Carried over: **#126** vocabulary recognition-lift (S2) — `qa-handoffs/02-vocabulary-recognition-qa.md`. (**#122/#123 already passed** S3 QA, 2026-06-20.)
- **Follow-ups / notes:** the **x64 managed-fetch is now mandatory** (mirrors macOS; no opt-out to a discovered interpreter) — accepted reproducibility trade-off documented in ADR-0017; an opt-out env var is a possible later follow-up if an air-gapped/strict-proxy x64 box surfaces. Next: **S6 — Windows mouse hook (#120)** recommended (Windows-testable here, user-wanted); **S7 cold-start grill (#101)** is code-free + parallel-safe. See `docs/agents/handoffs/session-06-windows-mouse-hook.md`.

### S3 — Docs & discoverability — 2026-06-20
- **Shipped:** four issues across three independent PRs. **#67** (PR **#151**, docs-only) — a README "Model loading & VRAM" section: lazy-load (model loads on first dictation; the pill shows it's *loading*, not stuck), idle-unload (frees ~3 GB VRAM after `idle_unload_minutes`; the LLM is kept warm for the same window), how to trade VRAM for an instant first response (`[startup] preload_model`, `[model] idle_unload_minutes`, tray Preload/Unload), and the managed-machine AV/EDR first-launch note. The "Loading model…" pill itself already shipped (#74), so this was the item-2/3 docs residual only. **#127** (PR **#152**) — a bundled default `polish.md` Prompt File (aliases `polish`, `cleanup`): a faithful copy-edit (remove filler/false starts, **preserve meaning + voice**, explicitly NOT a summary), bootstrapped like `summarize.md`; the Usage Guide + README document the cleanup-over-last-dictation flow. Reuses the Prompt File mechanism — no new code (ADR-0003/0024). **#122 + #123** (PR **#153**, combined — shared tray/first-run path): **#122** auto-opens the Usage Guide once on first run via a sentinel marker `~/.dictatem/.usage_guide_seen` (pure gate in new `onboarding.py`; written only *on-show*; deferred while a macOS permission flow is pending; never rewrites `config.toml` — ADR-0021/0009/0022); **#123** adds a tray "Open config file…" item (OS-default open, no settings UI) + a "Changing your hotkey" Usage Guide section reflecting the live combo and the curated `[hotkey].modifiers` vocabulary incl. mouse buttons (ADR-0022/0019). New `config.default_config_path()` shared by daemon + tray.
- **Issues:** **all four closed** — #67, #127 on their PRs' merge; **#122**, **#123** closed COMPLETED after the **Windows QA PASS** (2026-06-20), with evidence on each. Opened: none.
- **PRs:** **#151** (#67) · **#152** (#127) · **#153** (#122+#123) — **all merged to `main`** 2026-06-20 (plus the docs PR **#154** and the follow-up **#155** correcting this ledger). Cut **independently from `main`** (no stacking — avoids the #143 base-branch-deletion auto-close hazard); file-disjoint except `usage_guide.py` / `test_usage_guide.py`, where #127 and #123 touched different hunks and merged clean (the established S5 multi-PR pattern). Each branch: full suite green (1007 passed after #127, 1021 after #122/#123; 4 skipped), `ruff` clean, `pyright` 0 errors; `/code-review` run (no findings — #153 got two independent adversarial reviewers over the daemon control-flow + the pure modules).
- **QA owed:** **none** — #122/#123 Windows manual-QA **PASSED 2026-06-20** on real hardware: clean profile (marker absent) → the Usage Guide auto-opened once and `~/.dictatem/.usage_guide_seen` was written (log: `First run — auto-opened the Usage Guide`); a relaunch with the marker present did **not** re-open (auto-open log-line count stayed at 1 across the restart); tray "Open config file…" opened `config.toml`; the Guide's "Changing your hotkey" section showed the live Win+Alt combo + the curated vocabulary. Checklist: [`qa-handoffs/04-docs-discoverability-qa.md`](qa-handoffs/04-docs-discoverability-qa.md). Carried over: **#126** vocabulary recognition-lift (S2) still pending a user run — `qa-handoffs/02-vocabulary-recognition-qa.md`.
- **Follow-ups / notes:** #67's framing stays deliberately factual (no over-promising) until the **#101 cold-start design (S7)** lands. The bundled `polish` trigger only fires once the Transform/Ollama is set up (Transform is on by default, but Ollama stays user-managed — ADR-0008). Next: **S4 — CI keystone + install hardening (#81 + #90)** — `.github/workflows/ci.yml` already exists on `main`; the S4 agent must inspect it before adding the matrix. See `docs/agents/handoffs/session-04-ci-install-hardening.md`.

### Cleanup + reliability — hygiene, single-instance guard (#92), clipboard contention (#145) — 2026-06-19
- **Shipped:** (1) **Hygiene/triage** — closed **#137** as superseded by ADR-0023's clutter-proof markers (the SendInput-for-dictation direction it proposed is the one ADR-0004 rejects; residual contention → #145); pruned ~6 local + ~15 stale remote branches; **retired `feat/macos-track`** (locked worktree + branch — confirmed superseded: its 2026-05-24 work re-landed and evolved on `main` in a different layout, no `macos/` package on main; recovery SHA `2e031a7`). (2) **#92 single-instance guard** (PR **#148**) — its branch was cut **pre-S5**, so it was first **rebased onto `main`** (merging as-was would have reverted all of S5); `QLockFile` at `~/.dictatem/daemon.lock` acquired before hooks/audio/tray; `/code-review` (high) added a **best-effort degrade** so a lock that can't be *established* (unwritable/offline home) logs and starts anyway rather than #92 newly causing a silent "already running" exit; the installer stop-daemon companion was already shipped (#98). (3) **#145 clipboard contention** (PR **#149**) — a `_contention_as_oserror` context manager in `win32_clipboard` translates `pywintypes.error` → `OSError` on **every** clipboard op, so the pure pipeline's `except OSError` retry (open) / swallow (deferred restore) finally engages against the real adapter; a new Windows-only `test_win32_clipboard_contention.py` drives the real pywin32 type; relates to #93.
- **Issues:** closed **#137** (superseded), **#92** (PR #148), **#145** (PR #149). Opened: none. Open count **23 → 20**.
- **PRs:** **#148** (#92) · **#149** (#145) — both **merged to `main`** 2026-06-19 (`1c9a65a`). Branch suites green (1001 / 999, 4 skipped); `pyright` 0 errors, `ruff` clean. `/code-review` run on each (high on #92, medium on #145 — no correctness findings).
- **QA owed:** none — the guard's degrade path and the contention translation are unit-tested against the **real** QLockFile / pywin32 types (which run, not skip, on Windows). Carried over: **#126** vocabulary recognition-lift (S2) still pending a user run — `qa-handoffs/02-vocabulary-recognition-qa.md`.
- **Follow-ups / notes:** **S4 is now just #81 (CI matrix) + #90 (pin CPython)** — #92 done. #92's accepted limitation — QLockFile refuses a fresh start if a crashed daemon's PID is reused by a *live* process — is documented in its docstring; rare (the installer stops the old daemon first), not worth defeating with QLockFile. Next: **S3 — docs & discoverability** (#67/#127/#122/#123); see `docs/agents/handoffs/session-03-docs-discoverability.md` for the **post-S3 sequencing** (S4 recommended next, then S6 mouse hook / S7 cold-start grill).

### S5 — Clutter-proof clipboard + last-dictation recovery — 2026-06-14
- **Shipped:** three feature slices implemented per amended **ADR-0023**, each its own branch/PR with `/code-review` run before opening. **#138** — clutter-proof clipboard write: a pure `paste/clipboard_markers.py` (which exclusion formats + DWORD-0 payload) wired into `win32_clipboard.set_text`/`restore`, applied **best-effort** (a marker failure logs and degrades; the text write already succeeded). **#119** — a new persistent `DaemonCore._most_recent_dictation` field (the last *regular* dictation, normalised + Replacements applied), set in `_do_paste` only when `replace == 0` so a Trigger Fire never overwrites it; a new `ClipboardIO.copy` (a NORMAL copy, no markers) + a tray **"Copy last dictation"** item gated by `TrayState.has_last_dictation`. **#139** — a built-in **`paste`** Trigger Word: pure `match_builtin_action`/`shadowed_builtin_aliases` in `transform.detector`, intercepted in `check_transcription_result` before the Transform alias map (so it runs regardless of `[transform].enabled` and with no Last Paste), reading the Most-recent dictation buffer; empty buffer → existing error flash, never types "paste"; re-paste becomes the new Last Paste; built-in actions dispatched via a `{word: handler}` table (lookup, not equality, so a future word fails loudly). Usage Guide gained a "Recovering a lost dictation" section.
- **Issues:** #138, #119, #139 implemented and **closed** (merged + Windows QA PASS, evidence on each). Opened: **#145** (clipboard retry-gap, see below). Rescoped: none.
- **PRs:** **#141** (#138) · **#142** (#119) · **#146** (#139) — all **merged to `main`** 2026-06-14. (#139 originally opened as the stacked PR #143, which GitHub auto-closed when `--delete-branch` on #142 removed its base branch; reopened as #146 → `main`, same commits.) Merged suite **995 passed, 4 skipped**; `pyright` 0 errors, `ruff` clean.
- **QA owed:** none — **Windows live-QA PASSed on real hardware 2026-06-14** (integration build of all three): Win+V showed no new entry after dictation (#138), tray "Copy last dictation" disabled→enabled + copied + survived a paste (#119), and saying "paste" recovered a dictation that landed nowhere (#139). Log evidence (`Copied 26-char Most-recent dictation…`, `` `paste` action: re-pasting… ``) on the closed issues. The exported checklist [`qa-handoffs/03-s5-clipboard-recovery-qa.md`](qa-handoffs/03-s5-clipboard-recovery-qa.md) remains for a fuller pass (cloud-clipboard sync, shadowed-alias warning) if ever wanted.
- **Follow-ups / notes:** Flagged decisions (accepted, reversible): the tray "Copy last dictation" is a *normal* copy (appears in Win+V) per ADR-0023 — flip to a clutter-proof write if surprising. **Pre-existing observation surfaced during #138 review (not a bug introduced here, left untouched per "ride the paste flow unchanged"):** `pipeline._open_with_retry` and the deferred `_restore` catch `OSError`, but `win32clipboard.OpenClipboard` raises `pywintypes.error`, which is **not** an `OSError` subclass — so real clipboard contention on the production open/restore is not actually retried/swallowed. Filed as **#145** (relates to #93 paste-not-landing); suggested fix is to translate `pywintypes.error` → `OSError` in the win32 adapter so the pure pipeline's retry/swallow works unchanged. **Separate thread still owed:** single-instance guard **#92** on `feat/single-instance-guard-92` (commit + `/code-review` + PR + installer "stop old daemon" upgrade) — see `docs/agents/handoffs/single-instance-guard-92.md`; not part of this session.

### Clipboard clutter + last-dictation recovery (design grill) — 2026-06-14
- **Shipped:** no code — design decisions. Amended **ADR-0023**: corrected the false "regular dictation never touches the clipboard" premise (it pastes via clipboard + Ctrl+V, ADR-0004); recorded the clutter-proof history/cloud exclusion markers, the Most-recent dictation buffer, and the built-in `paste` recovery; recorded #124 auto-dump and #128 hotkey as rejected options. Updated **CONTEXT.md**: added *Most-recent dictation* and *Clutter-proof clipboard write*, broadened *Trigger Word* to cover built-in actions, removed the now-wrong *Clipboard Fallback* term.
- **Issues:** opened **#138** (clutter-proof clipboard write) + **#139** (`paste` built-in action Trigger Word, blocked by #119) · rescoped **#119** (Most-recent dictation buffer + tray "Copy last dictation") · closed **#124** + **#128** (superseded / not planned).
- **PRs:** none (design session; docs committed to branch `docs/clipboard-clutter-backup-paste`).
- **QA owed:** none yet — S5 implementation (#138 / #119 / #139) carries the Windows manual-QA (Win+V stays clean, tray copy, "paste" recovery).
- **Follow-ups / notes:** HARD CONSTRAINT preserved — regular dictation stays clipboard + Ctrl+V (typed `SendInput` was rejected for it; ADR-0004 untouched). Built-in `paste` is decoupled from `[transform].enabled`. Flagged (easily reversible): the tray "Copy last dictation" is a *normal* copy (appears in Win+V) — flip to a clutter-proof write if surprising. **Separate thread still owed:** single-instance guard **#92** on `feat/single-instance-guard-92` (commit + `/code-review` + PR + the installer "stop old daemon" upgrade) — see `docs/agents/handoffs/single-instance-guard-92.md`; not part of this session.

### S2 — Pure-logic feature cores — 2026-06-11
- **Shipped:** three feature cores via two parallel worktree agents + TDD. Both PRs merged to `main` (#133, #134); suite green at 950 passed post-merge.
- **Issues:** PR **#133** closes #118 (mouse buttons in `HotkeyClassifier` — `Key.MOUSE_4/5/MIDDLE`, curated allow-list `{…, mouse4, mouse5, middle}`, conditional down/up-paired suppression; pure, unblocks #120/#121). PR **#134** closes #125 + #126 (ADR-0024 — pure `transcribe/replacements.py` + `transcribe/vocabulary.py`; replacements apply to **regular dictation only**, after trigger detection; vocabulary → `hotwords`/`initial_prompt`; both `~/.dictatem/*.md` bootstrapped opt-in).
- **PRs:** #133 (`feat/mouse-trigger-classifier`), #134 (`feat/vocabulary-replacements`). Both reviewed (diff + checks); #134's own `/code-review` caught + fixed a whole-word boundary bug.
- **Tests:** full suite **924 passed, 4 skipped** (baseline 863; +26 from #118, +61 from #125/126). `pyright` 0 new errors, `ruff` clean.
- **QA owed:** none — **#126 vocabulary recognition-lift PASSED on real hardware 2026-06-23**
  (Windows 11 + NVIDIA GPU, `large-v3-turbo`, dev clone on `main` run with `--extra runtime-gpu`).
  Part A: log shows `Vocabulary: 3 term(s) fed to faster-whisper via hotwords` (preferred path,
  faster-whisper 1.2.1); empty-vocab baseline correctly logs no `Vocabulary:` line. Part B A/B
  (same script, same delivery) — **3/3 terms corrected, no regression** on surrounding words:
  `Dictatem` (baseline `Dictatum`) plus two private project terms (redacted), each mis-heard at
  baseline and corrected with vocab on. Checklist:
  [`qa-handoffs/02-vocabulary-recognition-qa.md`](qa-handoffs/02-vocabulary-recognition-qa.md)
  now STATUS: PASS.
  **Gotcha for the handoff:** on a CUDA box use **`--extra runtime-gpu`** (pulls `nvidia-cublas-cu12`
  + `nvidia-cudnn-cu12`), not `--extra runtime` — a plain `runtime` venv loads the model but fails
  the first GPU op with `cublas64_12.dll is not found`.
- **Follow-ups / notes:** #133 & #134 touch disjoint files → merge in any order, no rebase. Flagged decisions (both non-blocking, accepted): #118 uses a `set` for down/up pairing (fine for real single-down hooks) + unconfigured buttons pass through; #126 joins multi-word vocab terms with spaces (boundary ambiguity acceptable for the focused opt-in list). Next: **S3 — docs & discoverability** (#67/#127/#122/#123).

### S1 — Triage & close-out — 2026-06-11
- **Shipped:** no code; tracker triage. Verified four issues already-shipped (in-code evidence) and closed them. Authored this roadmap doc.
- **Issues:** closed #82 (Key identities — `classifier.py` + `win32_keymap`/`mac_keymap`, `meta`/`win` alias), #83 (`hwnd→target_id` — whole paste rail + `mac_foreground.py`), #34 (all 5 hardware/icon slices DONE + tested), #51 (cross-platform install functionally complete; 3 pure cores tested). Opened: none. Rescoped: none.
- **PRs:** none (tracker-only). Roadmap doc on branch `docs/architectural-roadmap`.
- **QA owed:** none.
- **Follow-ups / notes:** Backlog 32 → 27 open. #34 has **no** residual. #51's residual is fully covered by #90–#95 (do not reopen #51 — work those). #34/#51 audits were evidence-backed (file:line); reopen only if a gap surfaces. Next: **S2 — pure-logic cores (#118/#125/#126)**.
