"""Starts AURELIA in your browser.  Run with:  python start.py"""

import sys
import webbrowser

from aurelia.server import make_server

if __name__ == "__main__":
    asked = next((int(a) for a in sys.argv[1:] if a.isdigit()), 8600)
    server = make_server(asked)
    address = f"http://localhost:{server.server_address[1]}"
    print(f"AURELIA is running at {address}\nYour files stay on this computer. Close this window to stop.", flush=True)
    if "--quiet" not in sys.argv:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
