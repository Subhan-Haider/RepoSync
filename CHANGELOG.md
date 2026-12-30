# RepoSync release notes

## 1.10.7 - Encrypted download folder recovery

- Save an encrypted recovery inventory alongside each download root.
- Recover verified existing copies after reinstalling on the same computer and optionally restart missing downloads.
- Reuse available GitHub credentials from the operating system’s secure store during recovery.

## 1.10.6 - Backup recovery and synchronization fixes

- Preserve Git references during bundle restore, including remote-only branches.
- Keep the newest backup when timestamps tie and continue retention when an older bundle is missing.
- Skip expired GitHub accounts and preserve manual sync requests queued during scheduled work.
- Respect update approval when enabling scheduled sync, and check for updates without cloning pending copies.
- Keep existing copies on their tracked branch when the remote default changes.
- Apply manifest recovery atomically and preserve categories and tags in inventory round trips.
- Open GitHub from the View Release notification action.

## 1.10.5 - Signed updates without sign-in

- Check for and download public software updates without connecting a GitHub account.
- Recognize older Branchport copies on Windows drives that do not record file ownership.
- Restore release signing compatibility with the original Branchport signing key.

## 1.10.4 - Update checks after sign-in expires

- Check public software releases and public repository updates without signing in again.
- Prompt for renewed access when checking private repositories.
- Skip incompatible Branchport installers and retain signed update verification.

## 1.10.3 - Desktop packaging fixes

- Restore the Windows installer and macOS app builds using the bundled icons.

## 1.10.1 - Windows setup wizard release

- Replace the old setup confirmation with the Windows installation wizard.
- Keep installation type and user scope selections independent.

## 1.10.0 - Windows setup wizard
## 1.10.0 - Windows setup wizard

- Guided setup with license review, disk checks, shortcuts, Git verification and installation progress.
- Optional first-launch configuration. New installations opt in to background activity.
- Per-user and shared Windows installation options.

## 1.9.0 - Linux and macOS preview

- Add Linux x86-64 and Apple silicon desktop builds with Git, repository browsing, synchronization, backups and reports.
- Store device credentials in Secret Service or macOS Keychain. Use GitHub Releases to update these builds manually.
- Windows retains its installer and automatic updates.

## 1.8.5 - RepoSync icons

- Embed the RepoSync logo in Windows Setup, the desktop executable and shortcuts at ten display sizes.
- Includes the portable-session setup fix from 1.8.4.

## 1.8.4 - Windows Setup

- Allow setup alongside running portable copies. Still protect an active installed executable.
- Explain how to launch the installed app when another copy holds the desktop session. Portable data stays in its original location.

## 1.8.3 - Automatic software updates

- Shutdown fix - Safely exit when no update check has started.
- Packaging fix - Include the native signature verification dependency in the Windows bundle.

- New features - Discover and download signed Windows releases in the background. Choose Stable or Beta in Settings → Software Updates.
- Improvements - Open updates from the notification center and review signed notes and installation history. Install on demand, at idle or on exit.
- Fixes - Discard interrupted transfers before retrying and cancel deferred installation when switching channels.
- Older builds require a one-time manual upgrade. Keep portable Data in place.

## 1.8.0 - Signed update preview

- Introduce private release discovery, selective background installation and rollback for Windows x64.

## 1.7.9 - Notification actions

- Open report folders directly from notifications, including older exports. Keep paths on one line and preserve selection during refresh.

## 1.7.8 - Sidebar navigation

- Group workspace pages, highlight the selected page and show the quick search shortcut. Keep profile and logout controls together.

## 1.7.7 - Dashboard summaries

- Open repositories, destinations, drives and backups directly from the four redesigned dashboard metrics.

## 1.7.6 - Windows appearance

- Follow Windows app colors automatically by default. Select Light or Dark in Settings to override.

## 1.7.5 - Dark theme

- Apply and remember theme changes immediately. Improve contrast for controls, icons, menus and notification text.

## 1.7.4 - Sidebar refinement

- Group workspace navigation and tools, improve selection styling and separate account controls.

## 1.7.3 - Publishing controls

- Style the publishing branch selector and show a clear empty state.

## 1.7.2 - GitHub account controls

- Hide Connect GitHub when an account is connected. Use Quick search to connect another account.

## 1.7.1 - Control polish

- Fix clipped spin and time controls across settings and scheduling dialogs.

## 1.7.0 - Desktop workspace and notifications

- Add a searchable notification center, Windows toasts, quiet hours and event preferences.
- Refresh the dashboard, navigation, tables and settings with shared desktop styling.
- Add quick search, keyboard shortcuts, repository details and a publishing center.
- Preserve background queues and existing libraries. See docs/design-review.md for research and limitations.

## 1.6.0 - Background and startup

- Keep scheduled work running in the Windows tray. Manage startup, sleep, crash recovery, power and network settings in Background & Startup.
- Inspect queued transfers and notifications, pause, resume and exit from the tray.
- Recover queued syncs, checks, refreshes and backups after a restart. Limit Git CPU, parallel downloads and bandwidth.
- This per-user worker runs while signed in. Exit older portable builds before upgrading.

## 1.5.0 - Automatic downloads

- Watch connected accounts for new or newly accessible projects. Choose folders, filters, exclusions and a detection interval in Settings.
- Resume queued downloads after a restart, failed transfer or USB reconnection. Existing projects are left intact.
- Optionally synchronize copies, send notifications and update CSV, Excel and JSON inventories.
- Automatic downloads start disabled and skip the existing catalog.

## 1.4.0 - Dashboard and desktop workspace

- See live repository, drive, language and synchronization summaries on Dashboard.
- Search destinations and filter activity history by task, outcome and text.
- Find relevant actions in each page header. Select a row to enable the corresponding tools.
- Updated Explore, Sync, Destinations, USB, Backups, Reports, Activity and Settings with consistent tables, typography, controls and empty states in both themes.

Quit earlier versions before installing this unsigned Windows preview. Keep your portable Data folder if you use portable mode.

## 1.3.0 - A simpler repository view

Search and filter in one row, select multiple repositories with a click, and see how many will download. The table shows owners beneath project names, language colors, visibility labels, readable dates and file sizes. Choose Columns to show extra fields or Actions to organize projects. Sidebar icons identify each workspace.

Quit earlier versions before running the unsigned Windows installer. Portable libraries are stored alongside their executable.

## 1.2.3 - Account repository discovery

Fixed an empty My GitHub Repositories view for signed-in users without an app installation. RepoSync now loads the authenticated catalog at startup and merges installation results by repository ID. The repository view provides private access setup guidance and displays refresh errors.

Quit earlier versions from the tray before upgrading. This Windows preview is unsigned.

## 1.2.2 - Sidebar profile and logout

The sidebar now shows the connected GitHub avatar and username. Click the profile to open GitHub. If the photo cannot load, RepoSync shows an initial. Log out removes the selected RepoSync credential from Windows after confirmation. Local repositories and the browser session remain intact. Additional accounts can be managed in Settings.

Quit previous versions from the tray before installing this unsigned Windows preview.

## 1.2.1 - Automatic verification code copying

RepoSync copies each new device code before opening GitHub. Press Ctrl+V on the GitHub verification page. Copy Code remains available. RepoSync requests Windows clipboard history exclusion and clears the code when the dialog finishes if the clipboard still belongs to this session.

Quit earlier versions from the tray before upgrading. Device Flow must be enabled on the GitHub App. This Windows preview is unsigned.

## 1.2.0 - Browser authorization preview

- Connect GitHub uses the official device flow. Copy a verification code, approve in the browser and return to RepoSync. The desktop app never asks for a username or password.
- Includes cancellation, retry, countdown, throttling and authorization error handling.
- Shows the verified profile and loads GitHub App installation repositories. Windows Credential Manager holds the access token. Reconnect on expiration.

**Setup required** - The GitHub App owner must enable Device Flow and install the app on selected repositories with Contents read access. Live end-to-end authorization is pending. Existing public discovery remains available. Quit RepoSync before upgrading with the unsigned Windows installer.

## 1.1.0 - Public repositories and light desktop preview

- Search GitHub by name, topic, language, stars and push date without signing in.
- Import canonical GitHub URLs, select multiple public projects and clone to multiple drives.
- Preserve upstream remotes and distinguish imported forks. Imported projects cannot be pushed through RepoSync.
- Switch tracked branches, check for updates without merging, review changes and receive update notifications.
- Organize personal, organization, public, favorite, recent and archived projects in one library.
- Use the new compact light interface with bundled Inter, or enable the optional dark theme.

Quit RepoSync from the tray before running the unsigned Windows x64 installer. Git for Windows remains required. Backups cover committed history only. See TESTS.md for remaining limitations.

## 1.0.0 - Initial Windows preview

- Manage multiple GitHub accounts and select repositories for full-history downloads.
- Schedule fast-forward synchronization across multiple working copies and removable drives.
- Inspect conflicts, history and branches. Push requires explicit opt-in.
- Create versioned Git bundles and export CSV, Excel and JSON inventories.
- Run in the Windows system tray with dark and light themes.

### Installation and limitations

Use RepoSync-Setup.exe on Windows x64. Git for Windows with Git Credential Manager is required. Setup offers installation through winget. This preview is unsigned.

Backups cover committed Git history only. Keep separate backups for working changes, LFS content and submodules. Physical USB interruption, full installer lifecycle and live app account flows still require validation. See TESTS.md for details.
