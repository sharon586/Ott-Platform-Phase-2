#!/usr/bin/env python3
"""
ArcticStream — Frontend Development Server
Serves the frontend on http://localhost:5500
"""
import http.server
import socketserver
import os
import sys
import webbrowser
import threading

PORT = 5500
frontend_dir = os.path.dirname(os.path.abspath(__file__))


class NoCacheHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=frontend_dir, **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.send_header("Access-Control-Allow-Origin", "*")
        super().end_headers()

    def log_message(self, format, *args):
        # Only log non-200 responses
        if args[1] not in ('200', '304'):
            super().log_message(format, *args)


def open_browser():
    import time
    time.sleep(0.8)
    webbrowser.open(f"http://localhost:{PORT}/index.html")


print("\n╔══════════════════════════════════════════╗")
print("║   ArcticStream — Frontend Server         ║")
print("╚══════════════════════════════════════════╝\n")
print(f"  ✓ Serving frontend at: http://localhost:{PORT}")
print(f"  ✓ Landing page:  http://localhost:{PORT}/index.html")
print(f"  ✓ Login:         http://localhost:{PORT}/pages/login.html")
print(f"  ✓ Dashboard:     http://localhost:{PORT}/pages/dashboard.html")
print(f"\n  Make sure the backend is running on port 8000")
print(f"\n  Press Ctrl+C to stop\n")
print("─" * 50)

threading.Thread(target=open_browser, daemon=True).start()

with socketserver.TCPServer(("", PORT), NoCacheHandler) as httpd:
    httpd.allow_reuse_address = True
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n  Frontend server stopped.")
