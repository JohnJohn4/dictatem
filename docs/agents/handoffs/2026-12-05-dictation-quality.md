# Handoff: Dictation quality — #332, #333, #334 (2026-12-05)

Read `CLAUDE.md`, then this file, then **your one issue** (`gh issue view <N> --comments`).
The issue body is the spec. Skip `docs/agents/roadmap.md` (retiring; no ledger entries).
Coordinator session: **`dictatem-a5`**. It reviews and merges the PRs.

## Why

The owner dictates on Windows (v0.8.3, GPU, large-v3-turbo) into a **close-talk lapel
mic** on the PC's mic jack ("Microphone (Realtek(R) Audio)"). A log deep-dive on
2026-12-05 found three independent defects:

| Issue | Defect | Root cause |
|---|---|---|
| **#332** | Silence Timeout fires mid-speech, but the text still pastes | The idle check is **one RMS over the whole window** against a fixed `0.01` floor. Quiet speech averages under it, yet faster-whisper's VAD removed only 0.016–0.34 s of 7–10 s clips. |
| **#333** | Final full stop often missing | Whisper omits it; nothing in dictatem strips punctuation |
| **#334** | "yeah yeah yeah" tails | faster-whisper defaults (`condition_on_previous_text=True`, no hallucination guard) on low-SNR audio |

## Owner decisions (don't reopen)

- #333 is **on by default with a config opt-out**. Record it against ADR-0024 (amendment or a short new ADR).
- Logs stay content-free (S-2 / #188): diagnostics are counts, durations and levels, never words.
- Pure decision plus thin adapter; the pure part is unit-tested (see `docs/agents/roadmap.md` § Working principles, still valid).

## Running in parallel: the rules that keep the three sessions from blocking each other

All three start **now, in parallel**, each in its **own git worktree off `origin/main`**.
Never switch branches in the shared `C:\Code\dictatem` checkout; other sessions use it.

**Shared-seam contract.** #333 and #334 both add a step to the regular-dictation text path. The agreed order is:

```
transcript → Trigger Word decision → Replacements → tail-repetition trim (#334) → final full stop (#333) → paste
```

Each step is its **own pure function** in its own module, called by **one added line** in the
daemon right after Replacements. Don't refactor the surrounding daemon code. Keeping the
diff at the call site to a single line makes the merge conflict trivial; the coordinator
resolves it. #332 touches the audio-idle path only and shouldn't conflict with either.

**Merge order (the coordinator handles it):** #332 → #334 → #333. A later PR may need a
trivial rebase; the coordinator does that. Don't wait on each other.

## Definition of done (per session)

1. TDD the pure core; run the full test suite plus the lint and type checks CI runs. All must be green.
2. Open a PR against `main` titled in Conventional-Commits style, with `Closes #N` in the body.
   **No Claude trailers** (CLAUDE.md). Include the measurements the issue asks for (tick cost / latency).
3. **Do not merge.** Message the coordinator:
   `SendMessage({to: "dictatem-a5", message: "PR #<n> ready for #<issue>: <one-line summary>; QA steps: <…>"})`.
4. Give the owner the issue's manual-QA checklist in chat. Leave the issue open until they confirm.
5. Remove your worktree when the PR is up.
