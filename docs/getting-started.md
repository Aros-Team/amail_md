# Getting Started

## Prerequisites

- Python 3.13+

## Installation

```bash
pip install amail-md
```

Or with [uv](https://docs.astral.sh/uv/):

```bash
uv add amail-md
```

## Basic Usage

### From Python

```python
from amail_md import markdown_to_email

result = markdown_to_email("# Hello\n\nWorld")
print(result["html"])
```

### From the CLI

```bash
echo "# Hello\n\nWorld" | amail-md
```

### With Theme

The default theme is white-minimal. Theme tokens are flat frontmatter keys and
every one is optional; omitted tokens use the documented default. Override only
what you need:

```python
from amail_md import markdown_to_email

md = """
---
font_size: 16px
line_height: 1.6
surface_color: "#FFFFFF"
content_padding: 32px
h1_size: 32px
accent_color: "#0F766E"
---

# Welcome

Your content here.
"""

result = markdown_to_email(md)
```

See the [Theme v2 contract](planning/contracts.md#theme-v2) for every token and
its default.

## What You Get

| Field | Description |
|-------|-------------|
| `result["html"]` | Email-safe HTML (responsive, inline styles) |
| `result["text"]` | text/plain fallback |
| `result["meta"]` | Extracted metadata (subject, preheader…) |
| `result["warnings"]` | Optional conversion warnings |
