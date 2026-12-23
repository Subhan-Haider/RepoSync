# RepoSync Windows MSI

Build the Windows desktop bundle with scripts/build.ps1, then run the following from the project root with WiX Toolset 3.14.1 binaries.

```powershell
python scripts/build-msi.py dist/v1.10.0/Branchport build/wix314
```

Windows Installer displays RepoSync and S. Tech Studio. The MSI installs the existing Branchport desktop payload in Program Files and creates a RepoSync Start menu shortcut. Git for Windows with Credential Manager remains a separate prerequisite.

Partner Center assigns the following identity for an MSIX manifest. MSI uses a separate Windows Installer upgrade code.

| Field | Value |
| --- | --- |
| Identity Name | SubhanStore.RepoSync |
| Identity Publisher | CN=033AC539-6559-4258-97EB-6268BC2B6B91 |
| PublisherDisplayName | S. Tech Studio |
| Store ID | 9N8DHCCD5FPS |

Before Store submission, follow the [Microsoft Store MSI/EXE requirements](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msi/app-package-requirements) for code signatures, silent installation, and a versioned direct HTTPS download.
