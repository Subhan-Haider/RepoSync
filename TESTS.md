# Branchport verification and scope

## Passed on this Windows machine

- 1.2.0 used a disposable random credential to verify native Windows Credential Manager write, read and deletion. Offline tests covered pending requests, slow-down, rate-limit retry, cancellation, denial, expiry, browser target validation, profile verification, installed-repository enumeration, dialog retry and database token exclusion. GitHub returned device_flow_disabled on the live device request. A real user grant and private Git transfer remain unverified.

- Version 1.1.0 live anonymous checks used GitHub search, URL lookup, a full clone of octocat/Hello-World, original origin verification and switching to octocat-patch-1 and back. A separate live query returned 25 results using Python, the developer-tools topic and minimum stars.
- Offline Qt regression checks exercised search results, library import without an account, category filters, favorites, public CSV and Excel entries, invalid URL rejection, private access rejection and the import push guard. A two-copy local test detected one new commit without merging, then applied it to both copies.
- The 1.1.0 desktop has ten pages. The previous nine-page smoke run below describes the original release.

- Real local Git repositories in temporary folders. Two destination clones, incremental fetch and fast-forward, dirty file protection, unpublished commits, diverged histories, wrong branch, Git bundle creation, restore to a separate folder, corrupted bundle rejection, CSV and XLSX export and re-import. Git's shell required execution outside the restricted sandbox.
- Background worker with real local Git, controlled volume inventory and a local origin. Pause, duplicate suppression, scheduled backup, simulated disconnection, reconnection and automatic pull passed.
- Live Windows volume enumeration detected the C drive. No removable device was present.
- Offline GitHub API fixtures spanning 105 repositories checked pagination, rename by stable ID and retention after lost access. These fixtures exist only in tests.
- Native Windows Qt smoke run instantiated all nine pages. Dashboard text rendered correctly in the native renderer. The offscreen plugin lacked fonts.
- Built the unsigned x64 desktop distribution and .NET installer. Used Setup /extract to unpack the embedded payload into a separate build directory. Launched that executable with --smoke. Both exited with code 0. All seven report files appeared.

## Implemented but awaiting end-to-end validation

- Real OAuth sign-in, multi-account selection, private and organization access, access changes, GitHub rate limits, authenticated network transfers and opt-in pushes. No user account was connected and no changes were published.
- Physical USB removal mid-transfer and changing drive letters. The app checks mount identity between operations. An in-flight Git process can fail and wait for its timeout before retry.
- Installed shortcuts, startup entry, interactive tray notifications, Git prerequisite installation, upgrades and uninstall. Extraction testing does not exercise registry changes.
- Very large catalogs, crash recovery, retention pruning, configuration recovery after Windows reinstall and multi-drive backup failure handling need additional tests. Keep independent backups.

## Remaining work and limitations

- Polling only. No webhook listener, exact clock-time schedules, bandwidth control, customizable Git executable or automatic online updater. Updating means running a newer installer.
- A single worker serializes transfers. Progress is per queued item. Catalog refresh uses full paginated scans. Transient sync errors retry on the next scheduled pass. A pending or interrupted sync can be rediscovered from destination state. The entire queue is not durable.
- Conflict inspection shows status, diff statistics and commit differences. Complete merges in an external Git tool. Releases open on GitHub. No embedded merge editor or release browser.
- Dashboard storage is an estimate from GitHub size metadata. Duplicate filtering counts configured copies. There is no filesystem-wide duplicate scan or historical storage chart.
- Backup comparisons show references only. Backups are Git history snapshots. A missing bundle is detected on verification or restore. No full filesystem snapshot, encryption or automatic integrity scrub.
- Restore configuration merges trusted catalog, path and backup records. It does not migrate credentials, history or preferences. Reformatting a drive changes its GUID and may require new mappings.
- Git and Credential Manager are external prerequisites. OAuth grants are managed by Git Credential Manager. The app does not enforce read-only OAuth scopes. Distribution signing, third-party licensing review and an independent security review are pending.
