"""
Tests for verify_markdown() linter.

The public linter runs the same parse -> segment -> lint pipeline as the
renderer, so button detection uses the ``{.button}`` class syntax and findings
are mapped back to source line numbers.

Test naming: test_<unit>_<behavior>_<condition>.
AAA pattern: Arrange → Act → Assert.
"""

from __future__ import annotations

from amail_md.core.models.email_structure.button import Button
from amail_md.core.models.email_structure.callout import Callout
from amail_md.core.models.email_structure.card import Card
from amail_md.core.models.email_structure.image import Image
from amail_md.core.models.email_structure.link import Link
from amail_md.core.services.linter.engine import Linter


class TestVerifyMarkdownImport:
    """Tests for verify_markdown import."""

    def test_verify_markdown_can_be_imported(self) -> None:
        """verify_markdown must be importable from amail_md."""
        from amail_md import verify_markdown

        assert callable(verify_markdown)

    def test_verify_markdown_returns_list(self) -> None:
        """verify_markdown must return a list."""
        from amail_md import verify_markdown

        result = verify_markdown("# Hello")
        assert isinstance(result, list)


class TestVerifyMarkdownValid:
    """Tests for valid markdown input."""

    def test_valid_heading_returns_empty(self) -> None:
        """Valid heading should return no errors."""
        from amail_md import verify_markdown

        errors = verify_markdown("# Hello World")
        assert errors == []

    def test_valid_paragraph_returns_empty(self) -> None:
        """Valid paragraph should return no errors."""
        from amail_md import verify_markdown

        errors = verify_markdown("This is a paragraph.")
        assert errors == []

    def test_valid_link_returns_empty(self) -> None:
        """Valid link with absolute URL should return no errors."""
        from amail_md import verify_markdown

        errors = verify_markdown("[Click](https://example.com)")
        assert errors == []

    def test_valid_button_returns_empty(self) -> None:
        """Valid button with the segmenter syntax should return no errors."""
        from amail_md import verify_markdown

        errors = verify_markdown("[Click](https://example.com){.button}")
        assert errors == []

    def test_valid_image_returns_empty(self) -> None:
        """Valid image with alt text should return no errors."""
        from amail_md import verify_markdown

        errors = verify_markdown("![Alt text](https://example.com/photo.jpg)")
        assert errors == []

    def test_emptymarkdown_returns_empty(self) -> None:
        """Empty markdown should return no errors."""
        from amail_md import verify_markdown

        errors = verify_markdown("")
        assert errors == []


class TestVerifyMarkdownInvalid:
    """Tests for invalid markdown input."""

    def test_link_relative_url_returns_warning(self) -> None:
        """Link with relative URL should return warning."""
        from amail_md import verify_markdown

        errors = verify_markdown("[Click](/page)")
        assert len(errors) == 1
        error = errors[0]
        assert error.code == "LINK_RELATIVE_URL"
        assert error.message == "Link 'Click' uses relative URL: /page"
        assert error.severity == "warning"
        assert error.line == 1

    def test_button_relative_url_returns_warning(self) -> None:
        """Button using {.button} with a relative URL should return a warning."""
        from amail_md import verify_markdown

        errors = verify_markdown("[Click](/page){.button}")
        assert len(errors) == 1
        error = errors[0]
        assert error.code == "BUTTON_RELATIVE_URL"
        assert error.message == "Button 'Click' uses relative URL: /page"
        assert error.severity == "warning"
        assert error.line == 1

    def test_legacy_button_syntax_is_not_reported(self) -> None:
        """The old {{button}} syntax is not a segmenter button, so it is ignored."""
        from amail_md import verify_markdown

        errors = verify_markdown('{{button href="/page" text="Click"}}')
        assert errors == []

    def test_image_relative_url_returns_warning(self) -> None:
        """Image with relative URL should return warning."""
        from amail_md import verify_markdown

        errors = verify_markdown("![Alt](/photo.jpg)")
        assert len(errors) == 1
        error = errors[0]
        assert error.code == "IMAGE_RELATIVE_URL"
        assert error.message == "Image uses relative URL: /photo.jpg"
        assert error.severity == "warning"
        assert error.line == 1

    def test_image_missing_alt_returns_warning(self) -> None:
        """Image without alt text should return warning."""
        from amail_md import verify_markdown

        errors = verify_markdown("![](https://example.com/photo.jpg)")
        assert len(errors) == 1
        error = errors[0]
        assert error.code == "IMAGE_MISSING_ALT"
        assert (
            error.message == "Image is missing alt text: https://example.com/photo.jpg"
        )
        assert error.severity == "warning"
        assert error.line == 1

    def test_multiple_errors_returns_all(self) -> None:
        """Multiple issues should return all errors."""
        from amail_md import verify_markdown

        md = """
[Link1](/page1)
[Link2](/page2)
"""
        errors = verify_markdown(md)
        assert len(errors) == 2
        assert all(e.code == "LINK_RELATIVE_URL" for e in errors)
        assert [e.message for e in errors] == [
            "Link 'Link1' uses relative URL: /page1",
            "Link 'Link2' uses relative URL: /page2",
        ]


class TestRelativeUrlRules:
    """The URL rules operate directly on EmailStructure models."""

    def test_link_rule_reports_link_relative_url(self) -> None:
        """A Link with a relative href must produce LINK_RELATIVE_URL."""
        errors = Linter().run([Link(href="/page", text="Click")])

        assert len(errors) == 1
        error = errors[0]
        assert error.code == "LINK_RELATIVE_URL"
        assert error.message == "Link 'Click' uses relative URL: /page"
        assert error.severity == "warning"

    def test_button_rule_reports_button_relative_url(self) -> None:
        """A Button with a relative href must produce BUTTON_RELATIVE_URL."""
        errors = Linter().run([Button(href="/page", text="Click")])

        assert len(errors) == 1
        error = errors[0]
        assert error.code == "BUTTON_RELATIVE_URL"
        assert error.message == "Button 'Click' uses relative URL: /page"
        assert error.severity == "warning"

    def test_image_rule_reports_image_relative_url(self) -> None:
        """An Image with a relative src must produce IMAGE_RELATIVE_URL."""
        errors = Linter().run([Image(src="/photo.jpg", alt="Alt")])

        assert len(errors) == 1
        error = errors[0]
        assert error.code == "IMAGE_RELATIVE_URL"
        assert error.message == "Image uses relative URL: /photo.jpg"
        assert error.severity == "warning"

    def test_image_rule_reports_missing_alt(self) -> None:
        """An Image without alt text must produce IMAGE_MISSING_ALT."""
        errors = Linter().run([Image(src="https://example.com/photo.jpg", alt="")])

        assert len(errors) == 1
        error = errors[0]
        assert error.code == "IMAGE_MISSING_ALT"
        assert (
            error.message == "Image is missing alt text: https://example.com/photo.jpg"
        )
        assert error.severity == "warning"

    def test_absolute_urls_produce_no_errors(self) -> None:
        """Absolute Link and Image URLs must not produce URL warnings."""
        elements = [
            Link(href="https://example.com/page", text="Click"),
            Image(src="https://example.com/photo.jpg", alt="Alt"),
        ]

        assert Linter().run(elements) == []


class TestLineMapping:
    """Findings must be mapped back to the original source lines."""

    def test_frontmatter_line_offset_is_applied(self) -> None:
        """A finding after frontmatter must report its original line."""
        from amail_md import verify_markdown

        source = "---\nsubject: Test\n---\n\n[Click](/page)"
        errors = verify_markdown(source)

        assert len(errors) == 1
        assert errors[0].line == 5

    def test_multiline_link_maps_to_link_start_line(self) -> None:
        """Comrak reports the link start line for a multiline link."""
        from amail_md import verify_markdown

        source = "[Click](\n  /page\n)"
        errors = verify_markdown(source)

        assert len(errors) == 1
        assert errors[0].line == 1


class TestValidationError:
    """Tests for ValidationError structure."""

    def test_error_has_required_fields(self) -> None:
        """ValidationError must have all required fields."""
        from amail_md import verify_markdown

        errors = verify_markdown("[Click](/page)")
        assert len(errors) > 0
        error = errors[0]
        assert hasattr(error, "line")
        assert hasattr(error, "column")
        assert hasattr(error, "code")
        assert hasattr(error, "message")
        assert hasattr(error, "suggestion")
        assert hasattr(error, "severity")

    def test_error_line_is_positive_int(self) -> None:
        """ValidationError.line must be a positive integer."""
        from amail_md import verify_markdown

        errors = verify_markdown("[Click](/page)")
        assert len(errors) > 0
        assert isinstance(errors[0].line, int)
        assert errors[0].line > 0

    def test_error_severity_is_valid(self) -> None:
        """ValidationError.severity must be error, warning, or info."""
        from amail_md import verify_markdown

        errors = verify_markdown("[Click](/page)")
        assert len(errors) > 0
        assert errors[0].severity in ("error", "warning", "info")

    def test_error_code_is_string(self) -> None:
        """ValidationError.code must be a string."""
        from amail_md import verify_markdown

        errors = verify_markdown("[Click](/page)")
        assert len(errors) > 0
        assert isinstance(errors[0].code, str)

    def test_error_message_is_string(self) -> None:
        """ValidationError.message must be a string."""
        from amail_md import verify_markdown

        errors = verify_markdown("[Click](/page)")
        assert len(errors) > 0
        assert isinstance(errors[0].message, str)

    def test_error_suggestion_is_string(self) -> None:
        """ValidationError.suggestion must be a string."""
        from amail_md import verify_markdown

        errors = verify_markdown("[Click](/page)")
        assert len(errors) > 0
        assert isinstance(errors[0].suggestion, str)


class TestVerifyMarkdownEdgeCases:
    """Tests for edge cases."""

    def test_whitespace_only_returns_empty(self) -> None:
        """Whitespace-only markdown should return no errors."""
        from amail_md import verify_markdown

        errors = verify_markdown("   \n\n   ")
        assert errors == []

    def test_frontmatter_only_returns_empty(self) -> None:
        """Frontmatter-only markdown should return no errors."""
        from amail_md import verify_markdown

        errors = verify_markdown("---\nsubject: Test\n---")
        assert errors == []

    def test_frontmatter_link_like_metadata_ignored(self) -> None:
        """Link-like text inside frontmatter must not be linted."""
        from amail_md import verify_markdown

        source = '---\nsubject: "[Click](/x)"\n---\n# Hello'
        errors = verify_markdown(source)
        assert errors == []

    def test_unicode_text_returns_empty(self) -> None:
        """Unicode text should return no errors."""
        from amail_md import verify_markdown

        errors = verify_markdown("# Héllo Wörld 🌍")
        assert errors == []


class TestInlineRefLinting:
    """Rules inspect inline refs inside mixed paragraphs and headings."""

    def test_relative_link_inside_mixed_paragraph_is_reported(self) -> None:
        """A relative link surrounded by text must still be linted."""
        from amail_md import verify_markdown

        errors = verify_markdown("Visit [our site](/page) now")

        assert [error.code for error in errors] == ["LINK_RELATIVE_URL"]
        assert errors[0].message == "Link 'our site' uses relative URL: /page"

    def test_relative_link_inside_heading_is_reported(self) -> None:
        """A relative link inside a heading must be linted at its own line."""
        from amail_md import verify_markdown

        errors = verify_markdown("# Visit [our site](/page) now")

        assert [error.code for error in errors] == ["LINK_RELATIVE_URL"]
        assert errors[0].line == 1

    def test_relative_image_inside_mixed_paragraph_is_reported(self) -> None:
        """A relative inline image must produce IMAGE_RELATIVE_URL."""
        from amail_md import verify_markdown

        errors = verify_markdown("Text ![a cat](/cat.png) after")

        assert [error.code for error in errors] == ["IMAGE_RELATIVE_URL"]
        assert errors[0].message == "Image uses relative URL: /cat.png"

    def test_empty_link_text_inside_paragraph_is_reported(self) -> None:
        """A link with empty text inside prose must produce LINK_EMPTY_TEXT."""
        from amail_md import verify_markdown

        errors = verify_markdown("Text [](/page) after")

        by_code = {error.code: error for error in errors}
        assert by_code["LINK_EMPTY_TEXT"].message == "Link has empty text"

    def test_missing_image_src_inside_paragraph_is_reported(self) -> None:
        """An inline image without a src must produce IMAGE_MISSING_SRC."""
        from amail_md import verify_markdown

        errors = verify_markdown("Text ![a cat]() after")

        by_code = {error.code: error for error in errors}
        assert by_code["IMAGE_MISSING_SRC"].message == "Image is missing a src"

    def test_missing_image_alt_inside_heading_is_reported(self) -> None:
        """An inline image without alt text inside a heading must be linted."""
        from amail_md import verify_markdown

        errors = verify_markdown("# Photo ![](/cat.png)")

        by_code = {error.code: error for error in errors}
        assert by_code["IMAGE_MISSING_ALT"].message == (
            "Image is missing alt text: /cat.png"
        )
        assert by_code["IMAGE_MISSING_ALT"].line == 1


class TestColumnLinting:
    """The linter walks nested column children exactly once."""

    def test_relative_link_inside_column_is_reported_at_cell_line(self) -> None:
        """A lone link inside a cell is linted at the cell body line."""
        from amail_md import verify_markdown

        source = "::: columns\n::: column\n[Bad](/relative)\n:::\n:::\n"

        errors = verify_markdown(source)

        assert len(errors) == 1
        assert errors[0].code == "LINK_RELATIVE_URL"
        assert errors[0].message == "Link 'Bad' uses relative URL: /relative"
        assert errors[0].line == 3

    def test_empty_link_text_inside_column_is_reported(self) -> None:
        """An inline link inside a cell paragraph is linted at its own line."""
        from amail_md import verify_markdown

        source = "::: columns\n::: column\nText [](/x) after\n:::\n:::\n"

        errors = verify_markdown(source)

        by_code = {error.code: error for error in errors}
        assert by_code["LINK_EMPTY_TEXT"].line == 3

    def test_top_level_and_column_findings_are_not_duplicated(self) -> None:
        """Each offending link is reported once with its authored line."""
        from amail_md import verify_markdown

        source = (
            "[Top](/top)\n"
            "\n"
            "::: columns\n"
            "::: column\n"
            "[Cell](/cell)\n"
            ":::\n"
            ":::\n"
        )

        errors = verify_markdown(source)

        assert [error.code for error in errors] == [
            "LINK_RELATIVE_URL",
            "LINK_RELATIVE_URL",
        ]
        assert [error.line for error in errors] == [1, 5]


class TestCardCalloutLinting:
    """The linter walks card and callout children exactly once."""

    def test_relative_link_inside_card_is_reported_once(self) -> None:
        """A relative Link child of a Card produces one finding."""
        errors = Linter().run([Card(children=[Link(href="/relative", text="Bad")])])

        assert [error.code for error in errors] == ["LINK_RELATIVE_URL"]
        assert errors[0].message == "Link 'Bad' uses relative URL: /relative"

    def test_relative_button_inside_callout_is_reported_once(self) -> None:
        """A relative Button child of a Callout produces one finding."""
        errors = Linter().run([Callout(children=[Button(href="/relative", text="Go")])])

        assert [error.code for error in errors] == ["BUTTON_RELATIVE_URL"]
        assert errors[0].message == "Button 'Go' uses relative URL: /relative"

    def test_verify_markdown_card_nested_link_uses_authored_line(self) -> None:
        """A nested link is linted at its body line, not the card opener."""
        from amail_md import verify_markdown

        source = "::: card\nText [](/x) after\n:::\n"

        errors = verify_markdown(source)

        by_code = {error.code: error for error in errors}
        assert by_code["LINK_EMPTY_TEXT"].line == 2

    def test_verify_markdown_callout_nested_image_is_not_duplicated(self) -> None:
        """A nested relative image is reported once, never per recursion."""
        from amail_md import verify_markdown

        source = "::: callout\n![a](/cat.png)\n:::\n"

        errors = verify_markdown(source)

        assert [error.code for error in errors] == ["IMAGE_RELATIVE_URL"]


class TestResourcesOriginLintPolicy:
    """``resources-origin`` resolves images, so their relative warning is dropped."""

    def test_markdown_to_email_suppresses_resolved_relative_image_warning(self) -> None:
        """A relative image with resources-origin is resolved, so not a warning."""
        from amail_md import markdown_to_email

        source = '---\nresources-origin: "/amail_md/"\n---\n![Alt](images/x.jpg)'

        result = markdown_to_email(source)

        assert [warning.code for warning in result["warnings"]] == []
        assert 'src="/amail_md/images/x.jpg"' in result["html"]

    def test_markdown_to_email_keeps_image_warning_without_origin(self) -> None:
        """Without resources-origin a relative image is still a warning."""
        from amail_md import markdown_to_email

        result = markdown_to_email("![Alt](images/x.jpg)")

        assert [warning.code for warning in result["warnings"]] == [
            "IMAGE_RELATIVE_URL"
        ]

    def test_markdown_to_email_keeps_relative_link_warning_with_origin(self) -> None:
        """resources-origin resolves images only, never relative links."""
        from amail_md import markdown_to_email

        source = '---\nresources-origin: "/amail_md/"\n---\n[Click](/page)'

        result = markdown_to_email(source)

        assert [warning.code for warning in result["warnings"]] == ["LINK_RELATIVE_URL"]

    def test_markdown_to_email_keeps_absolute_image_warning_free_with_origin(
        self,
    ) -> None:
        """An absolute image needs no rewriting and stays warning-free."""
        from amail_md import markdown_to_email

        source = (
            '---\nresources-origin: "/amail_md/"\n---\n'
            "![Alt](https://example.com/x.jpg)"
        )

        result = markdown_to_email(source)

        assert [warning.code for warning in result["warnings"]] == []

    def test_verify_markdown_keeps_image_warning_with_frontmatter_origin(self) -> None:
        """verify_markdown has no resolved theme, so the warning remains."""
        from amail_md import verify_markdown

        source = '---\nresources-origin: "/amail_md/"\n---\n![Alt](images/x.jpg)'

        errors = verify_markdown(source)

        assert [error.code for error in errors] == ["IMAGE_RELATIVE_URL"]


class TestDataComponentLeaves:
    """Kpis, Steps and Rating are linter leaves, never recursed into."""

    def test_iter_elements_yields_each_data_component_once(self) -> None:
        """iter_elements returns the three data elements unchanged."""
        from amail_md.core.models.email_structure.kpis import KpiItem, Kpis
        from amail_md.core.models.email_structure.rating import Rating
        from amail_md.core.models.email_structure.steps import StepItem, Steps
        from amail_md.core.services.linter.engine import iter_elements

        elements = [
            Kpis(items=[KpiItem(label="Revenue", value="1")]),
            Steps(items=[StepItem(text="Done", state="done")]),
            Rating(value=4),
        ]

        assert list(iter_elements(elements)) == elements

    def test_linter_valid_data_components_have_no_findings(self) -> None:
        """Valid kpis, steps and rating blocks produce no lint findings."""
        from amail_md import verify_markdown

        source = (
            "::: kpis\n- Revenue: 1\n:::\n\n"
            "::: steps\n- [x] Done\n- [ ] Next\n:::\n\n"
            "::: rating 4\n:::\n"
        )

        assert verify_markdown(source) == []

    def test_linter_does_not_inspect_data_component_text_for_links(self) -> None:
        """A URL-shaped label is plain text, not a nested Link to lint."""
        from amail_md import verify_markdown

        source = "::: kpis\n- Homepage: /relative\n:::\n"

        assert verify_markdown(source) == []

    def test_iter_elements_yields_visualization_leaves_once(self) -> None:
        """Chart and Sparkline are leaves yielded exactly once."""
        from amail_md.core.models.email_structure.chart import Chart, ChartItem
        from amail_md.core.models.email_structure.sparkline import Sparkline
        from amail_md.core.services.linter.engine import iter_elements

        elements = [
            Chart(items=[ChartItem(label="A", value=1.0)]),
            Sparkline(values=[1.0, 2.0]),
        ]

        assert list(iter_elements(elements)) == elements

    def test_linter_valid_visualizations_have_no_findings(self) -> None:
        """Valid chart and sparkline blocks produce no lint findings."""
        from amail_md import verify_markdown

        source = (
            "::: chart\n- Groceries: 420\n:::\n\n" "::: sparkline\n- 12\n- 18\n:::\n"
        )

        assert verify_markdown(source) == []
