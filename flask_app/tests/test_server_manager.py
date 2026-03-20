"""Tests for the ServerManager class."""

import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from server_manager import ServerManager


class TestServerManager:
    def test_initial_state(self):
        mgr = ServerManager()
        assert mgr.is_running is False
        assert mgr.console_log == []

    def test_add_and_remove_listener(self):
        mgr = ServerManager()
        received = []

        def cb(line):
            received.append(line)

        mgr.add_listener(cb)
        mgr._emit("hello")
        assert received == ["hello"]

        mgr.remove_listener(cb)
        mgr._emit("world")
        assert received == ["hello"]  # not updated

    def test_stop_when_not_running(self):
        mgr = ServerManager()
        mgr.stop()
        assert mgr.is_running is False
        assert any("not running" in l for l in mgr.console_log)

    def test_console_log_accumulates(self):
        mgr = ServerManager()
        mgr._emit("line1")
        mgr._emit("line2")
        assert mgr.console_log == ["line1", "line2"]

    def test_build_command_basic(self):
        config = {
            "port": "8888",
            "memory": "1024",
            "host": "",
            "context_path": "/",
            "web_folder": "/tmp/_app",
            "data_directory": "/tmp/data",
            "allow_input": True,
            "allow_download": True,
            "allow_private_ip": False,
        }
        cmd = ServerManager._build_command("/usr/bin/java", "test.jar", config, "/project")
        assert cmd[0] == "/usr/bin/java"
        assert "-Dfile.encoding=UTF-8" in cmd
        assert "-Xmx1024m" in cmd
        assert "org.aw20.jettydesktop.rte.JettyRunTime" in cmd
        assert "8888" in cmd
        assert "/" in cmd

    def test_build_command_with_host(self):
        config = {
            "port": "9999",
            "memory": "2048",
            "host": "0.0.0.0",
            "context_path": "/voyant",
            "web_folder": "/tmp/_app",
            "data_directory": "",
            "allow_input": False,
            "allow_download": False,
            "allow_private_ip": True,
        }
        cmd = ServerManager._build_command("/usr/bin/java", "test.jar", config, "/project")
        assert "-Xmx2048m" in cmd
        assert "0.0.0.0" in cmd
        assert "9999" in cmd
        assert "-Dorg.voyanttools.server.allowinput=false" in cmd
        assert "-Dorg.voyanttools.server.allowdownload=false" in cmd
        assert "-Dorg.voyanttools.server.allowprivateip=true" in cmd
