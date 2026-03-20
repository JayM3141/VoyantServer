"""
Flask web application for managing VoyantServer.

Replaces the Swing-based GUI with a lightweight web dashboard
that can start/stop the embedded Jetty server, adjust settings,
and stream console output in real time via Server-Sent Events.
"""

import json
import os
import queue
import threading
import time

from flask import Flask, Response, jsonify, render_template, request

from config import parse_settings_file, resolve_settings_path
from server_manager import server_manager

app = Flask(__name__)

# ---------------------------------------------------------------------------
# Load initial configuration
# ---------------------------------------------------------------------------
_settings_path = resolve_settings_path()
_config = parse_settings_file(_settings_path)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    """Serve the management dashboard."""
    return render_template(
        "index.html",
        config=_config,
        running=server_manager.is_running,
        version="2.6.18",
    )


@app.route("/api/status")
def api_status():
    """Return current server status as JSON."""
    return jsonify({
        "running": server_manager.is_running,
        "config": {
            "port": _config["port"],
            "memory": _config["memory"],
            "host": _config["host"],
            "context_path": _config["context_path"],
        },
    })


@app.route("/api/start", methods=["POST"])
def api_start():
    """Start the Jetty server with optionally updated settings."""
    data = request.get_json(silent=True) or {}

    # Allow overriding port and memory from the UI
    if "port" in data:
        _config["port"] = str(data["port"])
    if "memory" in data:
        _config["memory"] = str(data["memory"])

    server_manager.start(_config)
    return jsonify({"ok": True, "running": server_manager.is_running})


@app.route("/api/stop", methods=["POST"])
def api_stop():
    """Stop the running Jetty server."""
    server_manager.stop()
    return jsonify({"ok": True, "running": server_manager.is_running})


@app.route("/api/console")
def api_console():
    """Return the full console log so far."""
    return jsonify({"lines": server_manager.console_log})


@app.route("/api/console/stream")
def api_console_stream():
    """
    Server-Sent Events endpoint.

    Streams new console lines to the browser in real time.
    """
    q: queue.Queue[str] = queue.Queue()

    def on_line(line: str) -> None:
        q.put(line)

    server_manager.add_listener(on_line)

    def event_stream():
        try:
            while True:
                try:
                    line = q.get(timeout=30)
                    yield f"data: {json.dumps(line)}\n\n"
                except queue.Empty:
                    # Send a keep-alive comment
                    yield ": keepalive\n\n"
        except GeneratorExit:
            pass
        finally:
            server_manager.remove_listener(on_line)

    return Response(event_stream(), mimetype="text/event-stream")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # The Flask dev server itself; the Jetty server is managed separately.
    flask_port = int(os.environ.get("FLASK_PORT", 5000))
    print(f"VoyantServer dashboard running at http://127.0.0.1:{flask_port}")
    app.run(host="127.0.0.1", port=flask_port, debug=False)
