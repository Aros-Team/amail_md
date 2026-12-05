"""
Tests for the plaintext renderer (ADR-016).

The public entry point is :func:`amail_md.core.services.plaintext.render_plaintext`,
which turns the typed ``EmailStructure`` tree into deterministic ``text/plain``.
The inline converter flattens the email-safe inline HTML subset back to text.

Test naming: test_<unit>_<behavior>_<condition>.
AAA pattern: Arrange -> Act -> Assert.
"""

from __future__ import annotations

import pytest

from amail_md import markdown_to_email
from amail_md.core.models.email_structure import (
    Button,
    Code,
    ColumnCell,
    Columns,
    Divider,
    EmailStructure,
    Footnote,
    Footnotes,
    Heading,
    Image,
    Link,
    List,
    Paragraph,
    Quote,
    Spacer,
    Table,
)
from amail_md.core.services.plaintext import render_plaintext
from amail_md.core.services.plaintext.inline import (
    html_to_text,
    image_to_text,
    link_to_text,
    quote_text_to_plain,
)


class TestInlineHtmlToText:
    """Flattening the ADR-012 inline HTML subset to plain text."""

    def test_html_to_text_drops_formatting_tags(self) -> None:
        """Strong, em, del and code keep their text and lose their tags."""
        html = (
            "<strong>bold</strong> and <em>italic</em> and "
            "<del>gone</del> and <code>code</code>"
        )

        assert html_to_text(html) == "bold and italic and gone and code"

    def test_html_to_text_nests_formatting(self) -> None:
        """Nested inline tags flatten to their combined visible text."""
        assert html_to_text("<strong>a <em>b</em> c</strong>") == "a b c"

    def test_html_to_text_renders_link_as_text_with_url(self) -> None:
        """A link becomes ``text (URL)``."""
        html = 'Read <a href="https://example.com/guide">the guide</a> now'

        assert html_to_text(html) == ("Read the guide (https://example.com/guide) now")

    def test_html_to_text_emits_autolink_once(self) -> None:
        """An autolink whose text equals its href is emitted once."""
        html = '<a href="https://example.com">https://example.com</a>'

        assert html_to_text(html) == "https://example.com"

    def test_html_to_text_emits_email_autolink_once(self) -> None:
        """A ``mailto:`` autolink is emitted once without the scheme."""
        html = '<a href="mailto:help@example.com">help@example.com</a>'

        assert html_to_text(html) == "help@example.com"

    def test_html_to_text_renders_image_with_alt(self) -> None:
        """An inline image becomes ``alt (src)``."""
        html = '<img src="https://e.com/logo.png" alt="Logo" style="max-width:100%">'

        assert html_to_text(html) == "Logo (https://e.com/logo.png)"

    def test_html_to_text_renders_image_without_alt_as_src(self) -> None:
        """An inline image with a blank alt becomes just its src."""
        html = '<img src="https://e.com/logo.png" alt="">'

        assert html_to_text(html) == "https://e.com/logo.png"

    def test_html_to_text_decodes_entities(self) -> None:
        """HTML entities become their literal characters."""
        assert html_to_text("a &amp; b &lt; c &gt; d &quot;e&quot;") == (
            'a & b < c > d "e"'
        )

    def test_html_to_text_renders_footnote_marker(self) -> None:
        """A footnote anchor renders as ``[n]``, not as a link."""
        html = 'Body<sup><a href="#fn-1" id="fnref-1">1</a></sup>'

        assert html_to_text(html) == "Body[1]"

    def test_html_to_text_turns_br_into_newline(self) -> None:
        """``<br>`` contributes a newline to the inline text."""
        assert html_to_text("line one<br>line two") == "line one\nline two"


class TestLinkAndImageText:
    """Link and image formatting helpers used by inline and block renderers."""

    def test_link_to_text_appends_url(self) -> None:
        """A normal link is ``text (URL)``."""
        assert link_to_text("guide", "https://e.com/guide") == (
            "guide (https://e.com/guide)"
        )

    def test_link_to_text_does_not_duplicate_autolink(self) -> None:
        """When text equals href the URL is emitted once."""
        assert link_to_text("https://e.com", "https://e.com") == "https://e.com"

    def test_link_to_text_does_not_duplicate_email_autolink(self) -> None:
        """A mailto autolink is emitted once without the scheme."""
        assert link_to_text("x@y.com", "mailto:x@y.com") == "x@y.com"

    def test_link_to_text_uses_url_when_text_is_blank(self) -> None:
        """An empty label falls back to the URL."""
        assert link_to_text("", "https://e.com") == "https://e.com"

    def test_image_to_text_appends_source(self) -> None:
        """An image is ``alt (src)``."""
        assert image_to_text("Logo", "https://e.com/logo.png") == (
            "Logo (https://e.com/logo.png)"
        )

    def test_image_to_text_uses_src_when_alt_is_blank(self) -> None:
        """A blank alt falls back to the source."""
        assert image_to_text("", "https://e.com/logo.png") == ("https://e.com/logo.png")

    def test_quote_text_to_plain_flattens_inline_markdown(self) -> None:
        """Quote text drops emphasis, links and code markers."""
        raw = "**Bold** and [link](https://e.com) and `code`"

        assert quote_text_to_plain(raw) == "Bold and link (https://e.com) and code"

    def test_quote_text_to_plain_keeps_snake_case(self) -> None:
        """A single underscore inside a word is not treated as emphasis."""
        assert quote_text_to_plain("use snake_case here") == "use snake_case here"


class TestBlockRenderers:
    """Per-element plaintext rendering."""

    def test_heading_renders_visible_text_only(self) -> None:
        """A heading drops the ``#`` marker and keeps its text."""
        assert render_plaintext([Heading(level=1, text="Welcome")]) == "Welcome\n"

    def test_heading_flattens_inline_markup(self) -> None:
        """Inline markup inside a heading is flattened."""
        heading = Heading(level=2, text="Use <code>make</code> now")

        assert render_plaintext([heading]) == "Use make now\n"

    def test_paragraph_wraps_at_72_columns(self) -> None:
        """A long paragraph wraps exactly at the documented break points."""
        paragraph = Paragraph(
            text=(
                "Read the guide (https://example.com/guide) before you start, "
                "then check the FAQ (https://example.com/faq) for the details "
                "you need."
            )
        )

        assert render_plaintext([paragraph]) == (
            "Read the guide (https://example.com/guide) before you start, then check\n"
            "the FAQ (https://example.com/faq) for the details you need.\n"
        )

    def test_paragraph_does_not_break_a_long_url(self) -> None:
        """A URL longer than the wrap width stays on one intact line."""
        url = "https://example.com/" + "a" * 80
        text = render_plaintext([Paragraph(text=f"See {url} now")])

        assert url in text.splitlines()

    def test_paragraph_collapses_hard_break_to_space(self) -> None:
        """A ``<br>`` becomes one space after prose wrapping (ADR-016)."""
        paragraph = Paragraph(text="line one<br>line two")

        assert render_plaintext([paragraph]) == "line one line two\n"

    def test_paragraph_renders_inline_link(self) -> None:
        """An inline link renders as ``text (URL)``."""
        paragraph = Paragraph(
            text='Read <a href="https://example.com">the guide</a> now'
        )

        assert render_plaintext([paragraph]) == (
            "Read the guide (https://example.com) now\n"
        )

    def test_paragraph_renders_autolink_once(self) -> None:
        """An inline autolink is not duplicated."""
        paragraph = Paragraph(
            text='Visit <a href="https://example.com">https://example.com</a> now'
        )

        assert render_plaintext([paragraph]) == "Visit https://example.com now\n"

    def test_paragraph_renders_inline_image(self) -> None:
        """An inline image renders as ``alt (src)``."""
        paragraph = Paragraph(
            text='Logo <img src="https://e.com/a.png" alt="A cat"> here'
        )

        assert render_plaintext([paragraph]) == (
            "Logo A cat (https://e.com/a.png) here\n"
        )

    def test_paragraph_decodes_entities(self) -> None:
        """Entities in inline HTML are decoded for plaintext."""
        assert render_plaintext([Paragraph(text="a &amp; b &lt; c")]) == ("a & b < c\n")

    def test_button_renders_text_and_url(self) -> None:
        """A button renders as ``text (URL)``."""
        button = Button(href="https://e.com/buy", text="Buy now")

        assert render_plaintext([button]) == "Buy now (https://e.com/buy)\n"

    def test_link_element_renders_text_and_url(self) -> None:
        """A standalone link renders as ``text (URL)``."""
        link = Link(href="https://e.com", text="Read more")

        assert render_plaintext([link]) == "Read more (https://e.com)\n"

    def test_image_element_renders_alt_and_source(self) -> None:
        """A block image renders as ``alt (src)``."""
        image = Image(src="https://e.com/logo.png", alt="Logo")

        assert render_plaintext([image]) == "Logo (https://e.com/logo.png)\n"

    def test_image_element_without_alt_renders_source(self) -> None:
        """A block image without alt renders just its src."""
        image = Image(src="https://e.com/logo.png", alt="")

        assert render_plaintext([image]) == "https://e.com/logo.png\n"


class TestLists:
    """Unordered, ordered and task list rendering."""

    def test_unordered_list_uses_dash_prefix(self) -> None:
        """Each unordered item gets a ``- `` prefix."""
        items = List(items=["First item", "Second item"])

        assert render_plaintext([items]) == "- First item\n- Second item\n"

    def test_ordered_list_uses_sequential_numbers(self) -> None:
        """Ordered items are numbered ``1.``, ``2.``, ..."""
        items = List(items=["First", "Second"], ordered=True)

        assert render_plaintext([items]) == "1. First\n2. Second\n"

    def test_task_list_uses_box_glyphs(self) -> None:
        """Task items use the ADR-016 ``☑`` / ``☐`` glyphs, not ``[x]``."""
        items = List(items=["Done", "Todo"], task_states=[True, False])

        assert render_plaintext([items]) == "- ☑ Done\n- ☐ Todo\n"

    def test_list_item_flattens_inline_markup(self) -> None:
        """Inline HTML inside an item is flattened."""
        items = List(items=['Visit <a href="https://e.com">site</a>'])

        assert render_plaintext([items]) == "- Visit site (https://e.com)\n"

    def test_wrapped_list_item_aligns_continuation(self) -> None:
        """A wrapped item indents continuation lines under the text."""
        item = " ".join(["alpha"] * 30)
        output = render_plaintext([List(items=[item])])
        lines = output.splitlines()

        assert lines[0].startswith("- alpha")
        assert all(line.startswith("  ") for line in lines[1:])
        assert all(len(line) <= 72 for line in lines)


class TestQuoteDividerAndSpacer:
    """Quotes, dividers and spacer block joining."""

    def test_quote_prefixes_each_line(self) -> None:
        """A quote line is prefixed with ``> ``."""
        assert render_plaintext([Quote(text="Ship small, ship often.")]) == (
            "> Ship small, ship often.\n"
        )

    def test_quote_flattens_inline_markdown(self) -> None:
        """Authored Markdown inside a quote does not leak into plaintext."""
        quote = Quote(text="**Bold** and [link](https://e.com).")

        assert render_plaintext([quote]) == "> Bold and link (https://e.com).\n"

    def test_wrapped_quote_prefixes_every_line(self) -> None:
        """Every wrapped quote line carries the ``> `` prefix within 72 cols."""
        quote = Quote(text=" ".join(["word"] * 30))
        lines = render_plaintext([quote]).splitlines()

        assert all(line.startswith("> ") for line in lines)
        assert all(len(line) <= 72 for line in lines)

    def test_divider_renders_dashes(self) -> None:
        """A divider renders as a ``---`` content line."""
        assert render_plaintext([Divider()]) == "---\n"

    def test_spacer_adds_one_extra_blank_line(self) -> None:
        """A spacer between blocks adds one further blank line."""
        elements = [Paragraph(text="A"), Spacer(), Paragraph(text="B")]

        assert render_plaintext(elements) == "A\n\n\nB\n"

    def test_two_spacers_add_two_extra_blank_lines(self) -> None:
        """Each spacer contributes one extra blank line."""
        elements = [
            Paragraph(text="A"),
            Spacer(),
            Spacer(),
            Paragraph(text="B"),
        ]

        assert render_plaintext(elements) == "A\n\n\n\nB\n"

    def test_leading_and_trailing_spacers_are_ignored(self) -> None:
        """Spacers at the document edges never create blank edges."""
        elements = [Spacer(), Paragraph(text="A"), Spacer()]

        assert render_plaintext(elements) == "A\n"


class TestCodeTableAndColumns:
    """Code blocks, tab-separated tables and flattened columns."""

    def test_code_is_indented_four_spaces(self) -> None:
        """A code block is indented four spaces, without a fence or language."""
        code = Code(code='print("hi")\n', language="python")

        assert render_plaintext([code]) == '    print("hi")\n'

    def test_code_preserves_internal_blank_lines(self) -> None:
        """Blank lines inside a code block are preserved."""
        code = Code(code="a\n\nb\n")

        assert render_plaintext([code]) == "    a\n\n    b\n"

    def test_code_is_not_wrapped(self) -> None:
        """A long code line is never wrapped."""
        long_line = "x" * 100

        assert render_plaintext([Code(code=long_line + "\n")]) == (
            "    " + long_line + "\n"
        )

    def test_code_strips_trailing_whitespace(self) -> None:
        """Trailing spaces in a code line do not survive the output contract."""
        assert render_plaintext([Code(code="x   \n")]) == "    x\n"

    def test_table_uses_tabs_between_cells(self) -> None:
        """Headers and rows are tab-separated single lines."""
        table = Table(headers=["Plan", "Price"], rows=[["Pro", "$12"]])

        assert render_plaintext([table]) == "Plan\tPrice\nPro\t$12\n"

    def test_table_flattens_cell_inline_markup(self) -> None:
        """Cell inline HTML is flattened before joining with tabs."""
        table = Table(
            headers=["Name", "Link"],
            rows=[["<strong>Ana</strong>", '<a href="https://e.com">site</a>']],
        )

        assert render_plaintext([table]) == ("Name\tLink\nAna\tsite (https://e.com)\n")

    def test_table_cell_break_stays_on_one_row(self) -> None:
        """A ``<br>`` inside a cell collapses so the row stays on one line."""
        table = Table(headers=["A"], rows=[["one<br>two"]])

        assert render_plaintext([table]) == "A\none two\n"

    def test_table_without_headers_renders_rows(self) -> None:
        """A table with only data rows renders those rows."""
        table = Table(headers=[], rows=[["a", "b"]])

        assert render_plaintext([table]) == "a\tb\n"

    def test_columns_flatten_in_reading_order(self) -> None:
        """Column cells become sequential blocks separated by a blank line."""
        columns = Columns(
            columns=[
                ColumnCell(children=[Paragraph(text="Left column.")]),
                ColumnCell(children=[Paragraph(text="Right column.")]),
            ]
        )

        assert render_plaintext([columns]) == ("Left column.\n\nRight column.\n")

    def test_columns_render_each_cells_full_block_sequence(self) -> None:
        """Each column keeps its internal block order when flattened."""
        columns = Columns(
            columns=[
                ColumnCell(
                    children=[
                        Heading(level=2, text="Left"),
                        Paragraph(text="Body"),
                    ]
                ),
                ColumnCell(children=[Paragraph(text="Right")]),
            ]
        )

        assert render_plaintext([columns]) == "Left\n\nBody\n\nRight\n"

    def test_empty_column_is_skipped(self) -> None:
        """An empty column contributes no separator."""
        columns = Columns(
            columns=[
                ColumnCell(children=[]),
                ColumnCell(children=[Paragraph(text="Right")]),
            ]
        )

        assert render_plaintext([columns]) == "Right\n"


class TestFootnotes:
    """Footnote references and the trailing notes section."""

    def test_footnote_reference_and_section(self) -> None:
        """A reference becomes ``[n]`` and the note is listed at the end."""
        body = Paragraph(text='A note.<sup><a href="#fn-1" id="fnref-1">1</a></sup>')
        notes = Footnotes(notes=[Footnote(number=1, paragraphs=["The footnote text."])])

        assert render_plaintext([body, notes]) == (
            "A note.[1]\n\n[1] The footnote text.\n"
        )

    def test_notes_are_sorted_by_number(self) -> None:
        """Notes render in assigned number order, not storage order."""
        notes = Footnotes(
            notes=[
                Footnote(number=2, paragraphs=["Two."]),
                Footnote(number=1, paragraphs=["One."]),
            ]
        )

        assert render_plaintext([notes]) == "[1] One.\n[2] Two.\n"

    def test_multiple_note_paragraphs_share_one_line(self) -> None:
        """A note with several paragraphs stays one line, as ADR-016 says."""
        notes = Footnotes(notes=[Footnote(number=1, paragraphs=["First.", "Second."])])

        assert render_plaintext([notes]) == "[1] First. Second.\n"


class TestDocumentContract:
    """Whole-document determinism, cleanup and public API wiring."""

    def test_empty_document_renders_empty_string(self) -> None:
        """No elements produce no output and no stray newline."""
        assert render_plaintext([]) == ""

    def test_output_ends_with_exactly_one_newline(self) -> None:
        """Output has a single trailing newline and no leading blank line."""
        elements = [Heading(level=1, text="Title"), Paragraph(text="Body")]
        output = render_plaintext(elements)

        assert output == "Title\n\nBody\n"
        assert output.endswith("\n")
        assert not output.endswith("\n\n")
        assert not output.startswith("\n")

    def test_output_is_byte_for_byte_deterministic(self) -> None:
        """Rendering the same elements twice yields identical bytes."""
        elements = [Heading(level=1, text="Title"), Paragraph(text="Body")]

        assert render_plaintext(elements) == render_plaintext(elements)

    def test_output_has_no_trailing_spaces(self) -> None:
        """No rendered line carries trailing whitespace."""
        output = render_plaintext([Paragraph(text="A"), Code(code="x\n"), Divider()])

        assert all(not line.endswith(" ") for line in output.splitlines())

    def test_unknown_element_is_a_contract_gap(self) -> None:
        """An element without a renderer raises instead of being skipped."""

        class Unknown(EmailStructure):
            """Element type with no plaintext rule."""

        with pytest.raises(NotImplementedError):
            render_plaintext([Unknown()])

    def test_markdown_to_email_sets_text_to_rendered_plaintext(self) -> None:
        """The public ``text`` is the rendered plaintext, not the source."""
        result = markdown_to_email("# Hello\n\nWorld")

        assert result["text"] == "Hello\n\nWorld\n"
        assert result["text"] != "# Hello\n\nWorld"

    def test_markdown_to_email_excludes_frontmatter(self) -> None:
        """Frontmatter configuration never appears in the text output."""
        source = '---\naccent_color: "#0F766E"\n---\n\n# Body\n\nText.'

        result = markdown_to_email(source)

        assert result["text"] == "Body\n\nText.\n"
        assert "accent_color" not in result["text"]

    def test_markdown_to_email_text_has_no_html_or_markdown_syntax(self) -> None:
        """Rendered text leaks no HTML tags, Markdown syntax or directives."""
        source = (
            "# Title\n\n"
            "**Bold** and a [link](https://example.com) in prose.\n\n"
            "- first\n- second\n\n"
            "> quoted\n\n"
            "| A | B |\n|---|---|\n| 1 | 2 |\n\n"
            "```python\nprint(1)\n```\n\n"
            "::: columns\n::: column\nLeft.\n:::\n::: column\nRight.\n:::\n:::\n"
        )

        text = markdown_to_email(source)["text"]

        assert ":::" not in text
        assert "**" not in text
        assert "```" not in text
        assert "[link](" not in text
        assert "|" not in text
        assert "# Title" not in text
        assert "<strong>" not in text
        assert "<a " not in text
        assert "<img " not in text

    def test_contract_example_end_to_end(self) -> None:
        """The worked example in the plaintext contract renders exactly."""
        source = (
            "---\n"
            'accent_color: "#0F766E"\n'
            "---\n"
            "\n"
            "# Welcome\n"
            "\n"
            "Read the [guide](https://example.com/guide) before you start, then "
            "check the\n"
            "[FAQ](https://example.com/faq) for the details you need.\n"
            "\n"
            "- First item\n"
            "- Second item\n"
            "\n"
            "> Ship small, ship often.\n"
            "\n"
            "| Plan | Price |\n"
            "|:-----|------:|\n"
            "| Pro  | $12   |\n"
            "\n"
            "```python\n"
            'print("hi")\n'
            "```\n"
            "\n"
            "---\n"
            "\n"
            "::: columns\n"
            "::: column\n"
            "Left column.\n"
            ":::\n"
            "::: column\n"
            "Right column.\n"
            ":::\n"
            ":::\n"
            "\n"
            "![Logo](https://example.com/logo.png)\n"
            "\n"
            "A note.[^1]\n"
            "\n"
            "[^1]: The footnote text.\n"
        )

        expected = (
            "Welcome\n"
            "\n"
            "Read the guide (https://example.com/guide) before you start, then check\n"
            "the FAQ (https://example.com/faq) for the details you need.\n"
            "\n"
            "- First item\n"
            "- Second item\n"
            "\n"
            "> Ship small, ship often.\n"
            "\n"
            "Plan\tPrice\n"
            "Pro\t$12\n"
            "\n"
            '    print("hi")\n'
            "\n"
            "---\n"
            "\n"
            "Left column.\n"
            "\n"
            "Right column.\n"
            "\n"
            "Logo (https://example.com/logo.png)\n"
            "\n"
            "A note.[1]\n"
            "\n"
            "[1] The footnote text.\n"
        )

        assert markdown_to_email(source)["text"] == expected
