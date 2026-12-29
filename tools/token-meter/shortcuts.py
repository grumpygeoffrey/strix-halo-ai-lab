"""Per-user shortcuts only. Never remove state or source files."""

import argparse
import os
import subprocess
import sys
from pathlib import Path

SCRIPT = r"""
$ErrorActionPreference='Stop'
$folder = switch ($env:METER_FOLDER) {
 'Desktop' {[Environment]::GetFolderPath('Desktop')}
 'Startup' {[Environment]::GetFolderPath('Startup')}
 default {$env:METER_FOLDER}
}
if (!(Test-Path -LiteralPath $folder -PathType Container)) {throw 'No shortcut directory'}
$path = Join-Path $folder 'Local AI Token Meter.lnk'
$ws = New-Object -ComObject WScript.Shell
$arguments = '-I -B "' + $env:METER_APP + '"'
if (Test-Path -LiteralPath $path) {
 $old = $ws.CreateShortcut($path)
 if ($old.Arguments -ne $arguments -or $old.Description -ne 'Local AI Token Meter / user shortcut') {throw 'Not our shortcut'}
 if ($env:METER_ACTION -eq 'remove') {Remove-Item -LiteralPath $path -ErrorAction Stop}
}
if ($env:METER_ACTION -eq 'install') {
 $link = $ws.CreateShortcut($path)
 $link.TargetPath = $env:METER_EXE
 $link.Description = 'Local AI Token Meter / user shortcut'
 $link.Arguments = $arguments
 $link.WorkingDirectory = Split-Path -Parent $env:METER_APP
 $link.Save()
 $actual = $ws.CreateShortcut($path)
 if ($actual.Arguments -ne $arguments -or $actual.TargetPath -ne $env:METER_EXE) {throw 'Readback failed'}
} elseif (Test-Path -LiteralPath $path) {throw 'Removal failed'}
"""


def link(folder, install):
    exe = Path(sys.executable).with_name("pythonw.exe")
    app = Path(__file__).resolve().with_name("widget.pyw")
    if install:
        import tkinter  # noqa: F401 - verify Tk before writing a shortcut

        if not exe.is_file() or not app.is_file():
            raise FileNotFoundError("Python with Tk and widget.pyw required")
    env = dict(
        os.environ,
        METER_EXE=str(exe),
        METER_APP=str(app),
        METER_FOLDER=str(folder),
        METER_ACTION="install" if install else "remove",
    )
    shell = (
        Path(os.environ["SystemRoot"])
        / "System32/WindowsPowerShell/v1.0/powershell.exe"
    )
    result = subprocess.run(
        [str(shell), "-NoProfile", "-NonInteractive", "-Command", SCRIPT],
        env=env,
        capture_output=True,
        timeout=25,
    )
    if result.returncode:
        raise RuntimeError(
            "Check PowerShell availability and conflicting shortcuts. No unrelated shortcut will be replaced."
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["install", "uninstall"])
    parser.add_argument(
        "--startup", action="store_true", help="Also start the widget at sign-in"
    )
    args = parser.parse_args()
    add = args.action == "install"
    link("Desktop", add)
    if args.startup or not add:
        link("Startup", add)
    print("Shortcut action verified:", args.action)
