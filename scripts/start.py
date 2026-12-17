"""Opens the Incomplete Calculator in your browser. The desktop shortcut runs this.

It runs only on this computer (address 127.0.0.1, which no other computer can
reach). Close the window to stop it.
"""

from __future__ import annotations

import socket
import sys
import threading
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from calculator.app import create_app  # noqa: E402

PORT = 5017
URL = f"http://127.0.0.1:{PORT}/"
DATA = Path.home() / "incomplete_calculator_data"  # not in the program's folder, so sharing that shares no students

if __name__ == "__main__":
    with socket.socket() as s:
        running = s.connect_ex(("127.0.0.1", PORT)) == 0
    if running:
        webbrowser.open(URL)
        sys.exit()
    print(f"Incomplete Calculator: {URL}\nClose this window to stop it.\n")
    threading.Timer(1.0, webbrowser.open, args=[URL]).start()
    create_app(DATA).run(host="127.0.0.1", port=PORT)
