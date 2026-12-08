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

"""Rating builder: converts a ``rating`` GenericToken to a Rating model."""

from __future__ import annotations

from amail_md.core.models.email_structure.rating import Rating
from amail_md.core.ports.generic_token import GenericToken

from ..registry import register_builder

_MIN_VALUE = 1
_MAX_VALUE = 5


@register_builder("rating")
def build_rating(token: GenericToken) -> Rating:
    """
    Build a Rating from a rating token.

    The parser validates the ``::: rating N`` opener and stores the canonical
    integer in ``attrs["value"]``, so a valid token always carries 1..5. The
    builder repeats the range check for synthetic tokens and raises instead of
    silently defaulting the score.

    Args:
        token: A GenericToken of type ``rating``.

    Returns:
        A Rating carrying the authored value and source position.

    Raises:
        ValueError: If the token has no value or the value is not an integer
            from 1 to 5.

    """
    raw = token.attrs.get("value")
    if raw is None:
        raise ValueError("Missing rating value attribute")
    try:
        value = int(raw)
    except ValueError:
        raise ValueError(
            f"Invalid rating value {raw!r}; expected an integer from 1 to 5"
        ) from None
    if not _MIN_VALUE <= value <= _MAX_VALUE:
        raise ValueError(
            f"Invalid rating value {raw!r}; expected an integer from 1 to 5"
        )
    rating = Rating(value=value)
    rating.line = token.line
    rating.column = token.column
    return rating
