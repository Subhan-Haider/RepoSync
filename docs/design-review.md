# Desktop design review and implementation plan

## Research

This review uses official interface tours, annotated screenshots and documentation. It does not assume hands-on access to the other desktop clients.

| Reference | Pattern applied to Branchport |
| --- | --- |
| [Linear Inbox](https://linear.app/docs/inbox) | Keep a persistent inbox with actionable selection, read state and quiet delivery. |
| [GitHub Desktop](https://docs.github.com/en/desktop/making-changes-in-a-branch/viewing-the-branch-history-in-github-desktop) | Keep the selected repository visible when going from a list to details and history. |
| [Raycast action panel](https://manual.raycast.com/action-panel) | Search actions and show the primary keyboard action. |
| [Notion sidebar](https://www.notion.com/help/navigate-with-the-sidebar) | Make navigation collapsible and keep search reachable. |
| [Windows 11 File Explorer](https://support.microsoft.com/en-gb/windows/experience/fileexplorer/file-explorer-in-windows) | Use native folder browsing and contextual file commands. |
| [PowerToys](https://learn.microsoft.com/windows/powertoys/command-palette/overview) and [VS Code](https://code.visualstudio.com/docs/editing/getting-started/userinterface) | A shortcut should open a searchable list from any workspace. |
| [Fork repository manager](https://git-fork.com/images/carousel/carousel_repomanagerWin1.jpg) and [GitKraken](https://help.gitkraken.com/gitkraken-desktop/interface/) | Dense lists, contextual operations and a separate detail view keep long paths readable. |
| [FreeFileSync](https://freefilesync.org/manual.php) and [Veeam history](https://helpcenter.veeam.com/docs/vbr/userguide/vbr_ui.html) | Distinguish checking from applying changes. Keep durable history separate from alerts. |

## Baseline audit

Captured all ten existing views at 1080 × 700 in an isolated library. Reviewed the table delegates, device flow, import preview, branch picker, profile, background and automatic download dialogs, confirmations, tray, worker, native file pickers and command paths in source.

- Dashboard gives four bordered metrics and an empty language panel priority over actionable work. Sidebar repeats version information and lacks a keyboard entry point.
- Repository search rebuilds and scans cells on every refresh. Bulk actions compete with navigation. Descriptions, paths and source details often require horizontal scrolling. Publishing is split between releases and a confirmed push. There is no dedicated details or publishing page.
- Explore needs clearer loading and failure feedback. Authentication uses fixed geometry and a local light border. Download settings lack a fast folder-drop interaction.
- Sync, backup, USB and destinations need direct row actions. Mount IDs dominate drive information. Recovery and manual push must retain safeguards.
- Reports exposes a long path but little information about generated files. History requires a mouse double-click. The old notification view is a transient log filter. Tray messages cannot route to the affected row.
- Settings brings together unrelated options with different save behavior. Minimum window size, low contrast muted labels, fixed heights, overlapping focus states and repeated color literals make scaling harder.

## Plan before implementation

1. Consolidate palette, focus, type, spacing, form and table rules. Compact the shell, persist layout and make small displays scroll safely.
2. Add command search, collapsed navigation, retained column widths, actionable rows, clearer empty and progress states. Keep existing shortcuts and page order.
3. Flatten dashboard metrics and improve the work views. Add repository details and a publishing dialog using the existing confirmed Git and release workflows.
4. Connect the notification bell, settings, native Windows actions and persistent searchable history to the worker. Keep quiet hours independent of inbox history.
5. Exercise views at multiple dimensions and scale factors. Compare captures, run isolated Git and Windows integration tests, package and smoke-test before merging. Avoid changing real GitHub data during UI tests.

## Results and limitations

Captured the ten pages before and after, plus notification preferences, inbox, quick search, repository details and publishing dialogs. Tested light and dark themes at two window sizes and Qt scale factors of 1.5 and 2.0. The shell scrolls on smaller displays. Windows native display scaling and screen-reader behavior still depend on the host configuration.

The Windows toast sender was verified against Windows notification history. Toast actions route to the running desktop process. After a full exit, Windows can retain notifications but activating them may require reopening Branchport manually. Release checks require an authorized account with access to the private Branchport repository. The GitHub and Windows permissions remain unchanged.
