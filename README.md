# RepoSync 1.10.0

RepoSync is a desktop app for Windows, Linux and macOS for exploring GitHub, keeping local copies in sync and backing up Git repositories across folders and removable drives.

[Download for Windows, Linux or macOS](https://github.com/Subhan-Haider/RepoSync/releases/latest) · [Release notes](CHANGELOG.md) · [Software updates](#software-updates)

## Choose your platform

Download the package for your machine from [GitHub Releases](https://github.com/Subhan-Haider/RepoSync/releases/latest). Access to this private repository is required. Install Git separately.

| Platform | Package | Getting started |
| --- | --- | --- |
| Windows x64 | `RepoSync-Setup.exe` | Run Setup. See [Windows installation](#windows-installation). |
| Linux x86-64 preview | `RepoSync-Linux-x86_64.tar.gz` | Extract the whole archive to a new folder, then run `./RepoSync/RepoSync`. Built on Ubuntu 24.04. |
| macOS Apple silicon preview | `RepoSync-macOS-arm64.zip` | Unzip and move RepoSync.app to Applications. Built on macOS 15. No Intel build. |

Linux needs a graphical desktop, Qt runtime libraries such as libxcb-cursor0, xdg-utils and an unlocked Secret Service provider such as GNOME Keyring for private sign-in. macOS uses Keychain. The macOS app has no Apple Developer ID or notarization. If macOS prevents launch, use the source instructions below. Detached signatures are independent of Apple and Microsoft trust checks.

On Linux and macOS use **Settings → GitHub Releases** for manual upgrades. Quit before replacing the bundle. The library stays in `$XDG_DATA_HOME/RepoSync` (normally `~/.local/share/RepoSync`) or `~/Library/Application Support/RepoSync`. Keep external drives at their original mount point. Confirm the mounted destination before enabling sync. Tray support and notifications depend on the desktop environment. Automatic app installation, login startup controls, crash restart, power and metered-network policies, CPU caps and interactive Windows toasts are Windows features.

### Linux and macOS source build

From a checkout in a terminal with Python 3.14 and Git installed, run

~~~sh
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python src/app.py
~~~

After quitting, use `python tests/integration.py` and `bash scripts/build-native.sh` on the target OS. The build script packages the app, extracts it and checks that the app renders its pages and exports reports. See [.github/workflows/native.yml](.github/workflows/native.yml) for the tested Linux package list.

## Screenshots

The dashboard shows repository counts, sync status, storage and recent activity. These screenshots use a separate library of public GitHub projects.

![RepoSync dashboard showing 25 public repositories and a breakdown by programming language](docs/screenshots/dashboard.png)

| Repository library | Explore GitHub in dark mode |
| --- | --- |
| [![Repository list with language, branch and size columns](docs/screenshots/repositories.png)](docs/screenshots/repositories.png) | [![Public Git projects filtered by topic and sorted by stars](docs/screenshots/explore.png)](docs/screenshots/explore.png) |

<details>
<summary>Software Updates settings</summary>

Choose a release channel, set the check interval and decide when downloaded updates should install.

![Software Updates dialog showing stable channel and six-hour check interval](docs/screenshots/updates.png)

</details>

## Desktop navigation

Use Ctrl+K to search pages and repositories, Ctrl+B to toggle navigation, Ctrl+Shift+N for notifications and Ctrl+Shift+P for publishing. Double-click a repository for details. Notification settings are in Settings. Windows toast actions work while RepoSync is running. See [the design review](docs/design-review.md) for research and limitations.

## Background & Startup

Open **Settings > Application > Background & Startup**. Run in background and Close to system tray are on by default. Windows startup, minimized manual launches, crash recovery and power restrictions are opt-in. Start with Windows registers a silent launch at sign-in for the current user. Portable mode keeps its own library and needs a stable path. Only one v1.6 or newer instance runs per Windows account. Opening it again reveals the running window.

The tray worker runs during a signed-in session, including while locked. It uses the account's Windows credentials without elevation. It stops at sign-out or Exit Application. There is no machine service. Closing to tray keeps the worker alive. Turning off background operation or close-to-tray makes Close exit. Pause and Exit allow current operations to finish. An optional helper watches the process and restarts it hidden after an abnormal exit following at least 20 seconds of uptime, to avoid crash loops. Disabling Resume after sleep pauses the queue on Windows resume until you select Resume.

Use the tray menu to check GitHub, sync all copies, pause or resume, view active transfers, notifications and settings, or exit. Its indicator shows idle (green), syncing (blue), paused or restricted (amber), offline (gray) or error (red). Inspect Activity history for details. SQLite saves pending refreshes, syncs, checks and backups. Interrupted clones retry in a new staging folder. They do not resume byte offsets. Interrupted hidden staging folders may need manual cleanup after a crash. RepoSync never replays a push or restore at startup.

Windows reports connection availability, cost and power roughly every five seconds. Battery restrictions hold the queue. Offline and metered restrictions defer network jobs while local backups can proceed. Policies apply between jobs. Configure schedules under Synchronization and Backup & recovery. Git operations can share a Windows job CPU cap and a 1–6 transfer concurrency limit. The optional KiB/s limit paces encrypted GitHub Git traffic through a temporary loopback tunnel, without decrypting TLS. Leave speed unlimited on networks requiring an upstream proxy. API queries and non-Git traffic are outside this limit.

## Automatically Download New Repositories

Open **Settings > Automatically Download New Repositories > Configure**. Enable monitoring, choose visibility, add trusted folders and select **Save downloads**. Private projects require authorized access and safe storage. Internal projects use the private filter. Organization and fork options are additional filters. Enter comma-separated exclusions such as `demo-*, example-org/*`. Matching ignores case.

Existing catalog entries are skipped. New accounts use their first successful scan as a baseline. Download existing or previously excluded projects manually. Every successful refresh checks for new access, including startup and manual refreshes. Background checks run every 1 to 1440 minutes subject to GitHub limits. Keep RepoSync running in the tray and enable sign-in startup if desired.

Each match gets a queued copy under owner/repository in each selected folder. Missing drives wait for the same volume. Failed transfers retry from 30 seconds up to hourly. Existing unrecognized folders and conflicts require review in Destinations. Disabling pauses automatic jobs. Re-enabling takes a fresh baseline. Folder changes apply to future discoveries. Pending jobs for removed folders stay paused.

Keep copies in sync applies to automatic copies at the detection interval and respects scheduled update confirmation. Manual sync remains available. Alerts require application notifications. Inventories update in Reports after queue activity. General report settings can trigger exports independently. Locked reports retry after a minute.

## Dashboard and workspace

Dashboard summarizes your local catalog, visibility, downloaded projects, drives, backup sizes, synchronization state, languages and recent history. The language breakdown counts repositories by primary language. Local storage estimates use GitHub size data. Use Manage to adjust the sync schedule. In Destinations, search by name, path or branch and use Open in or Git tools for the selected copy. Activity history supports text, task and result filters over the latest 500 entries. Double-click an event to see details.

## Repository view

Click a row to toggle its selection. Select all applies to visible matches. Download shows the number of selected projects. Use Actions or right-click for favorites, archiving, categories, GitHub and releases. Columns reveals additional fields including tags, descriptions and licenses. Sync all and Pause remain on Dashboard and Synchronization.

## Account setup

RepoSync refreshes connected device accounts at startup and combines the authenticated repository list with installed repositories. Public projects appear even before installation. For missing private projects, choose Manage access on Repositories, install the GitHub App on the intended repositories with Contents read access, then choose Refresh GitHub.

After connecting, the sidebar shows the latest account with a clickable profile picture and username. Use **Log out** to disconnect that account or manage other accounts in Settings. RepoSync fetches the public avatar directly from GitHub without an access token. If unavailable, it displays an initial.

The owner of RepoSync Desktop must enable **Device Flow** in [GitHub App settings](https://github.com/settings/apps) and save it. For fetching repository contents, grant **Contents → Read-only** and keep the required metadata permission. Install the app on the intended account and choose which repositories to expose. Approve pending installation permission changes if applicable. A private registration limits where the app can be installed. No webhook, redirect URI or client secret is required by this desktop flow.

Click **Connect GitHub**. The verification code appears in RepoSync and the default browser opens [GitHub device verification](https://github.com/login/device). RepoSync automatically copies each new code before opening the browser. Press Ctrl+V on GitHub, verify the application and approve. Never share a code or enter it for someone else's request. Copy Code remains available if you need to copy again. On completion or cancellation RepoSync clears its own code if it is still on the clipboard. Cancel stops local polling. Retry starts a fresh session. After approval, Settings shows the verified profile and the queue loads repositories available to both the user and the installation. Resume if paused.

The public client ID is in src/device.py. Device tokens are stored as generic credentials scoped to the Windows user. Expiring authorizations require reconnecting via Connect GitHub. No refresh secret is bundled. Git receives temporary HTTPS authorization in its process environment for network operations. Disconnect deletes the RepoSync credential. Revoke the authorization on GitHub to invalidate it remotely. Accounts connected in 1.1 can continue using existing Git Credential Manager credentials until reconnected.

Windows x64 desktop repository manager for public projects and authorized accounts. No AI features. See [verification and gaps](TESTS.md) before using with important repositories.

## Explore public projects without signing in

- Open **Explore GitHub** and search by repository name, language or topic. Set minimum stars, filter by recent pushes and order by stars, forks or updates. GitHub returns 25 results per page here, with a maximum of 1,000 searchable matches. Narrow the query if necessary. The app respects anonymous API limits and displays a retry time.
- Select results with Ctrl or Shift and choose **Add to library** or **Download selected**. Alternatively, **Import Repository** accepts a canonical HTTPS GitHub repository URL with or without the .git suffix. Check the owner, license and source before downloading. Private projects require account authorization.
- **Repositories** groups projects by personal ownership, organization, public import, favorite, first download in the last 30 days and archive status. Groups can overlap. Favorite and Archive toggle local flags. Archiving does not change GitHub or stop syncing. A project marked archived by GitHub remains in Archived Projects.
- Source distinguishes forks and originals. Public imports always use anonymous read-only access, including when importing a project already in the library. Adding an existing project this way disables RepoSync pushes for that entry. No imported code is copied to your GitHub account. Each upstream license governs that project's reuse.
- Use **Destinations → Branches**, then **Switch branch** with a remote branch name without the origin/ prefix. Subsequent syncs follow the selected branch. Use **Synchronization → Check updates**, then **Review changes** to compare commits and file statistics before choosing **Sync selected**. In Settings, enable scheduled checks with manual approval to receive notifications before applying updates. Enable an interval under Synchronization for background checks.
- Public copies use the same backup and inventory rules as account copies. Use a new import for a renamed public URL. Anonymous Git disables global and system Git configuration, including custom credential helpers. Large File Storage and submodule content require separate handling.

The default light theme uses bundled [Inter](src/fonts/OFL.txt). Select Dark theme and save in Settings to switch.

## Windows installation

1. Run **dist\RepoSync-Setup.exe** and review the Apache 2.0 license and notices. Choose a per-user installation, an empty custom folder or an administrator-approved installation in Program Files. Setup detects Git for Windows and Credential Manager and can open the official Git download page if needed. New background features are opt-in. Shared installations use administrator-approved updates.
2. Follow Account setup above or browse public projects anonymously. Use **Repositories → Refresh GitHub** after authorizing additional repositories.
3. Select rows with Ctrl or Shift, or filter and select all. Choose **Download selected** and a root such as D:\Projects. Each destination is rooted at owner\repository. Repeat for other drives. Existing folders are skipped. Use **Destinations** to manage copies or inspect Git data.
4. **Synchronization** starts in manual mode. Set the interval and apply it to enable polling. Times are measured from job completion. **Pause** holds the queue after the current operation. Scheduled sync refreshes accounts at most every five minutes unless automatic discovery is configured more frequently. Background work requires a signed-in Windows session. By default, minimize and close hide the window. Use the tray menu to exit.
5. If a copy needs review, select it under **Synchronization** and use **Review changes**. Inspect files, commit or move edits, and reconcile divergent branches in your Git tool. Select the default branch before retrying. Default sync fetches and fast-forwards only. Push is opt-in in Settings and requires confirmation for each operation.
6. **Backup & recovery** accepts multiple roots. Choose a folder outside all working copies. Run **Back up all** after downloading or choose an interval in hours. Zero keeps all versions. Positive limits expire older verified bundles per destination and backup root after successful backup. Verify regularly. Compare shows Git reference differences. Restore clones to a new Restored-ID folder with the local bundle as its origin. Review it before reconnecting to GitHub.
7. **Reports & exports** writes seven inventory and history files to %LOCALAPPDATA%\RepoSync\Reports. Export a copy to a safe drive, especially backup-manifest.json. After reinstalling, recover a trusted manifest, reconnect GitHub, then review drive mappings. CSV and XLSX imports merge tags, category and unused owner/repository paths by known ID. They cannot restore a Git database.
8. Exit from the tray before installing a newer build over this version. Uninstall via Windows Installed apps. Keep personal files outside the program directory. The SQLite database, reports, backup roots, repositories and shared Git credentials survive uninstall. Disconnecting stops this app using an account. Revoke OAuth in GitHub or remove shared credentials separately if needed.

For portable use, copy the entire **dist\v1.10.0\RepoSync** directory to a writable folder and run **RepoSync.exe --portable**. Data is stored alongside it under Data. Disable startup before moving a portable folder. Windows credentials remain machine-specific.

## Data protection

RepoSync keeps one `RepoSync-recovery.json` in each download root, alongside the owner folders. Its authenticated encrypted payload includes repository names, branches, recent commit IDs, labels, download mappings and associated GitHub account identities. GitHub tokens remain in native secure storage. RepoSync stores a separate recovery key there and recreates missing files from its local library while running. Losing this key makes encrypted recovery files unreadable. Keep the original OS profile and secure store intact. Legacy plaintext inventories are upgraded on a successful snapshot.

After reinstalling on the same computer, open **Destinations → Recover download folder** and select the trusted root. RepoSync verifies each existing copy's marker, skips conflicts and offers to restart missing downloads. It reuses available device credentials and refreshes the associated accounts. Reconnect GitHub if access is missing, expired or revoked. Use **Synchronization → Sync selected** to restart pending copies. Interrupted clones start again from the beginning. Recovery encryption does not cover the repositories, SQLite database, reports or Git bundles. Keep separate backups.

Backups contain committed Git objects and references. They exclude working changes, ignored files, LFS payloads, separate submodule repositories and Git settings. Keep separate file backups. Reports, database and bundles can contain private information and are unencrypted. Use protected folders. Only import manifests from your own trusted backups. Only manage trusted checkouts and Git configurations. A removable volume ID helps match drives and does not authenticate media.

The app records ownership under .git\RepoSync-id and checks origin, volume and working state. Existing folder mappings cannot be adopted without the marker. Changing a mapping creates another clone and leaves the old files. A failed clone can leave a .RepoSync-* staging directory. Inspect before removing anything manually.

## Development

Use Windows x64, Python 3.14, Git for Windows the Windows .NET Framework C# compiler and NSIS 3. Qt supplies native dialogs and tray integration. SQLite WAL stores metadata and history. Git and browser sign-in run outside the UI thread. See src/connect.py, src/device.py and src/vault.py for the dialog, device grant and Windows credential handling.

Run from the project root in PowerShell.

~~~powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python src/app.py
python tests/catalog.py
python tests/device_flow.py
python tests/sidebar.py
python tests/public_ui.py
python tests/workspace_ui.py
python tests/integration.py
python tests/worker_test.py
python tests/automatic_test.py
python tests/background_test.py
python src/app.py --smoke
.\scripts\build.ps1
~~~

Optional network check: run `python tests/public_live.py` to search for and clone the public octocat/Hello-World example in a temporary folder. No pushes are attempted.

Each build stages the desktop app in a fresh versioned directory under dist and replaces the installer at dist\RepoSync-Setup.exe. Source modules are under src. app.py contains Qt views and actions, worker.py the queue and schedules, github.py the account catalog, sync.py Git safeguards, core.py storage and Windows helpers, backup.py bundle operations and reports.py import/export. scripts\Setup.cs contains the installer. The build uses PyInstaller in directory mode and packages it with the NSIS wizard in scripts/Branchport.nsi.

## Publishing a desktop release

Download the installer and SHA256SUMS.txt from [GitHub Releases](https://github.com/Subhan-Haider/RepoSync/releases). Compare the checksum with the output of `Get-FileHash .\RepoSync-Setup.exe -Algorithm SHA256` before installing.

1. Set VERSION to a new SemVer value, for example 1.10.0 or 1.10.0-beta.1. Add a matching heading such as `## 1.10.0 - Storage improvements` to CHANGELOG.md with user-facing release notes. The desktop app and Setup read the same version.
2. Run the tests above, `python tests/updates_test.py`, the build and `./scripts/verify-release.ps1`. Commit only reviewed source changes. Push main, then run the following in PowerShell.

~~~powershell
$tag = 'v' + (Get-Content VERSION -Raw).Trim()
git tag $tag
git push origin $tag
~~~

3. Check Desktop release in Actions. It tests and packages all three platforms before signing. It uploads Setup, both native archives, SHA256SUMS.txt, update.json and the detached .sig files to a draft before publication. A prerelease suffix selects the beta channel. Rerun a failed job for the same reviewed tag if unpublished. Use a fresh version for corrections. Keep release tags, workflow changes and repository write access restricted to trusted maintainers.
4. RepoSync_SIGNING_KEY is an Actions secret containing a base64 Ed25519 seed. Only its public key ships. Losing or replacing this secret requires a trusted transition release signed with the old key or a new manual installation. No Authenticode certificate is included. Windows may show Unknown publisher. The checksum alone does not authenticate a manual download.

## Software Updates

The automated installer below is for Windows.

Builds before 1.8 require a one-time manual upgrade. Exit from the tray first. Keep portable installs in their existing folder with Data intact and use --portable. Use the original distribution channel for MSI and MSIX updates. Under Settings → Software Updates, checks and full downloads default on, installation defaults to manual. Select automatic installation for tray idle or exit. With automatic downloads disabled, use **Download in Background** or **Update Now** to download the installer. Exit installation restarts the app. Remind Me Later defers automatic installation for a day. Stable excludes prereleases. Beta also accepts newer stable releases. Software updates use public GitHub releases and require no sign-in.

The Windows x64 PyInstaller package uses full HTTPS downloads. It has no blockmap support. The app authenticates a signed manifest and installer and checks SHA-256 before launch. Failed transfers restart from byte zero with backoff. Update history is in SQLite. Settings use a separate record in the existing items table with no destructive schema migration. Back up Data before upgrading.

Setup stages and smoke-tests beside the executable, waits for workers to stop before replacement, and retains the old binaries in .previous-* for recovery. See Updates/<version>/install.log under the data folder. A failed launch can roll back automatically. For a power loss during replacement or unconfirmed startup, exit all instances, preserve both folders and restore missing or previous program files from the matching .previous-* directory. Never replace Data or user projects. Old packages and previous binaries consume space until manually archived or removed after verification.

Keep build and dist out of Git. This private project uses the [Apache License 2.0](LICENSE).
