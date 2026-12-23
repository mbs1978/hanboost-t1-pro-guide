#!/usr/bin/env python3
"""Zero-dependency serial helper for Hanboost T1 Pro (ESP3D / Grbl_ESP32).

Supports Linux and macOS using Python's standard library (termios/select).
No pyserial installation required.
"""

import argparse
import getpass
import os
import select
import sys
import termios
import time


BAUD_MAP = {
    9600: termios.B9600,
    19200: termios.B19200,
    38400: termios.B38400,
    57600: termios.B57600,
    115200: termios.B115200,
}


class SerialPort:
    def __init__(self, path: str, baud: int = 115200):
        if baud not in BAUD_MAP:
            raise ValueError(f"Unsupported baud rate: {baud}")
        self.path = path
        self.baud = BAUD_MAP[baud]
        self.fd = None

    def __enter__(self):
        self.fd = os.open(self.path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        attrs = termios.tcgetattr(self.fd)
        attrs[0] = 0
        attrs[1] = 0
        attrs[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
        attrs[3] = 0
        attrs[4] = self.baud
        attrs[5] = self.baud
        attrs[6][termios.VMIN] = 0
        attrs[6][termios.VTIME] = 0
        termios.tcsetattr(self.fd, termios.TCSANOW, attrs)
        termios.tcflush(self.fd, termios.TCIOFLUSH)
        return self

    def __exit__(self, exc_type, exc, tb):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None

    def read_for(self, seconds: float) -> str:
        end = time.time() + seconds
        chunks = []
        while time.time() < end:
            timeout = max(0.05, end - time.time())
            ready, _, _ = select.select([self.fd], [], [], timeout)
            if ready:
                try:
                    data = os.read(self.fd, 4096)
                    if data:
                        chunks.append(data)
                except BlockingIOError:
                    pass
        return b"".join(chunks).decode("utf-8", "replace")

    def send(self, command: str, wait: float = 2.0) -> str:
        os.write(self.fd, (command + "\n").encode("utf-8"))
        return self.read_for(wait)


def cmd_info(args):
    with SerialPort(args.port, args.baud) as sp:
        init = sp.read_for(1.5).strip()
        if init:
            print("=== BOOT / INITIAL ===")
            print(init)
        for cmd in ("[ESP800]", "[ESP111]", "[ESP420]", "[ESP400]"):
            print(f"\n=== {cmd} ===")
            print(sp.send(cmd, 2.0).strip())


def cmd_scan(args):
    with SerialPort(args.port, args.baud) as sp:
        sp.read_for(0.5)
        print("=== [ESP410] ===")
        print(sp.send("[ESP410]", 6.0).strip())


def cmd_sta(args):
    ssid = args.ssid
    password = None
    if ssid and not args.keep_password:
        password = getpass.getpass(f"Wi-Fi password for '{ssid}' (leave blank to keep stored): ")
    with SerialPort(args.port, args.baud) as sp:
        sp.read_for(0.5)
        if ssid:
            print(f"Setting Sta/SSID -> {ssid}")
            print(sp.send(f"[ESP401]P=Sta/SSID T=S V={ssid}", 1.5).strip())
        if password:
            print("Setting Sta/Password -> (hidden)")
            print(sp.send(f"[ESP401]P=Sta/Password T=S V={password}", 1.5).strip())
        print("=== [ESP110]STA ===")
        print(sp.send("[ESP110]STA", 1.5).strip())
        print("=== [ESP115]OFF ===")
        print(sp.send("[ESP115]OFF", 2.0).strip())
        print("=== [ESP115]ON ===")
        print(sp.send("[ESP115]ON", 10.0).strip())
        print("=== [ESP111] ===")
        print(sp.send("[ESP111]", 1.5).strip())
        print("=== [ESP420] ===")
        print(sp.send("[ESP420]", 2.0).strip())


def cmd_ap(args):
    with SerialPort(args.port, args.baud) as sp:
        sp.read_for(0.5)
        print("=== [ESP110]AP ===")
        print(sp.send("[ESP110]AP", 1.5).strip())
        print("=== [ESP115]OFF ===")
        print(sp.send("[ESP115]OFF", 2.0).strip())
        print("=== [ESP115]ON ===")
        print(sp.send("[ESP115]ON", 5.0).strip())
        print("=== [ESP111] ===")
        print(sp.send("[ESP111]", 1.5).strip())
        print("=== [ESP420] ===")
        print(sp.send("[ESP420]", 2.0).strip())


def cmd_restart(args):
    with SerialPort(args.port, args.baud) as sp:
        sp.read_for(0.5)
        print("=== [ESP444]RESTART ===")
        print(sp.send("[ESP444]RESTART", 12.0).strip())
        print("=== [ESP111] ===")
        print(sp.send("[ESP111]", 1.5).strip())


def main():
    parser = argparse.ArgumentParser(
        description="Inspect and configure Wi-Fi mode on a Hanboost T1 Pro over USB serial."
    )
    parser.add_argument("--port", default="/dev/ttyUSB0", help="Serial port (default: /dev/ttyUSB0)")
    parser.add_argument("--baud", type=int, default=115200, help="Baud rate (default: 115200)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_info = sub.add_parser("info", help="Run read-only [ESP800], [ESP111], [ESP420], and [ESP400]")
    p_info.set_defaults(func=cmd_info)

    p_scan = sub.add_parser("scan", help="Scan nearby 2.4 GHz Wi-Fi networks ([ESP410])")
    p_scan.set_defaults(func=cmd_scan)

    p_sta = sub.add_parser("sta", help="Switch to Station (STA) mode and reconnect Wi-Fi")
    p_sta.add_argument("--ssid", help="2.4 GHz Wi-Fi SSID (omit to reuse stored Sta/SSID)")
    p_sta.add_argument(
        "--keep-password",
        action="store_true",
        help="Skip password prompt and reuse the stored Sta/Password",
    )
    p_sta.set_defaults(func=cmd_sta)

    p_ap = sub.add_parser("ap", help="Revert to Access Point (AP) mode and restart radio")
    p_ap.set_defaults(func=cmd_ap)

    p_restart = sub.add_parser("restart", help="Restart the controller ([ESP444]RESTART) and check IP")
    p_restart.set_defaults(func=cmd_restart)

    args = parser.parse_args()
    try:
        args.func(args)
    except PermissionError:
        print(f"Permission denied opening {args.port}. Try adding your user to 'uucp' or 'dialout'.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
