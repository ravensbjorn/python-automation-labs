
#!/usr/bin/env python3
"""
RAVENSBJORN ANDROID CONTROL CENTER by manuel prime
Version: 1.0 Starting Edition

Terminal interface for Android Debug Bridge (ADB) and Fastboot.
Dependencies: Python 3 standard library, adb, fastboot.
"""

import curses
import subprocess
import shutil
import os
import re
import sys
import textwrap


APP_NAME = "RAVENSBJORN ANDROID CONTROL CENTER"
VERSION = "1.0"


# ---------------------------------------------------------
# COMMAND EXECUTION
# ---------------------------------------------------------

def run_command(command, timeout=30):
    """Run a command safely without invoking a shell."""

    if isinstance(command, str):
        command = [command]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout,
            check=False
        )

        output = result.stdout or ""
        error = result.stderr or ""

        if error.strip():
            output += "\n" + error

        return result.returncode, output.strip()

    except subprocess.TimeoutExpired:
        return 124, "Command timed out."

    except FileNotFoundError:
        return 127, f"Command not found: {command[0]}"

    except PermissionError:
        return 126, "Permission denied while running command."

    except OSError as exc:
        return 1, f"Operating system error: {exc}"


def tool_available(tool):
    return shutil.which(tool) is not None


def check_tools():
    missing = []

    for tool in ("adb", "fastboot"):
        if not tool_available(tool):
            missing.append(tool)

    return missing


# ---------------------------------------------------------
# DEVICE DISCOVERY
# ---------------------------------------------------------

def discover_adb():
    code, output = run_command(["adb", "devices", "-l"])

    devices = []

    if code != 0:
        return devices, output

    for line in output.splitlines():
        line = line.strip()

        if not line or line.startswith("List of devices"):
            continue

        parts = line.split()

        if len(parts) < 2:
            continue

        serial = parts[0]
        state = parts[1]

        details = " ".join(parts[2:])

        devices.append({
            "serial": serial,
            "state": state,
            "details": details
        })

    return devices, output


def discover_fastboot():
    code, output = run_command(["fastboot", "devices", "-l"])

    devices = []

    if code != 0:
        return devices, output

    for line in output.splitlines():
        parts = line.split()

        if not parts:
            continue

        devices.append({
            "serial": parts[0],
            "details": " ".join(parts[1:])
        })

    return devices, output


def select_adb_device(stdscr):
    devices, error = discover_adb()

    usable = [
        device for device in devices
        if device["state"] == "device"
    ]

    if not usable:
        message = "No authorized ADB device found."

        if devices:
            message += "\n\nDetected devices:\n"

            for device in devices:
                message += (
                    f"\n{device['serial']} - {device['state']}"
                )

        elif error:
            message += "\n\n" + error

        show_message(stdscr, message)
        return None

    if len(usable) == 1:
        return usable[0]["serial"]

    options = [
        f"{device['serial']}  [{device['details']}]"
        for device in usable
    ]

    selected = select_from_list(
        stdscr,
        "SELECT ADB DEVICE",
        options
    )

    if selected is None:
        return None

    return usable[selected]["serial"]


# ---------------------------------------------------------
# TERMINAL UI HELPERS
# ---------------------------------------------------------

def safe_addstr(stdscr, y, x, value, attr=0):
    """Write text without crashing on terminal boundaries."""

    height, width = stdscr.getmaxyx()

    if y < 0 or y >= height or x < 0 or x >= width:
        return

    available = max(0, width - x - 1)

    if available == 0:
        return

    try:
        stdscr.addnstr(
            y,
            x,
            str(value),
            available,
            attr
        )
    except curses.error:
        pass


def draw_header(stdscr, subtitle=""):
    stdscr.erase()

    height, width = stdscr.getmaxyx()

    title = f"{APP_NAME}  v{VERSION}"

    safe_addstr(stdscr, 1, 2, title, curses.A_BOLD)

    safe_addstr(
        stdscr,
        2,
        2,
        "INTELLIGENT SPEED | ANDROID SYSTEM CONTROL",
        curses.A_DIM
    )

    if subtitle:
        safe_addstr(stdscr, 4, 2, subtitle, curses.A_BOLD)

    try:
        stdscr.hline(5, 2, curses.ACS_HLINE, max(1, width - 4))
    except curses.error:
        pass


def show_message(stdscr, message, title="RAVENSBJORN"):
    draw_header(stdscr, title)

    height, width = stdscr.getmaxyx()

    lines = []

    for original in str(message).splitlines():
        if not original:
            lines.append("")
            continue

        lines.extend(
            textwrap.wrap(
                original,
                width=max(20, width - 6),
                replace_whitespace=False,
                drop_whitespace=True
            )
        )

    visible = max(1, height - 9)

    for index, line in enumerate(lines[:visible]):
        safe_addstr(stdscr, 7 + index, 3, line)

    safe_addstr(
        stdscr,
        height - 2,
        2,
        "Press any key to return...",
        curses.A_DIM
    )

    stdscr.refresh()
    stdscr.getch()


def show_output(stdscr, title, output):
    """Display command output with simple scrolling."""

    lines = []

    height, width = stdscr.getmaxyx()

    for original in str(output).splitlines():
        if not original:
            lines.append("")
            continue

        lines.extend(
            textwrap.wrap(
                original,
                width=max(20, width - 6),
                replace_whitespace=False,
                drop_whitespace=True
            )
        )

    if not lines:
        lines = ["No output returned."]

    offset = 0

    while True:
        draw_header(stdscr, title)

        height, width = stdscr.getmaxyx()
        visible = max(1, height - 9)

        for index, line in enumerate(
            lines[offset:offset + visible]
        ):
            safe_addstr(stdscr, 7 + index, 3, line)

        footer = (
            f"Lines {offset + 1}-"
            f"{min(offset + visible, len(lines))} "
            f"of {len(lines)}"
        )

        safe_addstr(stdscr, height - 3, 2, footer, curses.A_DIM)

        safe_addstr(
            stdscr,
            height - 2,
            2,
            "UP/DOWN: Scroll | Q/ENTER: Return",
            curses.A_DIM
        )

        stdscr.refresh()

        key = stdscr.getch()

        if key in (ord("q"), ord("Q"), 10, 13, 27):
            break

        elif key == curses.KEY_DOWN:
            offset = min(
                max(0, len(lines) - visible),
                offset + 1
            )

        elif key == curses.KEY_UP:
            offset = max(0, offset - 1)

        elif key == curses.KEY_NPAGE:
            offset = min(
                max(0, len(lines) - visible),
                offset + visible
            )

        elif key == curses.KEY_PPAGE:
            offset = max(0, offset - visible)


def get_input(stdscr, prompt, default=""):
    draw_header(stdscr, "INPUT")

    height, width = stdscr.getmaxyx()

    safe_addstr(stdscr, 8, 3, prompt)

    if default:
        safe_addstr(stdscr, 10, 3, f"Default: {default}")

    safe_addstr(stdscr, 12, 3, "> ")

    try:
        curses.echo()
        curses.curs_set(1)

        stdscr.move(12, 5)
        stdscr.refresh()

        raw = stdscr.getstr(12, 5, max(1, width - 8))

        value = raw.decode("utf-8", errors="replace").strip()

    except curses.error:
        value = ""

    finally:
        try:
            curses.noecho()
            curses.curs_set(0)
        except curses.error:
            pass

    return value if value else default


def select_from_list(stdscr, title, options):
    if not options:
        show_message(stdscr, "There are no available options.")
        return None

    selected = 0
    offset = 0

    while True:
        draw_header(stdscr, title)

        height, width = stdscr.getmaxyx()
        visible = max(1, height - 10)

        if selected < offset:
            offset = selected

        if selected >= offset + visible:
            offset = selected - visible + 1

        for index, option in enumerate(
            options[offset:offset + visible]
        ):
            actual = offset + index

            attr = (
                curses.A_REVERSE | curses.A_BOLD
                if actual == selected
                else curses.A_NORMAL
            )

            safe_addstr(
                stdscr,
                7 + index,
                3,
                option,
                attr
            )

        safe_addstr(
            stdscr,
            height - 2,
            2,
            "UP/DOWN: Select | ENTER: Confirm | Q: Cancel",
            curses.A_DIM
        )

        stdscr.refresh()

        key = stdscr.getch()

        if key in (ord("q"), ord("Q"), 27):
            return None

        elif key == curses.KEY_UP:
            selected = (selected - 1) % len(options)

        elif key == curses.KEY_DOWN:
            selected = (selected + 1) % len(options)

        elif key in (10, 13, curses.KEY_ENTER):
            return selected


def confirm(stdscr, question):
    answer = select_from_list(
        stdscr,
        question,
        ["No", "Yes"]
    )

    return answer == 1


def run_and_display(stdscr, command, title, timeout=30):
    code, output = run_command(command, timeout)

    result = (
        f"Exit code: {code}\n\n"
        f"{output or 'No output returned.'}"
    )

    show_output(stdscr, title, result)


# ---------------------------------------------------------
# DEVICE INFORMATION
# ---------------------------------------------------------

def device_overview(stdscr):
    serial = select_adb_device(stdscr)

    if not serial:
        return

    commands = [
        ("Model", ["adb", "-s", serial, "shell", "getprop", "ro.product.model"]),
        ("Manufacturer", ["adb", "-s", serial, "shell", "getprop", "ro.product.manufacturer"]),
        ("Android version", ["adb", "-s", serial, "shell", "getprop", "ro.build.version.release"]),
        ("SDK version", ["adb", "-s", serial, "shell", "getprop", "ro.build.version.sdk"]),
        ("Device name", ["adb", "-s", serial, "shell", "getprop", "ro.product.device"]),
        ("Build ID", ["adb", "-s", serial, "shell", "getprop", "ro.build.display.id"]),
    ]

    output = [f"DEVICE SERIAL: {serial}", ""]

    for label, command in commands:
        code, value = run_command(command)

        output.append(
            f"{label}: {value if code == 0 and value else 'Unavailable'}"
        )

    show_output(stdscr, "DEVICE OVERVIEW", "\n".join(output))


def device_battery(stdscr):
    serial = select_adb_device(stdscr)

    if serial:
        run_and_display(
            stdscr,
            ["adb", "-s", serial, "shell", "dumpsys", "battery"],
            "BATTERY INFORMATION"
        )


def device_storage(stdscr):
    serial = select_adb_device(stdscr)

    if serial:
        run_and_display(
            stdscr,
            ["adb", "-s", serial, "shell", "df", "-h"],
            "DEVICE STORAGE"
        )


def device_memory(stdscr):
    serial = select_adb_device(stdscr)

    if serial:
        run_and_display(
            stdscr,
            ["adb", "-s", serial, "shell", "cat", "/proc/meminfo"],
            "DEVICE MEMORY"
        )


def device_cpu(stdscr):
    serial = select_adb_device(stdscr)

    if serial:
        run_and_display(
            stdscr,
            ["adb", "-s", serial, "shell", "cat", "/proc/cpuinfo"],
            "DEVICE CPU INFORMATION"
        )


# ---------------------------------------------------------
# ADB DEVICE OPERATIONS
# ---------------------------------------------------------

def list_adb_devices(stdscr):
    run_and_display(
        stdscr,
        ["adb", "devices", "-l"],
        "CONNECTED ADB DEVICES"
    )


def reboot_device(stdscr):
    serial = select_adb_device(stdscr)

    if not serial:
        return

    if confirm(stdscr, "REBOOT THIS DEVICE?"):
        run_and_display(
            stdscr,
            ["adb", "-s", serial, "reboot"],
            "DEVICE REBOOT"
        )


def reboot_recovery(stdscr):
    serial = select_adb_device(stdscr)

    if not serial:
        return

    if confirm(stdscr, "REBOOT INTO RECOVERY?"):
        run_and_display(
            stdscr,
            ["adb", "-s", serial, "reboot", "recovery"],
            "RECOVERY REBOOT"
        )


def reboot_bootloader(stdscr):
    serial = select_adb_device(stdscr)

    if not serial:
        return

    if confirm(stdscr, "REBOOT INTO BOOTLOADER?"):
        run_and_display(
            stdscr,
            ["adb", "-s", serial, "reboot", "bootloader"],
            "BOOTLOADER REBOOT"
        )


def install_apk(stdscr):
    serial = select_adb_device(stdscr)

    if not serial:
        return

    path = get_input(stdscr, "Enter the full path to the APK file:")

    if not path:
        return

    path = os.path.abspath(os.path.expanduser(path))

    if not os.path.isfile(path):
        show_message(stdscr, "APK file does not exist.")
        return

    run_and_display(
        stdscr,
        ["adb", "-s", serial, "install", "-r", path],
        "APK INSTALLATION",
        timeout=180
    )


def uninstall_package(stdscr):
    serial = select_adb_device(stdscr)

    if not serial:
        return

    package = get_input(stdscr, "Enter package name to uninstall:")

    if not package:
        return

    if not confirm(stdscr, f"UNINSTALL PACKAGE {package}?"):
        return

    run_and_display(
        stdscr,
        ["adb", "-s", serial, "uninstall", package],
        "PACKAGE UNINSTALL",
        timeout=90
    )


def list_packages(stdscr):
    serial = select_adb_device(stdscr)

    if serial:
        run_and_display(
            stdscr,
            ["adb", "-s", serial, "shell", "pm", "list", "packages", "-3"],
            "THIRD-PARTY PACKAGES"
        )


def force_stop_package(stdscr):
    serial = select_adb_device(stdscr)

    if not serial:
        return

    package = get_input(stdscr, "Enter package name:")

    if package:
        run_and_display(
            stdscr,
            ["adb", "-s", serial, "shell", "am", "force-stop", package],
            "FORCE STOP PACKAGE"
        )


def launch_package(stdscr):
    serial = select_adb_device(stdscr)

    if not serial:
        return

    package = get_input(stdscr, "Enter package name:")

    if package:
        run_and_display(
            stdscr,
            [
                "adb", "-s", serial,
                "shell", "monkey",
                "-p", package,
                "-c", "android.intent.category.LAUNCHER",
                "1"
            ],
            "LAUNCH APPLICATION"
        )


# ---------------------------------------------------------
# FILE TRANSFER
# ---------------------------------------------------------

def push_file(stdscr):
    serial = select_adb_device(stdscr)

    if not serial:
        return

    local_path = get_input(stdscr, "Enter local file path:")

    if not local_path:
        return

    local_path = os.path.abspath(os.path.expanduser(local_path))

    if not os.path.isfile(local_path):
        show_message(stdscr, "Local file does not exist.")
        return

    remote_path = get_input(
        stdscr,
        "Enter destination path on Android:",
        "/sdcard/Download/"
    )

    run_and_display(
        stdscr,
        ["adb", "-s", serial, "push", local_path, remote_path],
        "PUSH FILE TO DEVICE",
        timeout=180
    )


def pull_file(stdscr):
    serial = select_adb_device(stdscr)

    if not serial:
        return

    remote_path = get_input(
        stdscr,
        "Enter Android file path:"
    )

    if not remote_path:
        return

    local_path = get_input(
        stdscr,
        "Enter local destination path:",
        os.path.expanduser("~/Downloads/")
    )

    local_path = os.path.abspath(os.path.expanduser(local_path))

    run_and_display(
        stdscr,
        ["adb", "-s", serial, "pull", remote_path, local_path],
        "PULL FILE FROM DEVICE",
        timeout=180
    )


# ---------------------------------------------------------
# ADB NETWORKING
# ---------------------------------------------------------

def wireless_pair(stdscr):
    address = get_input(
        stdscr,
        "Enter pairing address (IP:PORT):"
    )

    if not address:
        return

    code = get_input(stdscr, "Enter wireless pairing code:")

    if not code:
        return

    run_and_display(
        stdscr,
        ["adb", "pair", address, code],
        "WIRELESS ADB PAIRING",
        timeout=45
    )


def wireless_connect(stdscr):
    address = get_input(
        stdscr,
        "Enter device IP address and port:"
    )

    if address:
        run_and_display(
            stdscr,
            ["adb", "connect", address],
            "WIRELESS ADB CONNECTION",
            timeout=30
        )


def wireless_disconnect(stdscr):
    address = get_input(
        stdscr,
        "Enter IP:PORT, or leave blank to disconnect all:",
        ""
    )

    if address:
        command = ["adb", "disconnect", address]
    else:
        command = ["adb", "disconnect"]

    run_and_display(
        stdscr,
        command,
        "WIRELESS ADB DISCONNECTION"
    )


def tcpip_mode(stdscr):
    serial = select_adb_device(stdscr)

    if not serial:
        return

    port = get_input(stdscr, "Enter TCP port:", "5555")

    if not port.isdigit() or not 1 <= int(port) <= 65535:
        show_message(stdscr, "Invalid TCP port.")
        return

    run_and_display(
        stdscr,
        ["adb", "-s", serial, "tcpip", port],
        "ADB TCP/IP MODE"
    )


# ---------------------------------------------------------
# PORT FORWARDING
# ---------------------------------------------------------

def port_forward(stdscr):
    serial = select_adb_device(stdscr)

    if not serial:
        return

    local = get_input(stdscr, "Enter local port:")
    remote = get_input(stdscr, "Enter remote port:")

    if not local.isdigit() or not remote.isdigit():
        show_message(stdscr, "Ports must be numeric.")
        return

    if not all(1 <= int(p) <= 65535 for p in (local, remote)):
        show_message(stdscr, "Ports must be between 1 and 65535.")
        return

    run_and_display(
        stdscr,
        [
            "adb", "-s", serial,
            "forward",
            f"tcp:{local}",
            f"tcp:{remote}"
        ],
        "ADB PORT FORWARDING"
    )


def port_reverse(stdscr):
    serial = select_adb_device(stdscr)

    if not serial:
        return

    remote = get_input(stdscr, "Enter device-side port:")
    local = get_input(stdscr, "Enter host-side port:")

    if not local.isdigit() or not remote.isdigit():
        show_message(stdscr, "Ports must be numeric.")
        return

    if not all(1 <= int(p) <= 65535 for p in (local, remote)):
        show_message(stdscr, "Ports must be between 1 and 65535.")
        return

    run_and_display(
        stdscr,
        [
            "adb", "-s", serial,
            "reverse",
            f"tcp:{remote}",
            f"tcp:{local}"
        ],
        "ADB PORT REVERSE"
    )


def list_forwards(stdscr):
    serial = select_adb_device(stdscr)

    if serial:
        run_and_display(
            stdscr,
            ["adb", "-s", serial, "forward", "--list"],
            "ADB PORT FORWARDS"
        )


# ---------------------------------------------------------
# INTERACTIVE TERMINAL OPERATIONS
# ---------------------------------------------------------

def interactive_command(stdscr, command, title):
    """Temporarily leave curses for a normal terminal session."""

    stdscr.erase()
    stdscr.refresh()

    try:
        curses.def_prog_mode()
        curses.endwin()

        print(f"\n--- {title} ---")
        print("Exit the session to return to Ravensbjorn.\n")

        subprocess.run(command, check=False)

    except FileNotFoundError:
        print(f"Command not found: {command[0]}")

    except KeyboardInterrupt:
        print("\nOperation interrupted.")

    except OSError as exc:
        print(f"\nError: {exc}")

    finally:
        try:
            input("\nPress ENTER to return to Ravensbjorn...")
        except EOFError:
            pass

        try:
            curses.reset_prog_mode()
            curses.curs_set(0)
            stdscr.clear()
            stdscr.refresh()
        except curses.error:
            pass


def interactive_shell(stdscr):
    serial = select_adb_device(stdscr)

    if serial:
        interactive_command(
            stdscr,
            ["adb", "-s", serial, "shell"],
            "ANDROID INTERACTIVE SHELL"
        )


def live_logcat(stdscr):
    serial = select_adb_device(stdscr)

    if serial:
        interactive_command(
            stdscr,
            ["adb", "-s", serial, "logcat"],
            "LIVE ANDROID LOGCAT"
        )


def live_processes(stdscr):
    serial = select_adb_device(stdscr)

    if serial:
        interactive_command(
            stdscr,
            ["adb", "-s", serial, "shell", "top"],
            "LIVE DEVICE PROCESSES"
        )


# ---------------------------------------------------------
# FASTBOOT OPERATIONS
# ---------------------------------------------------------

def list_fastboot_devices(stdscr):
    run_and_display(
        stdscr,
        ["fastboot", "devices", "-l"],
        "CONNECTED FASTBOOT DEVICES"
    )


def fastboot_getvar(stdscr):
    devices, error = discover_fastboot()

    if not devices:
        show_message(
            stdscr,
            "No Fastboot devices detected.\n\n" + error
        )
        return

    options = [
        device["serial"] for device in devices
    ]

    selected = select_from_list(
        stdscr,
        "SELECT FASTBOOT DEVICE",
        options
    )

    if selected is None:
        return

    serial = devices[selected]["serial"]

    run_and_display(
        stdscr,
        ["fastboot", "-s", serial, "getvar", "all"],
        "FASTBOOT DEVICE VARIABLES",
        timeout=60
    )


def fastboot_reboot(stdscr):
    devices, error = discover_fastboot()

    if not devices:
        show_message(
            stdscr,
            "No Fastboot device detected.\n\n" + error
        )
        return

    options = [
        device["serial"] for device in devices
    ]

    selected = select_from_list(
        stdscr,
        "SELECT FASTBOOT DEVICE",
        options
    )

    if selected is None:
        return

    serial = devices[selected]["serial"]

    if confirm(stdscr, "REBOOT THIS FASTBOOT DEVICE?"):
        run_and_display(
            stdscr,
            ["fastboot", "-s", serial, "reboot"],
            "FASTBOOT REBOOT"
        )


# ---------------------------------------------------------
# APPLICATION STATUS
# ---------------------------------------------------------

def system_status(stdscr):
    output = []

    output.append(f"Application: {APP_NAME}")
    output.append(f"Version: {VERSION}")
    output.append(f"Python: {sys.version.split()[0]}")
    output.append(f"Operating system: {os.name}")
    output.append("")

    for tool in ("adb", "fastboot"):
        path = shutil.which(tool)

        output.append(
            f"{tool}: {path if path else 'NOT FOUND'}"
        )

    output.append("")

    adb_devices, adb_error = discover_adb()
    fastboot_devices, fastboot_error = discover_fastboot()

    output.append("ADB DEVICES:")

    if adb_devices:
        for device in adb_devices:
            output.append(
                f"{device['serial']} [{device['state']}]"
            )
    else:
        output.append("No ADB devices detected.")

        if adb_error:
            output.append(adb_error)

    output.append("")
    output.append("FASTBOOT DEVICES:")

    if fastboot_devices:
        for device in fastboot_devices:
            output.append(device["serial"])
    else:
        output.append("No Fastboot devices detected.")

        if fastboot_error:
            output.append(fastboot_error)

    show_output(stdscr, "SYSTEM STATUS", "\n".join(output))


# ---------------------------------------------------------
# MAIN MENU
# ---------------------------------------------------------

MENU = [
    ("SYSTEM STATUS", system_status),
    ("ADB DEVICE LIST", list_adb_devices),
    ("DEVICE OVERVIEW", device_overview),
    ("CPU INFORMATION", device_cpu),
    ("MEMORY INFORMATION", device_memory),
    ("BATTERY INFORMATION", device_battery),
    ("STORAGE INFORMATION", device_storage),

    ("INSTALL APK", install_apk),
    ("UNINSTALL PACKAGE", uninstall_package),
    ("LIST THIRD-PARTY PACKAGES", list_packages),
    ("FORCE STOP APPLICATION", force_stop_package),
    ("LAUNCH APPLICATION", launch_package),

    ("PUSH FILE TO ANDROID", push_file),
    ("PULL FILE FROM ANDROID", pull_file),

    ("REBOOT DEVICE", reboot_device),
    ("REBOOT TO RECOVERY", reboot_recovery),
    ("REBOOT TO BOOTLOADER", reboot_bootloader),

    ("WIRELESS ADB PAIRING", wireless_pair),
    ("WIRELESS ADB CONNECT", wireless_connect),
    ("WIRELESS ADB DISCONNECT", wireless_disconnect),
    ("ENABLE ADB TCP/IP", tcpip_mode),

    ("ADB PORT FORWARD", port_forward),
    ("ADB PORT REVERSE", port_reverse),
    ("LIST PORT FORWARDS", list_forwards),

    ("INTERACTIVE ADB SHELL", interactive_shell),
    ("LIVE LOGCAT", live_logcat),
    ("LIVE PROCESSES", live_processes),

    ("FASTBOOT DEVICE LIST", list_fastboot_devices),
    ("FASTBOOT GETVAR ALL", fastboot_getvar),
    ("FASTBOOT REBOOT", fastboot_reboot),

    ("EXIT", None),
]


def main_menu(stdscr):
    curses.curs_set(0)
    stdscr.keypad(True)

    try:
        curses.start_color()
        curses.use_default_colors()
        curses.init_pair(1, curses.COLOR_CYAN, -1)
        curses.init_pair(2, curses.COLOR_WHITE, -1)
    except curses.error:
        pass

    selected = 0
    offset = 0

    while True:
        draw_header(
            stdscr,
            "MAIN MENU | Select an operation"
        )

        height, width = stdscr.getmaxyx()

        if height < 15 or width < 45:
            safe_addstr(
                stdscr,
                7,
                3,
                "Terminal too small. Resize to at least 45x15."
            )
            safe_addstr(
                stdscr,
                height - 2,
                2,
                "Press Q to exit.",
                curses.A_DIM
            )

            stdscr.refresh()

            key = stdscr.getch()

            if key in (ord("q"), ord("Q")):
                break

            continue

        visible = height - 10

        if selected < offset:
            offset = selected

        if selected >= offset + visible:
            offset = selected - visible + 1

        for index, item in enumerate(
            MENU[offset:offset + visible]
        ):
            actual = offset + index
            label = item[0]

            attr = (
                curses.A_REVERSE | curses.A_BOLD
                if actual == selected
                else curses.A_NORMAL
            )

            safe_addstr(
                stdscr,
                7 + index,
                4,
                label,
                attr
            )

        safe_addstr(
            stdscr,
            height - 3,
            2,
            f"OPTION {selected + 1}/{len(MENU)}",
            curses.A_DIM
        )

        safe_addstr(
            stdscr,
            height - 2,
            2,
            "UP/DOWN: Navigate | ENTER: Select | Q: Exit",
            curses.A_DIM
        )

        stdscr.refresh()

        key = stdscr.getch()

        if key in (ord("q"), ord("Q")):
            break

        elif key == curses.KEY_UP:
            selected = (selected - 1) % len(MENU)

        elif key == curses.KEY_DOWN:
            selected = (selected + 1) % len(MENU)

        elif key in (10, 13, curses.KEY_ENTER):
            label, action = MENU[selected]

            if action is None:
                if confirm(stdscr, "EXIT RAVENSBJORN?"):
                    break
            else:
                try:
                    action(stdscr)

                except KeyboardInterrupt:
                    show_message(
                        stdscr,
                        "Operation interrupted."
                    )

                except Exception as exc:
                    show_message(
                        stdscr,
                        f"Unexpected application error:\n\n"
                        f"{type(exc).__name__}: {exc}",
                        "APPLICATION ERROR"
                    )


# ---------------------------------------------------------
# ENTRY POINT
# ---------------------------------------------------------

def main():
    missing = check_tools()

    if missing:
        print("Missing required tools:")
        for tool in missing:
            print(f"  - {tool}")

        print("\nOn CachyOS, install Android tools with:")
        print("  sudo pacman -S android-tools")
        sys.exit(1)

    try:
        curses.wrapper(main_menu)

    except KeyboardInterrupt:
        print("\nRavensbjorn closed.")

    except curses.error as exc:
        print(f"\nTerminal interface error: {exc}")
        print("Try running with:")
        print("  env TERM=xterm-256color python ravensbjorn.py")


if __name__ == "__main__":
    main()
