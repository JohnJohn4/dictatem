## v0.8.7: no more "Thank you." you never said

### Fixed
- **Invented endings.** Longer dictations could end with a phrase you never
  said, usually "Thank you.". It happened when the recording ran a moment past
  a 30-second mark and the speech model filled the silence. Dictatem now cuts
  the silence after your last word, and removes a stock closing phrase only when
  the audio behind it holds no speech. If you really say "Thank you", it stays.
- **Quiet last words after a pause.** Dictatem now listens again, with the volume
  raised, for a quiet ending it might have missed.
- **Memory use on NVIDIA PCs.** Each time the speech model was unloaded after
  sitting idle, a little memory was left behind. It is now reused.

### Good to know
- This greatly reduces invented endings, but a rare one can still slip through.
- The stock phrases it recognises are in English. In other languages only the
  silence is cut.
- Transcribing takes slightly longer: under a tenth of a second in our tests.
- The invented-ending fix has been tested with the real speech model on Windows.
  It has not yet been tried on a Mac with Apple-GPU transcription.
- To turn it off, set `vad_filter = false` under `[model]` in the config file.
  That also stops Dictatem removing long pauses.

### Updating
Use **Check for updates…** in the tray.
