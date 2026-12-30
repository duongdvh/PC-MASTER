<p align="right"><a href="./README.md"><img src="https://img.shields.io/badge/VN-Ti%E1%BA%BFng%20Vi%E1%BB%87t-138c78?style=for-the-badge" alt="Tiếng Việt"></a> <a href="./README.en.md"><img src="https://img.shields.io/badge/EN-English-355d91?style=for-the-badge" alt="English"></a></p>

# PC MASTER
<p align="center"><strong>Windows suite for application management, scheduling and PC monitoring.</strong></p>

<p align="center">[Website / Release](https://github.com/duongdvh/PC-MASTER/releases/latest) · [GitHub](https://github.com/duongdvh/PC-MASTER)</p>

<p align="center"><img src="docs/images/overview.svg" alt="PC MASTER" width="880"></p>

<p align="center"><sub>Concept illustration, not an app screenshot.</sub></p>

| Highlights | Details |
|---|---|
| 01 | App management |
| 02 | Task scheduling |
| 03 | Windows installer |

---


Windows suite for application management, scheduling and PC monitoring.

## Features

- App management
- Task scheduling
- Windows installer

## Getting started

Visit [the release page](https://github.com/duongdvh/PC-MASTER/releases/latest) to get the Windows installer.

See [the detailed documentation](README.md) for complete setup, safety and configuration notes.


---

## Windows installation

The easiest option is to download a release:

1. Open the [latest release](https://github.com/duongdvh/PC-MASTER/releases/latest).
2. Under **Assets**, download `PC-MASTER-Setup.exe` and run the installer.
3. Optionally use the standalone `PC-MASTER.exe` instead of installing.

The application is currently unsigned, so Windows SmartScreen may display a warning. Only download from the official release page; do not disable Windows security to run an untrusted copy.

## Features

- **System scheduling:** shutdown, restart, hibernate, turn off the display or disconnect networking, with warnings and cancellation options.
- **Application management:** inspect processes, memory use and runtime; close apps or schedule closing.
- **App blocking and workspaces:** manage app restrictions and groups of work applications.
- **PC monitoring:** CPU, RAM, battery, network and disk activity.
- **Windows utilities:** startup programs, temporary file cleanup and built-in maintenance shortcuts.

Some operations need Windows administrator permissions. Save your work before scheduling shutdown or maintenance.

## Run from source

Requires Python 3.10 or newer. In PowerShell:

```powershell
git clone https://github.com/duongdvh/PC-MASTER.git
cd PC-MASTER
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
py .\Duong.py
```

## Uninstall and exit

Remove the installed application from Windows **Settings → Apps** or **Control Panel → Programs and Features**. The uninstaller may offer to delete configuration and logs in `%APPDATA%\PCMaster`; keep these if planning to reinstall. The portable EXE can simply be removed after closing it. Closing the window may offer to exit fully or minimize to the system tray.

## Releases

GitHub Actions packages the Windows executable and installer, generates SHA-256 checksums and attaches files to Releases. Updates are not automatically installed inside the application.

