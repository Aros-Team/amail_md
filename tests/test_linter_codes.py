"""
Tests for the lint error codes added in US-003.

Each test pins one code, its severity, and its user-facing message. Cases that
can be produced through markdown go through ``verify_markdown``; structural
cases that the segmenter normalizes (heading level, empty table, empty
paragraph) exercise the rule engine directly with ``EmailStructure`` models.

Test naming: test_<unit>_<behavior>_<condition>.
AAA pattern: Arrange → Act → Assert.
"""

from __future__ import annotations

from amail_md import verify_markdown
from amail_md.core.models.email_structure.button import Button
from amail_md.core.models.email_structure.code import Code
from amail_md.core.models.email_structure.heading import Heading
from amail_md.core.models.email_structure.image import Image
from amail_md.core.models.email_structure.link import Link
from amail_md.core.models.email_structure.paragraph import Paragraph
from amail_md.core.models.email_structure.table import Table
from amail_md.core.services.linter.engine import Linter


class TestButtonMissingText:
    """BUTTON_MISSING_TEXT — error when a button has no text."""

    def test_verify_markdown_empty_button_text_returns_error(self) -> None:
        """A button with empty text must produce BUTTON_MISSING_TEXT."""
        errors = verify_markdown("[](https://example.com){.button}")

        assert len(errors) == 1
        error = errors[0]
        assert error.code == "BUTTON_MISSING_TEXT"
        assert error.severity == "error"
        assert error.message == "Button has empty text"

    def test_linter_whitespace_button_text_returns_error(self) -> None:
        """Whitespace-only button text counts as empty."""
        errors = Linter().run([Button(href="https://example.com", text="   ")])

        assert len(errors) == 1
        assert errors[0].code == "BUTTON_MISSING_TEXT"
        assert errors[0].severity == "error"


class TestImageMissingSrc:
    """IMAGE_MISSING_SRC — error when an image has no source."""

    def test_verify_markdown_empty_image_src_returns_error(self) -> None:
        """An image with an empty src must produce IMAGE_MISSING_SRC."""
        errors = verify_markdown("![Alt]()")

        assert len(errors) == 1
        error = errors[0]
        assert error.code == "IMAGE_MISSING_SRC"
        assert error.severity == "error"
        assert error.message == "Image is missing a src"

    def test_linter_whitespace_image_src_returns_error(self) -> None:
        """Whitespace-only image src counts as empty."""
        findings = Linter().run([Image(src="   ", alt="Alt")])
        errors = [e for e in findings if e.code == "IMAGE_MISSING_SRC"]

        assert len(errors) == 1
        assert errors[0].severity == "error"
        assert errors[0].message == "Image is missing a src"


class TestHeadingInvalidLevel:
    """HEADING_INVALID_LEVEL — error when a heading level is outside 1..6."""

    def test_linter_level_seven_returns_error(self) -> None:
        """Level 7 is invalid."""
        errors = Linter().run([Heading(level=7, text="Title")])

        assert len(errors) == 1
        error = errors[0]
        assert error.code == "HEADING_INVALID_LEVEL"
        assert error.severity == "error"
        assert error.message == "Heading level 7 is invalid; must be 1-6"

    def test_linter_level_zero_returns_error(self) -> None:
        """Level 0 is invalid."""
        errors = Linter().run([Heading(level=0, text="Title")])

        assert len(errors) == 1
        assert errors[0].code == "HEADING_INVALID_LEVEL"
        assert errors[0].severity == "error"

    def test_linter_levels_one_to_six_return_no_errors(self) -> None:
        """Every level from 1 to 6 is valid."""
        elements = [Heading(level=level, text="Title") for level in range(1, 7)]

        assert Linter().run(elements) == []


class TestLinkEmptyText:
    """LINK_EMPTY_TEXT — error when a link has no text."""

    def test_verify_markdown_empty_link_text_returns_error(self) -> None:
        """A link with empty text must produce LINK_EMPTY_TEXT."""
        errors = verify_markdown("[](https://example.com)")

        assert len(errors) == 1
        error = errors[0]
        assert error.code == "LINK_EMPTY_TEXT"
        assert error.severity == "error"
        assert error.message == "Link has empty text"

    def test_linter_whitespace_link_text_returns_error(self) -> None:
        """Whitespace-only link text counts as empty."""
        errors = Linter().run([Link(href="https://example.com", text="  ")])

        assert len(errors) == 1
        assert errors[0].code == "LINK_EMPTY_TEXT"
        assert errors[0].severity == "error"


class TestTableEmpty:
    """TABLE_EMPTY — warning when a table has neither headers nor rows."""

    def test_linter_empty_table_returns_warning(self) -> None:
        """A table with no headers and no rows must produce TABLE_EMPTY."""
        errors = Linter().run([Table()])

        assert len(errors) == 1
        error = errors[0]
        assert error.code == "TABLE_EMPTY"
        assert error.severity == "warning"
        assert error.message == "Table has no headers or rows"

    def test_linter_headers_only_table_returns_no_errors(self) -> None:
        """A table with headers but no rows is not empty."""
        assert Linter().run([Table(headers=["Name"])]) == []

    def test_linter_rows_only_table_returns_no_errors(self) -> None:
        """A table with rows but no headers is not empty."""
        assert Linter().run([Table(rows=[["Alice"]])]) == []


class TestCodeBlockUnsupported:
    """CODE_BLOCK_UNSUPPORTED — warning for unsupported code languages."""

    def test_verify_markdown_unsupported_language_returns_warning(self) -> None:
        """A fenced block with an unknown language must warn."""
        source = "```cobol\nDISPLAY 'hi'.\n```"
        errors = verify_markdown(source)

        assert len(errors) == 1
        error = errors[0]
        assert error.code == "CODE_BLOCK_UNSUPPORTED"
        assert error.severity == "warning"
        assert error.message == "Code block language is not supported: cobol"
        assert error.line == 1

    def test_verify_markdown_supported_language_returns_no_errors(self) -> None:
        """A supported language produces no finding."""
        assert verify_markdown("```python\nprint('hi')\n```") == []

    def test_verify_markdown_supported_language_is_case_insensitive(self) -> None:
        """Language matching ignores case."""
        assert verify_markdown("```Python\nprint('hi')\n```") == []

    def test_linter_unset_language_returns_no_errors(self) -> None:
        """A code block without a language is not a finding."""
        assert Linter().run([Code(code="plain")]) == []

    def test_linter_empty_language_returns_no_errors(self) -> None:
        """An empty language string is treated as unset."""
        assert Linter().run([Code(code="plain", language="")]) == []


class TestButtonTextLong:
    """BUTTON_TEXT_LONG — warning when button text exceeds 40 characters."""

    def test_verify_markdown_long_button_text_returns_warning(self) -> None:
        """Button text longer than 40 characters must warn."""
        text = "A" * 41
        errors = verify_markdown(f"[{text}](https://example.com){{.button}}")

        assert len(errors) == 1
        error = errors[0]
        assert error.code == "BUTTON_TEXT_LONG"
        assert error.severity == "warning"
        assert error.message == "Button text is too long: 41 characters (max 40)"

    def test_linter_text_of_exactly_40_characters_returns_no_errors(self) -> None:
        """The length threshold is exclusive: 40 characters is valid."""
        button = Button(href="https://example.com", text="A" * 40)

        assert Linter().run([button]) == []

    def test_linter_text_of_41_characters_returns_warning(self) -> None:
        """41 characters is the first invalid length."""
        button = Button(href="https://example.com", text="A" * 41)
        errors = Linter().run([button])

        assert len(errors) == 1
        assert errors[0].code == "BUTTON_TEXT_LONG"
        assert errors[0].severity == "warning"


class TestHeadingEmpty:
    """HEADING_EMPTY — warning when a heading has no text."""

    def test_verify_markdown_empty_heading_returns_warning(self) -> None:
        """An empty ATX heading must warn."""
        errors = verify_markdown("#")

        assert len(errors) == 1
        error = errors[0]
        assert error.code == "HEADING_EMPTY"
        assert error.severity == "warning"
        assert error.message == "Heading has empty text"

    def test_linter_whitespace_heading_text_returns_warning(self) -> None:
        """Whitespace-only heading text counts as empty."""
        errors = Linter().run([Heading(level=2, text=" \t ")])

        assert len(errors) == 1
        assert errors[0].code == "HEADING_EMPTY"
        assert errors[0].severity == "warning"


class TestParagraphEmpty:
    """PARAGRAPH_EMPTY — warning when a paragraph has no text."""

    def test_linter_empty_paragraph_returns_warning(self) -> None:
        """An empty paragraph must warn."""
        errors = Linter().run([Paragraph(text="")])

        assert len(errors) == 1
        error = errors[0]
        assert error.code == "PARAGRAPH_EMPTY"
        assert error.severity == "warning"
        assert error.message == "Paragraph has empty text"

    def test_linter_whitespace_paragraph_returns_warning(self) -> None:
        """Whitespace-only paragraph text counts as empty."""
        errors = Linter().run([Paragraph(text="   \n\t")])

        assert len(errors) == 1
        assert errors[0].code == "PARAGRAPH_EMPTY"
        assert errors[0].severity == "warning"


class TestValidElements:
    """No new code may fire on valid elements."""

    def test_linter_valid_elements_return_no_errors(self) -> None:
        """A well-formed structure produces no findings."""
        elements = [
            Heading(level=2, text="Title"),
            Paragraph(text="Body"),
            Link(href="https://example.com", text="Click"),
            Button(href="https://example.com", text="Click"),
            Image(src="https://example.com/photo.jpg", alt="Alt"),
            Table(headers=["Name"], rows=[["Alice"]]),
            Code(code="print('hi')", language="python"),
        ]

        assert Linter().run(elements) == []

    def test_verify_markdown_valid_document_returns_no_errors(self) -> None:
        """A valid markdown document produces no findings."""
        source = (
            "# Title\n\n"
            "A paragraph.\n\n"
            "[Click](https://example.com)\n\n"
            "[Go](https://example.com){.button}\n\n"
            "![Alt](https://example.com/photo.jpg)\n"
        )

        assert verify_markdown(source) == []
