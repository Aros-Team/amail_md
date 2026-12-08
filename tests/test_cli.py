"""
Tests for the amail-md command-line interface.

The CLI is a thin ``typer`` wrapper around the public library. These tests pin
the user-facing contract (commands, flags, exit codes) and the library/CLI
boundary: importing ``amail_md`` must not pull ``typer`` into the process.

Test naming: test_<unit>_<behavior>_<condition>.
AAA pattern: Arrange → Act → Assert.
"""

import re
import subprocess
import sys
from pathlib import Path

# ANSI SGR sequences emitted by Rich/Typer when the CLI is colorized.
ANSI_ESCAPE = re.compile(r"\x1b\[[0-9;]*m")


def _run_cli(*args: str, stdin: str | None = None) -> subprocess.CompletedProcess[str]:
    """
    Run the CLI module in a fresh interpreter with plain-text output.

    CI can force color even when stdout is a pipe, and Rich may split option
    names with ANSI resets (``-`` + reset + ``-output``). Stripping SGR codes
    keeps the assertions about the user-visible text deterministic.

    Args:
        *args: Command-line arguments passed after ``amail_md.cli``.
        stdin: Optional text written to the subprocess stdin.

    Returns:
        The completed subprocess with captured, ANSI-free text output.

    """
    result = subprocess.run(
        [sys.executable, "-m", "amail_md.cli", *args],
        input=stdin,
        capture_output=True,
        text=True,
    )
    return subprocess.CompletedProcess(
        result.args,
        result.returncode,
        ANSI_ESCAPE.sub("", result.stdout),
        ANSI_ESCAPE.sub("", result.stderr),
    )


class TestCLILintCommand:
    """Tests for amail-md lint command."""

    def test_lint_valid_stdin_returns_zero(self) -> None:
        """Lint of valid markdown from stdin should exit with code 0."""
        result = _run_cli("lint", "-", stdin="# Hello World")
        assert result.returncode == 0

    def test_lint_valid_stdin_shows_success_message(self) -> None:
        """Lint should report success with the check-mark message."""
        result = _run_cli("lint", "-", stdin="# Hello World")
        assert "✓ no errors found" in result.stdout

    def test_lint_invalid_stdin_returns_one(self) -> None:
        """Lint of invalid markdown should exit with code 1."""
        result = _run_cli("lint", "-", stdin="[Click](/relative)")
        assert result.returncode == 1

    def test_lint_invalid_stdin_shows_finding(self) -> None:
        """Lint should print the rule code and source line of the finding."""
        result = _run_cli("lint", "-", stdin="[Click](/relative)")
        assert "LINK_RELATIVE_URL" in result.stdout
        assert "Line 1" in result.stdout

    def test_lint_valid_file_returns_zero(self, tmp_path: Path) -> None:
        """Lint should read markdown from a file path."""
        source = tmp_path / "valid.md"
        source.write_text("# Hello World", encoding="utf-8")
        result = _run_cli("lint", str(source))
        assert result.returncode == 0

    def test_lint_nonexistent_file_returns_two(self) -> None:
        """Lint of a nonexistent file should exit with code 2."""
        result = _run_cli("lint", "nonexistent.md")
        assert result.returncode == 2
        assert "file not found" in result.stderr.lower()

    def test_lint_missing_argument_returns_two(self) -> None:
        """Lint without a file argument should fail with a usage error."""
        result = _run_cli("lint")
        assert result.returncode == 2


class TestCLIRenderCommand:
    """Tests for amail-md render command."""

    def test_render_valid_stdin_returns_zero(self) -> None:
        """Render of valid markdown should exit with code 0."""
        result = _run_cli("render", "-", stdin="# Hello World")
        assert result.returncode == 0

    def test_render_default_outputs_html(self) -> None:
        """Render should output email HTML by default."""
        result = _run_cli("render", "-", stdin="# Hello World")
        assert result.stdout.lower().startswith("<!doctype html>")
        assert "<h1" in result.stdout.lower()

    def test_render_text_flag_outputs_rendered_plaintext(self) -> None:
        """Render with --text should output rendered plaintext, not the source."""
        result = _run_cli(
            "render",
            "-",
            "--text",
            stdin="# Hello World\n\nSecond paragraph.",
        )
        assert result.stdout.rstrip("\n") == "Hello World\n\nSecond paragraph."
        assert "# Hello World" not in result.stdout
        assert "<html" not in result.stdout.lower()

    def test_render_text_flag_excludes_frontmatter(self) -> None:
        """Render with --text should drop frontmatter and render only the body."""
        source = '---\naccent_color: "#0F766E"\n---\n\n# Body'
        result = _run_cli("render", "-", "--text", stdin=source)
        assert result.returncode == 0
        assert result.stdout.rstrip("\n") == "Body"
        assert "accent_color" not in result.stdout

    def test_render_html_flag_outputs_html(self) -> None:
        """Render with --html should output email HTML."""
        result = _run_cli("render", "-", "--html", stdin="# Hello World")
        assert result.stdout.lower().startswith("<!doctype html>")

    def test_render_output_flag_writes_file(self, tmp_path: Path) -> None:
        """Render with -o should write HTML to the given file."""
        output = tmp_path / "email.html"
        result = _run_cli("render", "-", "-o", str(output), stdin="# Hello World")
        assert result.returncode == 0
        assert output.read_text(encoding="utf-8").lower().startswith("<!doctype html>")

    def test_render_valid_file_returns_zero(self, tmp_path: Path) -> None:
        """Render should read markdown from a file path."""
        source = tmp_path / "valid.md"
        source.write_text("# Hello World", encoding="utf-8")
        result = _run_cli("render", str(source))
        assert result.returncode == 0
        assert "<h1" in result.stdout.lower()

    def test_render_nonexistent_file_returns_two(self) -> None:
        """Render of a nonexistent file should exit with code 2."""
        result = _run_cli("render", "nonexistent.md")
        assert result.returncode == 2

    def test_render_missing_argument_returns_two(self) -> None:
        """Render without a file argument should fail with a usage error."""
        result = _run_cli("render")
        assert result.returncode == 2


class TestCLIHelp:
    """Tests for CLI help output."""

    def test_help_lists_lint_and_render(self) -> None:
        """Top-level help should list the available commands."""
        result = _run_cli("--help")
        assert result.returncode == 0
        assert "lint" in result.stdout
        assert "render" in result.stdout

    def test_lint_help_shows_file_argument(self) -> None:
        """Lint help should document the file argument."""
        result = _run_cli("lint", "--help")
        assert result.returncode == 0
        assert "Markdown file, or - for stdin." in result.stdout

    def test_render_help_shows_output_and_text_options(self) -> None:
        """Render help should document the output and text options."""
        result = _run_cli("render", "--help")
        assert result.returncode == 0
        assert "--output" in result.stdout
        assert "--text" in result.stdout


class TestCLIEntryPoint:
    """Tests for the amail-md entry point and the typer boundary."""

    def test_main_invokes_typer_app(self) -> None:
        """The console-script callable ``main`` should run the typer app."""
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                (
                    "import sys; "
                    "from amail_md.cli import main; "
                    "sys.argv = ['amail-md', '--help']; "
                    "main()"
                ),
            ],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        assert "lint" in result.stdout
        assert "render" in result.stdout

    def test_cli_module_exposes_typer_app(self) -> None:
        """The CLI module should expose a ``typer.Typer`` application."""
        import typer

        from amail_md import cli

        assert isinstance(cli.app, typer.Typer)


class TestLibraryIsolation:
    """Tests that the library import stays free of the CLI stack."""

    def test_import_library_does_not_import_typer(self) -> None:
        """Importing ``amail_md`` must not import ``typer``."""
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                "import sys, amail_md; print('typer' in sys.modules)",
            ],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        assert result.stdout.strip() == "False"

    def test_import_cli_module_imports_typer(self) -> None:
        """Importing ``amail_md.cli`` is the only place that pulls ``typer``."""
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                "import sys, amail_md.cli; print('typer' in sys.modules)",
            ],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        assert result.stdout.strip() == "True"


class TestCLIFormatCommand:
    """Tests for the amail-md format command."""

    def test_format_file_prints_canonical_markdown_to_stdout(
        self, tmp_path: Path
    ) -> None:
        """Formatting a file prints canonical markdown and leaves the file."""
        source = tmp_path / "messy.md"
        source.write_text("#   Title\n\n\n", encoding="utf-8")

        result = _run_cli("format", str(source))

        assert result.returncode == 0
        assert result.stdout == "# Title\n"
        assert source.read_text(encoding="utf-8") == "#   Title\n\n\n"

    def test_format_write_rewrites_file_in_place(self, tmp_path: Path) -> None:
        """Formatting with --write replaces the file contents with canonical text."""
        source = tmp_path / "messy.md"
        source.write_text("#   Title\n\n\n", encoding="utf-8")

        result = _run_cli("format", "--write", str(source))

        assert result.returncode == 0
        assert source.read_text(encoding="utf-8") == "# Title\n"

    def test_format_check_returns_zero_when_already_canonical(
        self, tmp_path: Path
    ) -> None:
        """Checking an already canonical file succeeds with exit code 0."""
        source = tmp_path / "clean.md"
        source.write_text("# Title\n", encoding="utf-8")

        result = _run_cli("format", "--check", str(source))

        assert result.returncode == 0

    def test_format_check_returns_one_when_file_would_change(
        self, tmp_path: Path
    ) -> None:
        """Checking a non-canonical file exits 1 and does not rewrite it."""
        source = tmp_path / "messy.md"
        source.write_text("#   Title\n\n\n", encoding="utf-8")

        result = _run_cli("format", "--check", str(source))

        assert result.returncode == 1
        assert source.read_text(encoding="utf-8") == "#   Title\n\n\n"

    def test_format_check_returns_two_when_file_missing(self) -> None:
        """Checking a nonexistent file exits with code 2 and reports it."""
        result = _run_cli("format", "--check", "nonexistent.md")

        assert result.returncode == 2
        assert "file not found" in result.stderr.lower()

    def test_format_stdin_reads_from_stdin(self) -> None:
        """The '-' argument reads markdown from stdin and prints canonical text."""
        result = _run_cli("format", "-", stdin="\n#   Title\n\n")

        assert result.returncode == 0
        assert result.stdout == "# Title\n"
