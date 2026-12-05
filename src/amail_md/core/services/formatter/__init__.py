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
Canonical Markdown formatter service.

The public entry point is :func:`format_markdown`, a pure function that maps a
Markdown string to its house-style form. It is re-exported from
:mod:`amail_md` and used by the ``amail-md format`` CLI command. The engine has
no ``typer`` dependency, so library users can format Markdown without the CLI
stack.
"""

from amail_md.core.services.formatter.engine import format_markdown

__all__ = ["format_markdown"]
