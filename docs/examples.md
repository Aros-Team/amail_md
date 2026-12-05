# Examples

## Simple Email

```python
from amail_md import markdown_to_email

md = """
---
subject: Welcome!
---

# Welcome to Our Service

Thanks for signing up. Here's what you need to know:

- **Step 1**: Verify your email
- **Step 2**: Complete your profile
- **Step 3**: Start creating

[Get Started](https://example.com/start)
"""

result = markdown_to_email(md)
```

## With Buttons

```markdown
---
subject: Launch Announcement
---

# We Just Launched!

Try our new product today.

[Learn More](https://example.com){.button}
```

## Multi-Column Layout

```markdown
---
subject: Monthly Digest
---

::: columns

::: column

### Left Side

Content for the left column.

:::

::: column

### Right Side

Content for the right column.

:::

:::
```

## Custom Theme

```python
from amail_md import markdown_to_email

md = """
---
subject: Branded Email
theme:
  primary_color: "#1a73e8"
  secondary_color: "#ea4335"
  font_family: "Roboto, sans-serif"
  content_width: 600
---

# Branded Content

This email uses a custom theme.
"""

result = markdown_to_email(md)
```

## With Plaintext Fallback

```python
from amail_md import markdown_to_email

result = markdown_to_email("# Hello\n\nWorld")

# Use both in your email client
email_body = result["html"]
email_text = result["text"]
```

## Format Markdown

Normalize a template to the canonical house style without changing its
meaning. Frontmatter and fenced-code content are preserved byte-for-byte.

```python
from amail_md import format_markdown

source = "#   Title\n\n\nSome __bold__ and *italic* text.\n"
print(format_markdown(source))
# # Title
#
# Some **bold** and _italic_ text.
```

From the CLI:

```bash
# Print the canonical Markdown to stdout (default)
amail-md format bienvenida.md

# Rewrite in place
amail-md format --write bienvenida.md

# Check in CI: exit 1 if the file would change
amail-md format --check bienvenida.md
```

