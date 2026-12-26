# PC MASTER

PC MASTER is a Windows desktop utility built with Python and CustomTkinter. It brings the app's existing system timer, process management, focus blocking, workspace launcher, hardware monitoring, and maintenance tools into one window.

## Requirements

- Windows 10 or Windows 11
- Python 3.10 or newer
- Administrator access is needed for some Windows maintenance actions

## Run from source

Open PowerShell in this folder and run:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
py .\Duong.py
```

The app no longer installs packages by itself at startup. Install the listed packages once in the virtual environment so launch errors are clear and repeatable.

## Data and privacy

Settings and activity logs are saved under `%APPDATA%\PCMaster`, outside the source folder. The activity logger records process names when that existing option is enabled. Review and remove local logs before sharing diagnostic files.

The project is intended for Windows. Screen brightness, audio controls, tray behavior, and a few maintenance commands depend on the device, Windows configuration, or optional package support.

When running on battery, the current monitor automatically hibernates the PC at 15% battery while unplugged. Review this behavior before using the app on a device where automatic hibernation could interrupt work.

## GitHub setup

The README and `.gitignore` are already included here. When creating the GitHub repository, turn off GitHub's README option and do not create another `.gitignore`; this keeps the remote empty so the first push works cleanly. Leave the license unset until you decide how others may reuse the code. Choose public visibility only if you are comfortable sharing the source and have removed personal data. Never commit passwords, tokens, private logs, or local settings.

To publish this folder after creating an empty GitHub repository, use the repository URL shown by GitHub:

```powershell
git init
git add Duong.py README.md requirements.txt .gitignore
git commit -m "Initial PC MASTER release"
git branch -M main
git remote add origin https://github.com/OWNER/REPOSITORY.git
git push -u origin main
```

Replace `OWNER` and `REPOSITORY` with the values from your GitHub repository. GitHub Releases and automatic in-app updating are not configured by these source files; those require a separate release/update implementation.