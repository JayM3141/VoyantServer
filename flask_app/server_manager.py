"""
Server process manager for VoyantServer.

Mirrors the logic from org.aw20.jettydesktop.ui.Executor.java:
  - Builds a java command line with classpath, JVM args, etc.
  - Spawns the JettyRunTime process
  - Streams stdout/stderr back for the console
"""

import glob
import os
import platform
import shutil
import subprocess
import threading
import time
from typing import Callable, List, Optional


class ServerManager:
    """Manage the lifecycle of the embedded Jetty server process."""

    # Sentinel printed by JettyRunTime when Jetty is ready
    JETTY_STARTED = "... Jetty has started."

    def __init__(self) -> None:
        self._process: Optional[subprocess.Popen] = None
        self._lock = threading.Lock()
        self._console_lines: List[str] = []
        self._listeners: List[Callable[[str], None]] = []
        self._running = False

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def console_log(self) -> List[str]:
        return list(self._console_lines)

    def add_listener(self, callback: Callable[[str], None]) -> None:
        """Register a callback that receives each new console line."""
        self._listeners.append(callback)

    def remove_listener(self, callback: Callable[[str], None]) -> None:
        try:
            self._listeners.remove(callback)
        except ValueError:
            pass

    def start(self, config: dict) -> None:
        """Start the Jetty server as a subprocess."""
        with self._lock:
            if self._running:
                self._emit("Server is already running.")
                return

            self._console_lines.clear()
            self._emit("*** Starting Voyant Server ***")

            java_bin = self._find_java()
            if java_bin is None:
                self._emit("ERROR: Could not locate a Java runtime. "
                           "Please install Java 11 and ensure it is on your PATH.")
                return

            project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            classpath = self._build_classpath(project_root)
            if classpath is None:
                self._emit("ERROR: Could not build classpath. "
                           "Make sure VoyantServer.jar or compiled classes exist.")
                return

            cmd = self._build_command(java_bin, classpath, config, project_root)
            self._emit(f"Command: {' '.join(cmd)}")

            try:
                self._process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    cwd=project_root,
                    text=True,
                    bufsize=1,
                )
            except Exception as exc:
                self._emit(f"ERROR: Failed to start process: {exc}")
                return

            self._running = True
            reader = threading.Thread(target=self._read_output, daemon=True)
            reader.start()

    def stop(self) -> None:
        """Stop the running Jetty server process."""
        with self._lock:
            if not self._running or self._process is None:
                self._emit("Server is not running.")
                return

            self._emit("Stopping server...")
            try:
                self._process.terminate()
                self._process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self._process.kill()
                self._process.wait(timeout=5)
            except Exception as exc:
                self._emit(f"Error stopping server: {exc}")
            finally:
                self._running = False
                self._process = None
                self._emit("Server terminated.")

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _emit(self, line: str) -> None:
        self._console_lines.append(line)
        for cb in self._listeners:
            try:
                cb(line)
            except Exception:
                pass

    def _read_output(self) -> None:
        """Background thread: read process stdout line-by-line."""
        proc = self._process
        if proc is None or proc.stdout is None:
            return
        try:
            for line in proc.stdout:
                self._emit(line.rstrip("\n"))
        except Exception:
            pass
        finally:
            # Process has exited
            with self._lock:
                self._running = False
                self._process = None
            self._emit("Server terminated.")

    @staticmethod
    def _find_java() -> Optional[str]:
        """Locate the java binary."""
        java_home = os.environ.get("JAVA_HOME")
        if java_home:
            for name in ("java", "java.exe", "javaw.exe", "javaw"):
                candidate = os.path.join(java_home, "bin", name)
                if os.path.isfile(candidate):
                    return candidate

        # Fall back to PATH
        java = shutil.which("java")
        if java:
            return java

        return None

    @staticmethod
    def _build_classpath(project_root: str) -> Optional[str]:
        """
        Build a classpath string.

        Prefers the fat VoyantServer.jar if it exists in a dist/ folder,
        otherwise falls back to bin/ + lib/*.jar (development layout).
        """
        sep = ";" if platform.system() == "Windows" else ":"

        # 1) Look for a fat jar in dist/
        dist_jars = glob.glob(os.path.join(project_root, "dist", "**", "VoyantServer.jar"), recursive=True)
        if dist_jars:
            return dist_jars[0]

        # 2) Look for VoyantServer.jar in project root
        root_jar = os.path.join(project_root, "VoyantServer.jar")
        if os.path.isfile(root_jar):
            return root_jar

        # 3) Development layout: bin/ + lib/*.jar
        bin_dir = os.path.join(project_root, "bin")
        lib_dir = os.path.join(project_root, "lib")
        parts = []
        if os.path.isdir(bin_dir):
            parts.append(bin_dir)
        if os.path.isdir(lib_dir):
            for jar in glob.glob(os.path.join(lib_dir, "*.jar")):
                parts.append(jar)
        if parts:
            return sep.join(parts)

        return None

    @staticmethod
    def _build_command(java_bin: str, classpath: str, config: dict, project_root: str) -> List[str]:
        """Assemble the java command list (mirrors Executor.java logic)."""
        cmd: List[str] = [java_bin]

        # Force UTF-8
        cmd.append("-Dfile.encoding=UTF-8")

        # JVM memory
        memory = config.get("memory", "1024")
        cmd.append(f"-Xmx{memory}m")

        # Data directory as tmpdir
        data_dir = config.get("data_directory", "")
        if data_dir:
            cmd.append(f"-Djava.io.tmpdir={data_dir}")

        # Access flags
        if not config.get("allow_input", True):
            cmd.append("-Dorg.voyanttools.server.allowinput=false")
        if not config.get("allow_download", True):
            cmd.append("-Dorg.voyanttools.server.allowdownload=false")
        if config.get("allow_private_ip", False):
            cmd.append("-Dorg.voyanttools.server.allowprivateip=true")

        # Classpath and main class
        cmd.extend(["-classpath", classpath])
        cmd.append("org.aw20.jettydesktop.rte.JettyRunTime")

        # Positional args for JettyRunTime: [ip] port contextPath webFolder adminPort
        host = config.get("host", "")
        port = config.get("port", "8888")
        context_path = config.get("context_path", "/")
        web_folder = config.get("web_folder", os.path.join(project_root, "_app"))

        if host:
            cmd.append(host)
        cmd.append(port)
        cmd.append(context_path)
        cmd.append(web_folder)
        cmd.append("-1")  # admin port disabled for Flask mode

        return cmd


# Module-level singleton
server_manager = ServerManager()
