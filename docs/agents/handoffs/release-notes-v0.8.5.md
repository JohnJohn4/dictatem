## v0.8.5: cleaner dictation on quiet microphones

### Fixed
- **No more cut-offs while you're still talking.** With a quiet microphone (for
  example a lapel mic you hold close), the silence timeout could decide you'd
  stopped while you were mid-sentence. It now listens for actual speech, not
  just loudness, so it only stops when you've really gone quiet.
- **No more "yeah yeah yeah" at the end of a dictation.** On quiet audio the
  speech model could get stuck repeating a word you never said. Dictatem now
  guards against these loops and trims any trailing repeat (three or more in a
  row) down to one.

### Changed
- **Sentences end with a full stop.** When a dictation ends on a word and the
  speech model left the full stop off, Dictatem adds one. Questions and other
  punctuation are left alone, and Trigger Words are unaffected. To turn it off,
  set `ensure_final_period = false` under `[paste]` in your config file.

### Updating
Use **Check for updates…** in the tray.
