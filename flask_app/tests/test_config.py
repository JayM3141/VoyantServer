"""Tests for the configuration parser."""

import os
import tempfile

import pytest

# Allow imports from parent directory
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from config import parse_settings_file, DEFAULT_CONFIG


class TestParseSettingsFile:
    """Tests for parse_settings_file()."""

    def test_missing_file_returns_defaults(self, tmp_path):
        result = parse_settings_file(str(tmp_path / "nonexistent.txt"))
        assert result["port"] == "8888"
        assert result["memory"] == "1024"
        assert result["context_path"] == "/"
        assert result["allow_input"] is True

    def test_parses_port_and_memory(self, tmp_path):
        settings = tmp_path / "settings.txt"
        settings.write_text("port = 9999\nmemory = 2048\n")
        result = parse_settings_file(str(settings))
        assert result["port"] == "9999"
        assert result["memory"] == "2048"

    def test_ignores_comments_and_blank_lines(self, tmp_path):
        settings = tmp_path / "settings.txt"
        settings.write_text("# comment\n\nport = 7777\n# another comment\n")
        result = parse_settings_file(str(settings))
        assert result["port"] == "7777"

    def test_parses_host(self, tmp_path):
        settings = tmp_path / "settings.txt"
        settings.write_text("host = 0.0.0.0\n")
        result = parse_settings_file(str(settings))
        assert result["host"] == "0.0.0.0"

    def test_parses_context_path(self, tmp_path):
        settings = tmp_path / "settings.txt"
        settings.write_text("context_path = /voyant\n")
        result = parse_settings_file(str(settings))
        assert result["context_path"] == "/voyant"

    def test_parses_boolean_flags(self, tmp_path):
        settings = tmp_path / "settings.txt"
        settings.write_text(
            "allow_input = false\n"
            "allow_download = false\n"
            "logs_file = true\n"
        )
        result = parse_settings_file(str(settings))
        assert result["allow_input"] is False
        assert result["allow_download"] is False
        assert result["logs_file"] is True

    def test_empty_value_keeps_default(self, tmp_path):
        settings = tmp_path / "settings.txt"
        settings.write_text("port =\nmemory =\n")
        result = parse_settings_file(str(settings))
        assert result["port"] == "8888"
        assert result["memory"] == "1024"

    def test_data_directory_fallback(self, tmp_path):
        settings = tmp_path / "settings.txt"
        settings.write_text("data_directory =\n")
        result = parse_settings_file(str(settings))
        # Should have resolved to either ./data or a temp directory
        assert result["data_directory"] != ""
        assert os.path.isdir(result["data_directory"])

    def test_data_directory_explicit(self, tmp_path):
        data_dir = tmp_path / "mydata"
        data_dir.mkdir()
        settings = tmp_path / "settings.txt"
        settings.write_text(f"data_directory = {data_dir}\n")
        result = parse_settings_file(str(settings))
        assert result["data_directory"] == str(data_dir)
