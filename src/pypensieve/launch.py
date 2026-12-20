"""Start the app: a small web server that only this computer can reach."""

import socket
import subprocess
import sys
import time
import webbrowser
from contextlib import closing
from pathlib import Path

import requests

from pypensieve.errors import PensieveError

ADDRESS = "127.0.0.1"  # this computer only; nobody else on the network can connect
PORT = 8501
SCRIPT = Path(__file__).with_name("app") / "main.py"
OPTIONS = {
    "server.address": ADDRESS,  # also stops Streamlit from looking up the public IP address
    "server.headless": "true",  # no e-mail question; Pensieve opens the browser itself
    "browser.gatherUsageStats": "false",
    "server.fileWatcherType": "none",
    "client.toolbarMode": "minimal",
    "logger.hideWelcomeMessage": "true",
}


def free_port():
    """The usual port, or any free one if another program uses it."""
    for port in (PORT, 0):
        with closing(socket.socket()) as test:
            try:
                test.bind((ADDRESS, port))
            except OSError:
                continue
            return test.getsockname()[1]
    raise PensieveError("No free port was found for the app.")


def start():
    """Start the server and wait until it answers. Returns the process and its address."""
    port = free_port()
    options = [f"--{name}={value}" for name, value in OPTIONS.items()]
    server = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", str(SCRIPT), f"--server.port={port}", *options]
    )
    url = f"http://{ADDRESS}:{port}"
    try:
        wait_until_ready(server, url)
    except BaseException:
        stop(server)
        raise
    return server, url


def wait_until_ready(server, url, seconds=60):
    end = time.monotonic() + seconds
    with requests.Session() as session:
        session.trust_env = False  # a proxy must not get in between
        while time.monotonic() < end:
            if server.poll() is not None:
                raise PensieveError("The app could not start. See the messages above.")
            try:
                if session.get(f"{url}/_stcore/health", timeout=2).ok:
                    return
            except requests.RequestException:
                pass
            time.sleep(0.1)
    raise PensieveError("The app did not start in time. Please try again.")


def stop(server):
    server.terminate()
    try:
        server.wait(10)
    except subprocess.TimeoutExpired:
        server.kill()
        server.wait()


def run():
    """Run the app until Ctrl+C."""
    print("Starting Pensieve...")
    server, url = start()
    try:
        print(f"Pensieve is open in your browser: {url}\nTo close it, press Ctrl+C here.")
        webbrowser.open(url)
        server.wait()
    except KeyboardInterrupt:
        print("\nPensieve is closed.")
    finally:
        stop(server)
