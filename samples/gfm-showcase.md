---
font_family: "'Courier New', Courier, monospace"
h1_font_family: "'Trebuchet MS', Helvetica, sans-serif"
h2_font_family: "'Trebuchet MS', Helvetica, sans-serif"
background_color: "#FAFAF8"
surface_color: "#FFFFFF"
text_color: "#151A1A"
accent_color: "#0F766E"
border_radius: "10px"
content_width: "600px"
---

# GFM showcase

This sample exercises **bold**, *italic*, ~~struck~~ and `inline code`, plus
[a normal link](https://github.com/Aros-Team/amail_md) and a bare autolink:
https://github.com/Aros-Team/amail_md/tree/main/docs.

::: spacer height="24px"
:::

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

## Side by side

::: columns gap="24px"

::: column width="50%"
**Author once.** Keep a single Markdown source for every message.
:::

::: column width="50%"
**Send anywhere.** Table-based HTML survives the pickiest email client.
:::

:::

[Render this sample](https://github.com/Aros-Team/amail_md){.button}
