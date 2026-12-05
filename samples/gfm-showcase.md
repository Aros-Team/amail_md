---
font_family: "Helvetica, Arial, sans-serif"
h1_font_family: "Georgia, 'Times New Roman', serif"
h2_font_family: "Georgia, 'Times New Roman', serif"
background_color: "#FAFAF8"
text_color: "#151A1A"
accent_color: "#0F766E"
border_radius: "10px"
content_width: "600px"
---

# GFM showcase

This sample exercises **bold**, *italic*, ~~struck~~ and `inline code`, plus
[a normal link](https://example.com) and a bare autolink:
https://example.com/docs.

## A quick checklist

- [x] Write the Markdown
- [x] Render the email
- [ ] Send it to a real inbox

## Alignment at a glance

| Feature | Default | Centered | Right |
| :------ | :-----: | :------: | ----: |
| Tables | yes | yes | yes |
| Lists | yes | yes | yes |
| Code | yes | yes | yes |

> Markdown is the source. HTML is the destination. The pipeline stays out of
> your way.

## A small function

```python
def greet(name: str) -> str:
    return f"Hello, {name}!"
```

A footnote keeps long asides out of the flow.[^1]

[^1]: This note is rendered at the end of the document.

## Layout syntax

Spacers and columns use the container syntax documented in the email structure
guide:

```
::: spacer
:::

::: columns

::: column
Left column.
:::

::: column
Right column.
:::

:::
```

[Render this sample](https://example.com/render){.button}
