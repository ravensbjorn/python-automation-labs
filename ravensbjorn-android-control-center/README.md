# Ravensbjorn Android Control Center

**Version:** v1.0  
**Identity:** Ravensbjorn — Intelligent Speed

A Python terminal application for Android device management using ADB
and Fastboot.

## Features

- Android device detection
- Device information and diagnostics
- CPU, memory, battery and storage inspection
- APK and package management
- File transfers
- Reboot, recovery and bootloader operations
- Wireless ADB operations
- Shell, Logcat and process inspection
- Fastboot operations

## Requirements

- Python 3
- Android SDK Platform Tools: ADB and Fastboot
- A terminal supporting Python curses

The Linux application uses Python standard-library modules only.
No third-party Python packages are required.

## Install Android Platform Tools

Arch Linux / CachyOS:

    sudo pacman -S android-tools

Debian / Ubuntu:

    sudo apt install adb fastboot

Fedora:

    sudo dnf install android-tools

## Install Ravensbjorn

    chmod +x install.sh
    ./install.sh

## Run

    ravensbjorn-android-control-center

Or run directly:

    ./run.sh

## Connect your Android device

1. Enable Developer Options.
2. Enable USB debugging.
3. Connect your device.
4. Approve the debugging authorization prompt.
5. Launch Ravensbjorn.

Check the connection using:

    adb devices

## Troubleshooting

**Device not detected:** Check USB debugging, authorization and cable.

**ADB or Fastboot missing:** Install Android Platform Tools and ensure
they are available through PATH.

**Terminal display problems:** Use a terminal with working curses
support and sufficient dimensions.

## Safety

ADB and Fastboot can make significant changes to Android devices.
Review operations carefully before executing them.

## Platform support

Linux is the primary development environment. Other operating systems
may require additional compatibility work and testing.

## Release history

- v1.0 — Initial release.

---

**Ravensbjorn — Intelligent Speed.**


## Windows installation

**Experimental — not yet tested on Windows.**

1. Install Python 3 and Android SDK Platform Tools.
2. Ensure `adb` and `fastboot` are available in PATH.
3. Run `install.cmd` from this directory.
4. Launch using the generated `Ravensbjorn.cmd` file.

The installer creates an isolated Python environment and installs
`windows-curses` for terminal interface compatibility.
