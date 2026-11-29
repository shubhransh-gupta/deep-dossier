import sys
import pytest
from unittest.mock import patch, MagicMock
from deep_dossier.cli import main


def test_cli_version():
    with patch.object(sys, "argv", ["deep-dossier", "--version"]):
        with pytest.raises(SystemExit) as exc:
            main()
        assert exc.value.code == 0


def test_cli_help():
    with patch.object(sys, "argv", ["deep-dossier", "--help"]):
        with pytest.raises(SystemExit) as exc:
            main()
        assert exc.value.code == 0


def test_cli_runs_successfully(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    mock_result = {
        "topic": "CLI Test",
        "slug": "cli_test",
        "timestamp": "2026-11-29",
        "markdown_report": "# Test Report",
        "sources": [],
        "document_count": 0,
        "total_chars_analyzed": 0,
    }

    with patch("deep_dossier.agent.DeepResearchAgent.research", return_value=mock_result), \
         patch.object(sys, "argv", [
             "deep-dossier", "CLI Test",
             "--output", str(tmp_path),
             "--no-html"
         ]):
        main()

    assert (tmp_path / "cli_test.md").exists()
    assert (tmp_path / "cli_test.json").exists()
    assert not (tmp_path / "cli_test.html").exists()
