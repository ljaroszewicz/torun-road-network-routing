"""Uruchom lokalną mapę tras z PyCharm lub terminala."""

import webbrowser
from threading import Timer

from gui import app


if __name__ == "__main__":
    host, port = "127.0.0.1", 5000
    browser = Timer(0.8, webbrowser.open, args=[f"http://{host}:{port}/"])
    browser.daemon = True
    browser.start()
    app.run(host=host, port=port)
