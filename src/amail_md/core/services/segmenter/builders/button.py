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
Button builder: classifies a ``link_open`` token as Button or Link.

The ``attrs_plugin`` from ``mdit-py-plugins`` injects the IAL classes into the
link token's ``class`` attribute. A link is a button only when one of its
classes is ``button`` or starts with ``button-``::

    [Click me](https://example.com){.button}                 -> Button (primary)
    [Learn More](https://example.com){.button-secondary}     -> Button (secondary)
    [Shop Sale](https://example.com){.button color="#dc2626"} -> Button with color

Plain links and links carrying unrelated classes are delegated to
:func:`amail_md.core.services.segmenter.builders.link.build_link` and become
Link structures instead of Button structures.
"""

from amail_md.core.models.email_structure.button import Button
from amail_md.core.models.email_structure.link import Link
from amail_md.core.ports.generic_token import GenericToken

from ..registry import register_builder
from .link import build_link


def _is_button(attrs: dict[str, str]) -> bool:
    """
    Check if attrs indicate a button element.

    The attrs_plugin produces ``class: button`` for ``{.button}`` syntax and
    ``class: button-secondary`` for variants. Any class equal to ``button`` or
    starting with ``button-`` marks the token as a button.

    Args:
        attrs: The attrs dictionary from the GenericToken.

    Returns:
        True if the element is a button.

    """
    css_class = attrs.get("class", "")
    return any(
        part == "button" or part.startswith("button-") for part in css_class.split()
    )


def _parse_variant(attrs: dict[str, str]) -> str:
    """
    Extract the variant from attrs dict.

    The attrs_plugin may produce ``class: button-secondary`` etc.
    The variant is the part after ``button-``.

    Args:
        attrs: The attrs dictionary from the GenericToken.

    Returns:
        The variant name (e.g. 'primary', 'secondary', 'success').

    """
    css_class = attrs.get("class", "")
    for part in css_class.split():
        if part == "button":
            return "primary"
        if part.startswith("button-"):
            return part[7:]
    return "primary"


def _parse_color(attrs: dict[str, str]) -> str | None:
    """
    Extract a custom color from attrs dict.

    The ``color`` attribute may appear as a separate key when the markdown
    uses ``{.button color="#dc2626"}``.

    Args:
        attrs: The attrs dictionary from the GenericToken.

    Returns:
        The hex color string, or None if not specified.

    """
    return attrs.get("color")


@register_builder("link_open")
def build_button(token: GenericToken) -> Button | Link:
    """
    Classify a link_open token and build a Button or a Link.

    Tokens carrying a ``button`` or ``button-*`` class produce a Button.
    All other tokens are delegated to
    :func:`amail_md.core.services.segmenter.builders.link.build_link` and
    produce a Link.

    Args:
        token: A GenericToken of type ``link_open``.

    Returns:
        A Button when the token has a button class, otherwise a Link.

    """
    if not _is_button(token.attrs):
        return build_link(token)

    href = token.attrs.get("href", token.tag)
    text = token.content
    variant = _parse_variant(token.attrs)
    color = _parse_color(token.attrs)
    border_radius = token.attrs.get("border-radius", "8px")
    width = token.attrs.get("width")

    return Button(
        href=href,
        text=text,
        variant=variant,
        color=color,
        width=width,
        border_radius=border_radius,
    )
