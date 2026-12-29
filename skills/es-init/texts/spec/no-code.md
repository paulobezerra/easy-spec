## No code (documentation, prompt, configuration)
Common error: stating from memory a command, option, default or path that does not exist, and calling the text done because it reads well.
- Check every name the change will mention against the source, `--help` or a run; note in Context where you checked it.
- Each criterion is a check that fails today and passes afterwards: documented commands run as written, the configuration changes what the program does, the prompt gets the expected behavior.
- Configuration: the criterion observes the effect, not the file's content. A tool may ignore a key it does not know.

Right: `C01 [command] npm run lint on a file with an unused variable -> exit 1, rule no-unused-vars`
Wrong: `C01 .eslintrc contains no-unused-vars`
