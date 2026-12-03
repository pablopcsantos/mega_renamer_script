# Mega Renamer

*Leia isto em outros idiomas: [Português](README.md)*

---

[Python script](mega_rename.py) for batch renaming files in MEGA. Add or remove prefixes and suffixes, replace text, or delete characters by position. For files, these operations preserve the final extension.

## Getting started

Install [Python 3](https://www.python.org/downloads/) and [MEGAcmd](https://mega.io/cmd). The `mega-*` commands must be on your PATH. In MEGAcmdShell, run `login you@example.com` and enter your password when prompted. Open a terminal in the folder containing the script. On Linux and macOS, use `python3` if needed.

```sh
python mega_rename.py /Fotos --count -r
python mega_rename.py /Fotos --add-prefix IMG_ --ext .jpg --dry-run
```

The first command counts the files in the remote folder and its subfolders. The second previews adding a prefix to JPG files in the specified folder. Review the list before removing `--dry-run` and confirming the rename.

Use `--recursive` to visit subfolders and `--include-folders` to rename folders as well. By default, the script skips conflicting names. With `--on-conflict number`, it appends the first available number. Run `python mega_rename.py --help` for the full list of options.

## Tutorial

Download the HTML file in your preferred language and open it in your browser. The table of contents, theme switch and copy buttons work directly in the file.

[Português](tutorial_mega_rename.html) · [Español](tutorial_mega_rename-es.html) · [English](tutorial_mega_rename-en.html)

## 👤 Authorship and development

Pablo Phillipe Cândido dos Santos independently developed this command-line utility to organize files in MEGA. It previews and applies batch renames through MEGAcmd.

Generative AI tools assisted development. The author is responsible for the project’s design, implementation, integration and verification.

[Lattes CV](http://lattes.cnpq.br/9500873674712528)
