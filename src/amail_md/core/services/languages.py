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
Canonical allowlist of code-block languages.

One set is shared by both consumers of the language policy:

- the syntax-highlighting adapter decides whether a fence is highlighted;
- the ``code_block_unsupported`` lint rule decides whether a fence is
  reported.

Keeping a single source of truth prevents the two from disagreeing. Matching
is case-insensitive; callers normalize with ``str.strip().lower()``. ``text``
and ``plaintext`` are deliberately absent: an unset or plain-text language is
rendered as plain ``<pre><code>`` and is not a highlight language.
"""

from __future__ import annotations

#: Language names accepted for highlighting and linting, with common aliases.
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
