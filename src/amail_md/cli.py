# Copyright 2026 Aros Team
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""
Command-line interface for amail-md.

This module is the CLI boundary and the only place that depends on ``typer``.
Importing :mod:`amail_md` never imports this module, so library users do not
pull the CLI stack (``typer``, ``click``, ``rich``). The installed console
script ``amail-md`` points at :func:`main`, which delegates to the
:data:`app` application.

Contract:

- ``lint FILE`` validates markdown and exits ``0`` when clean, ``1`` when the
  linter reports findings, and ``2`` when the input file is missing.
- ``render FILE`` writes email HTML to stdout by default. ``--text`` emits the
  plain Markdown source instead, ``--html`` selects HTML explicitly, and
  ``-o/--output PATH`` writes the result to a file.
- ``FILE`` may be ``-`` to read from stdin.
- Command output goes to stdout; errors go to stderr.

The commands only read input, call the public library functions
(:func:`amail_md.verify_markdown` and :func:`amail_md.markdown_to_email`), and
write output. No conversion logic lives here.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Annotated

import typer

app = typer.Typer(
    name="amail-md",
    help="Convert Markdown to email HTML and lint email markdown.",
    no_args_is_help=True,
)


def _read_input(file_arg: str) -> str:
    """
    Read markdown from a file or stdin.

    Args:
        file_arg: File path, or ``-`` for stdin.

    Returns:
        The markdown content as a string.

    Raises:
        typer.Exit: With code ``2`` when the file does not exist.

    """
    if file_arg == "-":
        return sys.stdin.read()

    path = Path(file_arg)
    if not path.exists():
        typer.echo(f"Error: file not found: {file_arg}", err=True)
        raise typer.Exit(code=2)

    return path.read_text(encoding="utf-8")


@app.command()
def lint(
    file: Annotated[
        str,
        typer.Argument(help="Markdown file, or - for stdin."),
    ],
) -> None:
    """
    Validate a Markdown email template.

    Prints the success message when the linter reports no findings. Otherwise
    prints every finding and exits with code ``1``.

    Args:
        file: Markdown file path, or ``-`` for stdin.

    Raises:
        typer.Exit: With code ``1`` when the linter reports findings.

    """
    from amail_md import verify_markdown

    source = _read_input(file)
    errors = verify_markdown(source)

    if not errors:
        typer.echo("✓ no errors found")
        return

    typer.echo(f"✗ {len(errors)} error(s) found\n")
    for err in errors:
        typer.echo(f"  Line {err.line}: [{err.code}] {err.message}")
        typer.echo(f"    → {err.suggestion}\n")

    raise typer.Exit(code=1)


@app.command()
def render(
    file: Annotated[
        str,
        typer.Argument(help="Markdown file, or - for stdin."),
    ],
    output: Annotated[
        Path | None,
        typer.Option("-o", "--output", help="Output file (default: stdout)."),
    ] = None,
    text: Annotated[
        bool,
        typer.Option("--text", help="Output text/plain only."),
    ] = False,
    html: Annotated[
        bool,
        typer.Option("--html", help="Output HTML only."),
    ] = False,
) -> None:
    """
    Convert Markdown to email HTML.

    HTML is the default output. ``--text`` selects the plain Markdown source
    instead, and ``--html`` selects HTML explicitly (it wins when both flags
    are given).

    Args:
        file: Markdown file path, or ``-`` for stdin.
        output: Destination file; stdout when omitted.
        text: Emit the plain Markdown source instead of HTML.
        html: Emit HTML explicitly.

    """
    from amail_md import markdown_to_email

    source = _read_input(file)
    result = markdown_to_email(source)

    content = result["text"] if text and not html else result["html"]

    if output is not None:
        output.write_text(content, encoding="utf-8")
    else:
        typer.echo(content)


def main() -> None:
    """Run the amail-md command-line application."""
    app()


if __name__ == "__main__":
    main()
