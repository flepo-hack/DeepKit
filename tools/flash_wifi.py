#!/usr/bin/env python3
"""Serve a DeepKit image over WiFi for M5Launcher OTA.

This is the wireless path that actually works on the 8 MB StickS3: M5Launcher
(installed once over USB) can download a firmware image from a URL. The script
serves the .bin on your LAN, prints the URL and, when `qrcode` is installed,
writes a QR code to screenshots/deepkit_flash_qr.png.

    python3 tools/flash_wifi.py --mode lite

Why not a firmware OTA menu? The application is ~4.8 MB and the StickS3 has
8 MB of flash. Two OTA application slots plus the filesystem do not fit, so the
firmware has no OTA partition to write to. M5Launcher is the supported bridge.
"""
import argparse
import http.server
import os
import socket
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import flash as fl  # noqa: E402


def lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def make_handler(path):
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                body = (
                    "<!doctype html><meta charset=utf-8><title>DeepKit OTA</title>"
                    "<body style='background:#070a14;color:#eef2ff;font:16px system-ui;padding:32px'>"
                    "<h1 style='color:#5aff96'>DeepKit OTA</h1>"
                    "<p>Firmware: <a style='color:#5aff96' href='/firmware.bin'>/firmware.bin</a></p>"
                    "<p>Paste this URL into M5Launcher - OTA:</p>"
                    "<pre style='background:#0e1426;padding:16px;border-radius:10px'>"
                    + self.server.firmware_url
                    + "</pre></body>"
                ).encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path.split("?")[0] == "/firmware.bin":
                size = os.path.getsize(path)
                self.send_response(200)
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("Content-Length", str(size))
                self.send_header("Content-Disposition", 'attachment; filename="%s"' % os.path.basename(path))
                self.end_headers()
                with open(path, "rb") as f:
                    while True:
                        chunk = f.read(1 << 16)
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                return
            self.send_error(404)

    return Handler


def main():
    ap = argparse.ArgumentParser(description="Serve a DeepKit image over WiFi for M5Launcher OTA.")
    ap.add_argument("--mode", choices=["full", "lite"], default="lite")
    ap.add_argument("--file", help="local .bin to serve")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--bind", default="0.0.0.0")
    ap.add_argument("--no-qr", action="store_true")
    args = ap.parse_args()

    if args.file:
        path = os.path.abspath(args.file)
        want = None
    else:
        name = fl.FILES[args.mode]
        path = os.path.join(ROOT, name)
        if not os.path.exists(path):
            fl.download(fl.BASE + "/" + name, path)
        want = fl.expected_sha(name)
    fl.verify_image(path, want)

    ip = lan_ip()
    url = "http://%s:%d/firmware.bin" % (ip, args.port)
    handler = make_handler(path)
    server = http.server.ThreadingHTTPServer((args.bind, args.port), handler)
    server.firmware_url = url

    print("\nDeepKit OTA server")
    print("==================")
    print("File: %s" % path)
    print("URL : %s" % url)
    print("\nOn the StickS3:")
    print("  1. Open M5Launcher (install it once over USB if needed).")
    print("  2. Choose OTA / Install from URL.")
    print("  3. Enter the URL above.")
    print("\nKeep this window open until the install finishes. Ctrl+C stops the server.")
    print("Bluetooth is not used for firmware flashing: the ESP32-S3 ROM bootloader has no BT transport.\n")

    if not args.no_qr:
        try:
            import qrcode
            out = os.path.join(ROOT, "screenshots", "deepkit_flash_qr.png")
            os.makedirs(os.path.dirname(out), exist_ok=True)
            qrcode.make(url).save(out)
            print("QR code: %s\n" % out)
        except Exception:
            print("Tip: pip install qrcode to get a QR code image.\n")

    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        while True:
            threading.Event().wait(1)
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
