# A Trigger Fire pastes its replacement when a Prompt File keeps line breaks

> Narrows [ADR-0004](0004-trigger-fire-types-via-sendinput-not-clipboard.md)
> for one opt-in case. Shipped in v0.8.6 with the bundled `email`
> [Trigger Word](../../CONTEXT.md#trigger-word).

The `email` [Transform](../../CONTEXT.md#transform) lays a dictation out as a
greeting, paragraphs and "Kind regards,", separated by blank lines. Those line
breaks never reached the target: `normalize_pasted_text` turns every newline
into a space. That is deliberate. A [Trigger Fire](../../CONTEXT.md#trigger-fire)
*types* its replacement (ADR-0004), and a typed newline is the Enter key. It
would send a chat message or run a shell command (#199).

## Decision

A [Prompt File](../../CONTEXT.md#prompt-file) may set `line_breaks: true` in its
frontmatter. Only then:

- The Transform output **keeps its line breaks**. `\r\n`, `\r`, `\n`, NEL and
  U+2028/U+2029 each become one `\n`. Tab, VT and FF still become a space and
  every other control character is still removed. Spaces at line edges are
  trimmed, runs of blank lines collapse to one, and **no trailing space** is
  added, so the text ends at its last visible character (for `email`, right
  after "Kind regards,").
- If the result contains a line break, the Trigger Fire **pastes** it instead of
  typing it: the clipboard is saved and written, the Backspaces are sent (paced
  as before, #275), then `PHASE_GAP_S` (40 ms), then Ctrl+V / Cmd+V, and the
  user's clipboard is restored 1.5 s later by the deferred restore (#66).
- A result with no line break is typed exactly as before.

Without the flag nothing changes: `polish`, `summarize`, every user Prompt File
and regular dictation are flattened and (for a Trigger Fire) typed. The typed
path refuses line breaks structurally: `paste()` only types when the normalised
text contains no `\n`.

The [Last Paste](../../CONTEXT.md#last-paste) stores the text with `\n` line
breaks. Each one is one [Backspace Unit](../../CONTEXT.md#backspace-unit), so a
blank line between paragraphs is two. On Windows the clipboard adapter writes
`\r\n` (the `CF_UNICODETEXT` convention); targets paste that as one line break.

## Considered Options

- **Type each line break as Shift+Enter.** Rejected. It inserts a line in Gmail
  and most chat boxes, but a terminal app cannot tell it from Enter. Measured
  in Windows Terminal 1.25 with a raw console reader: Shift+Enter arrives as
  the single byte `\r`, the same byte as Enter. In the Claude Code terminal it
  would submit the half-typed text.
- **Paste the replacement** (chosen). A pasted line break is data, not a key
  press. The same reader, with bracketed paste on, received the whole email
  between `ESC[200~` and `ESC[201~` and nothing was submitted.

## Why the #23 race no longer applies

ADR-0004 rejected clipboard + Ctrl+V because the target was still working
through the Backspaces when the daemon put the user's clipboard back, so it
pasted the old clipboard. Two later changes close that window: the restore is
deferred by 1.5 s (#66), and the Backspaces are paced (#275), so the target
consumes most of them while they are being sent.

Measured on Windows 11 (2026-12-18) with the real adapters and `paste()`
against Chrome, an editable `div` and a `textarea`, reading the content back:

| Last Paste | Restore | Gap | Result | Text landed after Ctrl+V |
|---|---|---|---|---|
| 300 units | 1.5 s | 40 ms | 22/22 correct | 58–102 ms |
| 300 units | 1.5 s | 0 ms | 5/5 correct | 127–135 ms |
| 2,000 units | 1.5 s | 40 ms | 4/4 correct | 158–227 ms |
| 300 and 2,000 units | immediate | 40 ms | 0/7 correct | never |

In every correct run the user's clipboard came back and a second Trigger Fire
erased the multi-line result exactly (242 Backspace Units). The immediate
restore row is the #23 race, still reproducible: the deferred restore is what
makes pasting safe, with more than a second to spare. The paste does not have
to wait for a drain signal in these targets. The 40 ms gap is kept because it
is cheap and the text lands sooner with it.

## Consequences

- **A target that falls behind the Backspaces can mangle the paste.** Windows
  11 Notepad 11.2609 (`RichEditD2DPT`) dropped 29–49 of 300 paced Backspaces in
  three of four runs with *no paste involved*, so the typed path loses text
  there too (the #275 pacing is no longer enough for it). When it was still
  catching up as Ctrl+V arrived, the paste landed as a literal "v". There is
  still no drain signal to wait on (ADR-0004), so this is a known limit of both
  paths, not solved here.
- **A shell without bracketed paste gets the lines raw.** Windows Terminal
  shows its multi-line paste warning first. If the user confirms it, or the
  terminal has no such warning, each pasted line except the last is run. This
  needs a `line_breaks: true` Trigger Word fired at a bare shell prompt, which
  is why the flag is opt-in and off for every Prompt File except `email`.
- A kept-line-breaks Trigger Fire touches the clipboard, so it uses the
  [clutter-proof write](../../CONTEXT.md#clutter-proof-clipboard-write) and the
  [Clipboard Snapshot](../../CONTEXT.md#clipboard-snapshot) restore like regular
  dictation. The clipboard is written *before* any Backspace, so on Windows a
  clipboard failure leaves the Last Paste on screen untouched and still armed
  for a retry.
- A flagged result that is empty after normalisation is discarded with the
  error flash and nothing is deleted.
- The Backspace Unit count assumes the target shows each `\n` as one line
  break that one Backspace removes. That held in Chrome. An editor that
  reformats pasted text (auto-indent, list continuation, a collapsed-paste
  placeholder) will make a second Trigger Fire erase the wrong amount.
- **macOS is unverified.** The pipeline is shared, so with the flag set macOS
  posts the Backspaces, waits 40 ms and sends Cmd+V. Without the flag its
  behaviour is unchanged. Nobody has run the new path on a Mac; whether
  unpaced CGEvent Backspaces finish before Cmd+V there is not known. The macOS
  clipboard adapter only logs a rejected pasteboard write, so in that case the
  Backspaces and Cmd+V would still go out and paste the user's old clipboard.
