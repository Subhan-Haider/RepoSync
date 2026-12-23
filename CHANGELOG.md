# Branchport release notes

## 1.1.0 — Public repositories and light desktop preview

- Search GitHub by name, topic, language, stars and push date without signing in.
- Import canonical GitHub URLs, select multiple public projects and clone to multiple drives.
- Preserve upstream remotes and distinguish imported forks. Imported projects cannot be pushed through Branchport.
- Switch tracked branches, check for updates without merging, review changes and receive update notifications.
- Organize personal, organization, public, favorite, recent and archived projects in one library.
- Use the new compact light interface with bundled Inter, or enable the optional dark theme.

Quit Branchport from the tray before running the unsigned Windows x64 installer. Git for Windows remains required. Backups cover committed history only. See TESTS.md for remaining limitations.

## 1.0.0 — Initial Windows preview

- Manage multiple GitHub accounts and select repositories for full-history downloads.
- Schedule fast-forward synchronization across multiple working copies and removable drives.
- Inspect conflicts, history and branches. Push requires explicit opt-in.
- Create versioned Git bundles and export CSV, Excel and JSON inventories.
- Run in the Windows system tray with dark and light themes.

### Installation and limitations

Use Branchport-Setup.exe on Windows x64. Git for Windows with Git Credential Manager is required. Setup offers installation through winget. This preview is unsigned.

Backups cover committed Git history only. Keep separate backups for working changes, LFS content and submodules. Physical USB interruption, full installer lifecycle and live app account flows still require validation. See TESTS.md for details.
