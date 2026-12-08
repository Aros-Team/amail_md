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
Callout builder: converts a ``callout`` GenericToken to a Callout model.

A ``callout`` token is atomic and owns the ordinary block tokens of its body.
The parser preserves the authored positional variant in ``attrs["variant"]``
and never injects a default, so the builder applies ``info`` when the attribute
is absent and validates the four supported variants. Body tokens are segmented
recursively, preserving their authored source positions.
"""

from amail_md.core.models.email_structure.callout import CALLOUT_VARIANTS, Callout
from amail_md.core.ports.generic_token import GenericToken

from ..registry import register_builder

_DEFAULT_VARIANT = "info"


@register_builder("callout")
def build_callout(token: GenericToken) -> Callout:
    """
    Build a Callout from a callout token, segmenting the body recursively.

    The authored ``variant`` is preserved; when absent it defaults to
    ``info``. The variant must be one of ``info``, ``success``, ``warning`` or
    ``error``. Every block token between the directive markers is segmented
    with the same engine used for the document body, so children are typed
    elements with their own source positions. An empty body yields an empty
    children list.

    The lazy import avoids a circular dependency: the engine imports the
    builder package at module load, so ``segment`` is resolved at call time.

    Args:
        token: A GenericToken of type ``callout``.

    Returns:
        A Callout EmailStructure instance.

    Raises:
        ValueError: If the token carries a variant outside the supported set.

    """
    from ..engine import segment

    variant = token.attrs.get("variant", _DEFAULT_VARIANT)
    if variant not in CALLOUT_VARIANTS:
        raise ValueError(
            f"Unsupported callout variant {variant!r}; expected one of "
            f"{', '.join(CALLOUT_VARIANTS)}"
        )
    callout = Callout(children=segment(token.children), variant=variant)
    callout.line = token.line
    callout.column = token.column
    return callout
