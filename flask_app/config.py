"""
Configuration parser for VoyantServer's server-settings.txt file.

Mirrors the logic from org.voyanttools.server.ui.ServerConfig.java,
reading the same settings file and producing a dict of server options.
"""

import os
import tempfile


DEFAULT_CONFIG = {
    "name": "Voyant",
    "host": "",
    "port": "8888",
    "web_folder": os.path.join(os.getcwd(), "_app"),
    "memory": "1024",
    "logs_file": False,
    "allow_input": True,
    "allow_download": True,
    "allow_private_ip": True,
    "data_directory": "",
    "context_path": "/",
    "query_parameters": "",
    "uri_path": "",
}


def parse_settings_file(filepath: str) -> dict:
    """
    Parse a VoyantServer server-settings.txt file and return a config dict.

    Lines starting with '#' are comments.  Blank lines are ignored.
    Key-value pairs are separated by '='.
    """
    config = dict(DEFAULT_CONFIG)

    if not os.path.isfile(filepath):
        return config

    with open(filepath, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip()

            if key == "port" and value:
                config["port"] = value
            elif key == "memory" and value:
                config["memory"] = value
            elif key == "data_directory" and value:
                config["data_directory"] = value
            elif key == "uri_path" and value:
                config["uri_path"] = value
            elif key == "host" and value:
                config["host"] = value
            elif key == "context_path" and value:
                config["context_path"] = value
            elif key == "query_parameters" and value:
                config["query_parameters"] = value
            elif key == "logs_file":
                config["logs_file"] = value.lower() == "true"
            elif key == "allow_input":
                config["allow_input"] = value.lower() != "false"
            elif key == "allow_download":
                config["allow_download"] = value.lower() != "false"
            elif key == "allow_private_ip":
                config["allow_private_ip"] = value.lower() != "false"

    # Resolve data directory (mirrors ServerConfig.java logic)
    if not config["data_directory"]:
        data_dir = os.path.join(os.getcwd(), "data")
        if os.path.isdir(data_dir):
            config["data_directory"] = os.path.abspath(data_dir)
        else:
            tmp_dir = os.path.join(tempfile.gettempdir(), "VoyantServer")
            os.makedirs(tmp_dir, exist_ok=True)
            config["data_directory"] = tmp_dir

    return config


def resolve_settings_path() -> str:
    """Return the absolute path to the server-settings.txt file."""
    # Look in the project root (one level up from flask_app/)
    candidates = [
        os.path.join(os.path.dirname(os.path.dirname(__file__)), "server-settings.txt"),
        os.path.join(os.getcwd(), "server-settings.txt"),
    ]
    for path in candidates:
        if os.path.isfile(path):
            return os.path.abspath(path)
    # Fall back to the first candidate even if it doesn't exist yet
    return os.path.abspath(candidates[0])
