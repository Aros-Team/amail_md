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
Syntax highlighting adapter backed by the optional Pygments extra.

Policy (see ``docs/planning/contracts.md``):

- Pygments is an **optional** dependency, installed through the
  ``amail-md[highlight]`` extra. Without it the library still renders code
  blocks; highlighting is simply skipped.
- Highlighted output uses **inline styles** only. No ``<style>`` block and no
  external CSS are emitted, so the colors survive email clients.
- A fixed light theme (:data:`THEME`) is used regardless of any external style
  configuration.
- Only languages in :data:`SUPPORTED_LANGUAGES` are highlighted. The set lists
  canonical names plus their common Pygments aliases.
- When Pygments is missing, or the language is not allowlisted, the caller
  falls back to a plain ``<pre><code>`` block and a warning is reported through
  the normal lint warning channel. Highlighting never turns a render into a
  hard failure.
"""

from __future__ import annotations

from dataclasses import replace

from amail_md.core.models.email_structure.base import EmailStructure
from amail_md.core.models.email_structure.code import Code
from amail_md.core.models.lint.errors import ValidationError

#: Fixed light Pygments style so output stays readable in email clients.
THEME = "default"

#: Language names accepted for highlighting, including common Pygments aliases.
SUPPORTED_LANGUAGES: frozenset[str] = frozenset(
    {
        # Python
        "python",
        "py",
        # JavaScript
        "javascript",
        "js",
        # TypeScript
        "typescript",
        "ts",
        # HTML / XML
        "html",
        "xml",
        # CSS
        "css",
        # JSON
        "json",
        # YAML
        "yaml",
        "yml",
        # Bash / Shell
        "bash",
        "sh",
        "shell",
        "zsh",
        "ksh",
        # Go
        "go",
        # Rust
        "rust",
        # Java
        "java",
        # C#
        "csharp",
        "cs",
        "c#",
        # PHP
        "php",
        # Ruby
        "ruby",
        "rb",
        # SQL
        "sql",
        # Diff
        "diff",
    }
)


def _pygments_available() -> bool:
    """
    Return whether the optional Pygments dependency can be imported.

    Returns:
        ``True`` when Pygments is importable, ``False`` otherwise.

    """
    try:
        import pygments  # noqa: F401
    except ImportError:
        return False
    return True


def _unsupported_warning(language: str) -> ValidationError:
    """
    Build the warning for a language outside the highlight allowlist.

    Args:
        language: The language string from the code fence.

    Returns:
        A warning ``ValidationError`` positioned at line/column 0.

    """
    return ValidationError(
        line=0,
        column=0,
        code="CODE_HIGHLIGHT_UNSUPPORTED_LANGUAGE",
        message=f"Code block language is not highlighted: {language}",
        suggestion=(
            "Use a supported language (python, javascript, typescript, html, "
            "xml, css, json, yaml, bash, sh, go, rust, java, csharp, php, "
            "ruby, sql, diff) or remove the language to render plain code."
        ),
        severity="warning",
    )


def _unavailable_warning() -> ValidationError:
    """
    Build the warning for a missing Pygments installation.

    Returns:
        A warning ``ValidationError`` positioned at line/column 0.

    """
    return ValidationError(
        line=0,
        column=0,
        code="CODE_HIGHLIGHT_UNAVAILABLE",
        message="Pygments is not installed; code rendered without highlighting.",
        suggestion="Install the highlighting extra: pip install amail-md[highlight]",
        severity="warning",
    )


def _language_warning(language: str) -> ValidationError | None:
    """
    Return the warning that prevents highlighting ``language``, if any.

    Args:
        language: A non-empty language string from the code fence.

    Returns:
        A warning when the language is unsupported or Pygments is missing,
        otherwise ``None``.

    """
    if language.strip().lower() not in SUPPORTED_LANGUAGES:
        return _unsupported_warning(language)
    if not _pygments_available():
        return _unavailable_warning()
    return None


def highlight(
    code: str, language: str | None
) -> tuple[str | None, ValidationError | None]:
    """
    Highlight ``code`` as ``language`` with inline styles.

    Args:
        code: Raw code content from the fenced block.
        language: Fence language; ``None`` or blank means no highlighting.

    Returns:
        A ``(html, warning)`` tuple. When highlighting succeeds, ``html`` is the
        inline-styled markup and ``warning`` is ``None``. When the language is
        unset the pair is ``(None, None)`` and the caller renders plain code.
        When highlighting is unavailable or the language is unsupported,
        ``html`` is ``None`` and ``warning`` explains the fallback.

    """
    if not language or not language.strip():
        return None, None

    warning = _language_warning(language)
    if warning is not None:
        return None, warning

    from pygments import highlight as pygments_highlight
    from pygments.formatters import HtmlFormatter  # ty: ignore[missing-module-member]
    from pygments.lexers import get_lexer_by_name
    from pygments.util import ClassNotFound

    try:
        lexer = get_lexer_by_name(language.strip().lower())
    except ClassNotFound:
        return None, _unsupported_warning(language)

    formatter = HtmlFormatter(nowrap=True, noclasses=True, style=THEME)
    return pygments_highlight(code, lexer, formatter), None


def highlight_warnings(elements: list[EmailStructure]) -> list[ValidationError]:
    """
    Collect highlighting fallback warnings from Code elements.

    Args:
        elements: Typed EmailStructure objects produced by the segmenter.

    Returns:
        One warning per code block whose language cannot be highlighted, with
        ``line``/``column`` taken from the originating element.

    """
    warnings: list[ValidationError] = []
    for element in elements:
        if not isinstance(element, Code) or not element.language:
            continue
        warning = _language_warning(element.language)
        if warning is not None:
            warnings.append(
                replace(
                    warning,
                    line=element.line,
                    column=element.column or 1,
                )
            )
    return warnings
