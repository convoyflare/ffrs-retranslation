# Publishing rules

This project is published on GitHub as **convoyflare**. Keep personal information out of everything that could be committed.

- **Paths:** never write absolute paths containing the Windows user folder (`C:\Users\...`) into code, scripts, notes or commit messages. Use paths relative to the project root, or resolve them at run time (`Path(__file__).parent`, `%~dp0`, `$PSScriptRoot`, `%LOCALAPPDATA%`, `%USERPROFILE%`).
- **Identity:** commits are made as `convoyflare <19962059+convoyflare@users.noreply.github.com>`. Don't change the repo's git `user.name` / `user.email`, and never put a real name or email in files or commits.
- **Assets:** game binaries, extracted game files, dumps and disassembly listings never go into git (the `.gitignore` is an allow-list).

# README standard

Every published README follows `Documents\convoyflare-standards\README_TEMPLATE.md`: same sections in the same order, the same standard wording for Support, How this was made, License, Legal notice and Official sources. Keep it that way when updating the README.
