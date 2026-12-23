# Windows upgrade verification for v1.8.3

[Release build](https://github.com/Subhan-Haider/Branchport/actions/runs/51254580502) passed. The v1.8.1 and v1.8.2 packaging checks failed before publication. The local v1.8.0 development bundle needed the native CFFI module added before this test.

## Reproduce with two isolated Windows x64 portable libraries

1. Copy the older program into two empty test directories. Launch each with --portable --tray and a separate process-scoped LOCALAPPDATA. Use a connected account with read access to the private release repository. Do not copy credentials. Turn on automatic checks, downloads and installation at tray idle. Record a test setting, history entry, a local file and an imported working copy. Use a test account or protect the test folders as private data.
2. Start the old app after the new tag has published. Check the versioned Updates directory and SQLite Update events. During installer handoff, queue a normal saved Sync task for the imported destination. Verify on restart that the stored task completes, Settings shows the expected version, and the notification history contains version and installed events.
3. Repeat while holding the older Branchport.exe open without Windows delete sharing. Release the handle after the rollback event. Verify the previous binary opens, automatic installation is paused, and settings and data survive.
4. Run SQLite integrity_check on each test library and verify the marker file, history, working copy and account. Quit only the test instances.

Both runs used the real private release and a public octocat/Hello-World Git clone. The first installed 1.8.3, restarted, reported Sync OK and then reported Up to date. The second restored 1.8.0 after a sharing violation. Both libraries passed integrity checks. In-app notifications were checked with desktop alerts muted. This exercise did not test the managed-install registry path, a power cut or Windows toast delivery.
