<div align="right">
  <a href="README.md"><img src="https://img.shields.io/badge/Tiếng_Việt-red" alt="Tiếng Việt"></a>
  <a href="README.en.md"><img src="https://img.shields.io/badge/English-blue" alt="English"></a>
</div>

# PC MASTER

Windows application management, scheduling and PC monitoring suite.


## Demo

<p align="center"><img src="docs/images/overview.svg" width="880" alt="PC MASTER"></p>

Concept illustration, not a screenshot.

[Open demo / view releases](https://github.com/duongdvh/PC-MASTER/releases)

## Table of contents

- [Introduction](#introduction)
- [Features](#features)
- [Technology](#technology)
- [System requirements and installation](#system-requirements-and-installation)
- [Usage](#usage)
- [Configuration](#configuration)
- [Directory structure](#directory-structure)
- [Testing](#testing)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [FAQ](#faq)
- [License and contact](#license-and-contact)

## Introduction

For Windows users managing applications and system tasks from one interface.

## Features

- Schedule shutdown, restart, hibernate, display/network actions with warnings/cancel.
- Inspect processes, close apps, workspace groups and app restrictions.
- CPU, RAM, battery, network, disk, startup and maintenance shortcuts.

## Technology

Python, CustomTkinter, psutil, PyInstaller, Inno Setup.

## System requirements and installation

Windows, Python 3.10+ for source. Download Setup or EXE from Releases when available; unsigned app, use official repo only. PowerShell:

```powershell
git clone https://github.com/duongdvh/PC-MASTER.git
cd PC-MASTER
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe .\Duong.py
```

## Usage

Choose a feature in the UI. Save work before shutdown or closing apps. Some actions require admin privileges. Closing the window may offer exit or tray minimization.

## Configuration

Configuration/logs under `%APPDATA%\PCMaster`; uninstall may offer keep/delete. No in-app automatic update; use Releases.

## Directory structure

- `Duong.py`
- `requirements.txt`
- `requirements-build.txt`
- `installer/`
- `.github/workflows/build-windows.yml`

## Testing

Open the UI on desktop and mobile, exercise the primary flow, inspect console and asset paths.

## Roadmap

[CẦN BỔ SUNG] — official roadmap not confirmed.

## Contributing

Dedicated `CONTRIBUTING.md`: [CẦN BỔ SUNG]. Open an issue or PR, keep the scope focused, verify changes and do not commit tokens or private data.

## FAQ

**Uninstall?** Windows Settings → Apps; for portable EXE, exit then delete it. Do not disable Windows Security for untrusted builds.

## License and contact

See the terms and scope in the [existing LICENSE](LICENSE). This documentation does not modify licensing or asset rights.

Repository owner / contact: [@duongdvh](https://github.com/duongdvh). Report issues via [Issues](https://github.com/duongdvh/PC-MASTER/issues).

**Detailed documentation before standardization:** [README.en.md](https://github.com/duongdvh/PC-MASTER/blob/7214540b9a76d4afb42192cd8e4dad21d3791e7d/README.en.md). Retained for advanced instructions and prior conventions; recheck against current source.
