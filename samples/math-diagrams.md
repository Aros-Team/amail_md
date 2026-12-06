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

# Math & diagrams

Math and flow diagrams render as email-safe HTML: no images, no SVG and no
external assets. Everything below is text, nested tables and Unicode glyphs.

## Inline and display math

The area of a square is $x^2$, the $i$-th term is $a_i$, the ratio is
$\frac{a}{b}$ and the length is $\sqrt{x}$. Greek letters and operators work
too: $\alpha + \beta \le \infty$.

$$
x = \frac{-b \pm \sqrt{b^2 - 4ac}}{2a}
$$

## A decision flow

```mermaid
flowchart TD
  A[Start] --> B{Valid?}
  B -->|Yes| C[Send]
  B -->|No| D[Fix]
```

When the request is valid, send it. Otherwise, fix the input and try again.
Read the [math and diagrams guide](https://example.com/math-and-diagrams) for
the supported syntax.
