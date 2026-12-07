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

"""Footnotes MJML node: renders Footnotes to an ordered ``<mj-text>`` section."""

from amail_md.core.models.email_structure.footnotes import Footnote, Footnotes

from ..registry import register_node


def _render_note(note: Footnote) -> str:
    """
    Render one note as a list item with paragraphs and a backlink.

    Args:
        note: The note to render.

    Returns:
        A ``<li>`` fragment anchored at ``id="fn-<number>"``.

    """
    paragraphs = "".join(f"<p>{text}</p>" for text in note.paragraphs)
    backlink = (
        f' <a href="#fnref-{note.number}" '
        f'aria-label="Back to reference {note.number}">↩</a>'
    )
    return f'<li id="fn-{note.number}">{paragraphs}{backlink}</li>'


@register_node(Footnotes)
def render_footnotes(element: Footnotes) -> str:
    """
    Render a Footnotes element to an MJML ``<mj-text>`` section.

    The section is an ordered list at the end of the document. Each item is
    anchored by the numeric index (never the authored label) and links back to
    the superscript reference. Body type and link color come from the theme
    ``mj-all`` attributes and stylesheet.

    Args:
        element: The Footnotes EmailStructure to render.

    Returns:
        An MJML string with an ordered footnotes section.

    """
    notes_html = "".join(_render_note(note) for note in element.notes)
    return (
        "<mj-text>"
        '<section class="footnotes">'
        "<h4>Footnotes</h4>"
        f"<ol>{notes_html}</ol>"
        "</section>"
        "</mj-text>"
    )
