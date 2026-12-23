# Branchport release notes

## 1.0.0 — Initial Windows preview

- Manage multiple GitHub accounts and select repositories for full-history downloads.
- Schedule fast-forward synchronization across multiple working copies and removable drives.
- Inspect conflicts, history and branches. Push requires explicit opt-in.
- Create versioned Git bundles and export CSV, Excel and JSON inventories.
- Run in the Windows system tray with dark and light themes.

### Installation and limitations

Use Branchport-Setup.exe on Windows x64. Git for Windows with Git Credential Manager is required. Setup offers installation through winget. This preview is unsigned.

Backups cover committed Git history only. Keep separate backups for working changes, LFS content and submodules. Physical USB interruption, full installer lifecycle and live app account flows still require validation. See TESTS.md for details.
