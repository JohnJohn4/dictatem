## v0.8.6: say "email" and get an email

### Added
- **A new trigger word: `email`.** Dictate what you want to tell someone, then
  say "email" on its own. Dictatem rewrites it as an email: a greeting, tidy
  paragraphs and "Kind regards,", each on its own line, ready for you to add
  your name. Like `polish` and `summarize`, it needs
  [Ollama](https://github.com/JohnJohn4/dictatem#trigger-words-setup-ollama)
  set up. If you already have a trigger word called `email`, yours is kept.
- **Line breaks in your own trigger words.** A rewrite normally comes back as
  one paragraph. Add `line_breaks: true` under the `aliases:` line of a prompt
  file in `~/.dictatem/prompts/` and its result keeps its line breaks.
- The MIT `LICENSE` file is now in the repository.

### Good to know
- An `email` rewrite is pasted, so it briefly uses your clipboard and then puts
  back what was there, the same way regular dictation does.
- In a plain command prompt, pasting several lines can run them as commands.
  Windows Terminal asks before it does that. Use `email` in the app you are
  writing the email in.
- The new line-break pasting has been tested on Windows. It has not yet been
  tested on a Mac.

### Updating
Use **Check for updates…** in the tray.
