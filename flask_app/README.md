# VoyantServer Flask Dashboard

A lightweight Flask web application that replaces the original Java Swing GUI for managing VoyantServer. It provides a browser-based dashboard to start/stop the embedded Jetty server, adjust port and memory settings, and stream console output in real time.

## Prerequisites

- **Python 3.9+**
- **Java 11** (required by VoyantServer/Jetty)
- A built VoyantServer (the compiled `.jar` or `bin/` + `lib/` directories)

## Quick Start

```bash
# From the repository root
cd flask_app

# Create a virtual environment (recommended)
python3 -m venv .venv
source .venv/bin/activate   # Linux/macOS
# .venv\Scripts\activate    # Windows

# Install dependencies
pip install -r requirements.txt

# Run the dashboard
python app.py
```

The dashboard will be available at **http://127.0.0.1:5000**. From there you can start/stop the Voyant Tools Jetty server and monitor its output.

## Configuration

The app reads the existing `server-settings.txt` file in the project root. All the same settings are supported:

| Setting | Default | Description |
|---------|---------|-------------|
| `port` | `8888` | Jetty server port |
| `memory` | `1024` | JVM heap size in MB |
| `host` | *(empty)* | Bind address (empty = all interfaces) |
| `context_path` | `/` | URL context path |
| `data_directory` | *(auto)* | Data storage directory |
| `allow_input` | `true` | Allow text input in Voyant |
| `allow_download` | `true` | Allow corpus downloads |
| `logs_file` | `false` | Write Jetty logs to file |

You can also override port and memory from the web UI before starting the server.

### Flask-specific environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `FLASK_PORT` | `5000` | Port for the Flask dashboard itself |

## Project Structure

```
flask_app/
  app.py              # Flask routes and SSE streaming
  config.py           # Parses server-settings.txt
  server_manager.py   # Manages the Jetty subprocess
  requirements.txt    # Python dependencies
  templates/
    index.html        # Dashboard UI (Jinja2 template)
  static/
    style.css         # Dashboard styles
    voyant_small.png   # Logo
  tests/
    test_config.py
    test_app.py
    test_server_manager.py
```

## Running Tests

```bash
cd flask_app
pip install pytest
python -m pytest tests/ -v
```

## License

Same as VoyantServer: GNU General Public License v3.0.
