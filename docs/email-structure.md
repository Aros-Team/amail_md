# Email Structure

Galería de elementos disponibles para construir emails. Cada elemento se escribe en Markdown y se convierte automáticamente a HTML seguro para email.

<!-- TODO: Agregar screenshots de cada elemento cuando la API funcione -->

---

## Theme (Theme v2)

El tema por defecto es **white-minimal**: fondo blanco, una tarjeta de contenido
con borde sutil, texto oscuro y un acento teal. Todos los tokens son opcionales y
configurables desde el frontmatter YAML (claves planas, sin un bloque `theme:`
anidado); los que se omiten toman el valor por defecto. Las claves desconocidas
se ignoran. Ejemplo de personalización:

```yaml
---
font_size: 17px
line_height: 1.65
surface_color: "#FFFFFF"
content_padding: 32px
card_padding: 24px
h1_size: 30px
---
```

Esto mantiene el aspecto minimal pero ajusta tipografía y espaciado. Se pueden
configurar colores (`background_color`, `surface_color`, `text_color`,
`muted_color`, `heading_color`, `border_color`, `accent_color`,
`button_text_color`, `table_header_background`, `quote_background`,
`quote_border_color`, `code_background`), tipografía (`font_size`,
`line_height`, `h1_size`..`h6_size`, `heading_line_height`), y layout/espaciado
(`content_width`, `content_padding`, `card_padding`, `content_radius`,
`block_spacing`, `border_radius`, `table_cell_padding`, `button_padding`). La
tabla completa de tokens, valores por defecto y reglas de compatibilidad está en
el [contrato Theme v2](planning/contracts.md#theme-v2).

---

## Paragraph

Bloque de texto plano. Es el **fallback** — cuando nada específico coincide, el texto se convierte en un párrafo.

### Sintaxis

```markdown
Tu texto aquí. Puedes usar **negrita**, *cursiva*, y `código inline`.
```

### Campos

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `text` | `str` | Contenido del párrafo ( admite Markdown inline) |

---

## Heading

Encabezados de sección (h1–h6). Estructuran el documento y crean jerarquía visual.

### Sintaxis

```markdown
# Heading 1
## Heading 2
### Heading 3
#### Heading 4
```

### Campos

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `level` | `int` | Nivel del encabezado (1–6) |
| `text` | `str` | Texto del encabezado |

---

## Button

Botón de llamada a la acción (CTA). Esencial para emails conversion-focused.

### Sintaxis

```markdown
[Get Started](https://example.com){.button}

[Learn More](https://example.com){.button-secondary}

[Shop Sale](https://example.com){.button color="#dc2626"}
```

### Variantes

| Variante | Sintaxis | Descripción |
|----------|----------|-------------|
| Primary | `{.button}` | Botón principal (color de marca) |
| Secondary | `{.button-secondary}` | Botón secundario |
| Success | `{.button-success}` | Acción positiva (verde) |
| Danger | `{.button-danger}` | Acción destructiva (rojo) |
| Warning | `{.button-warning}` | Acción de precaución (ámbar) |

### Campos

| Campo | Tipo | Default | Descripción |
|-------|------|---------|-------------|
| `href` | `str` | (requerido) | URL de destino |
| `text` | `str` | (requerido) | Texto del botón |
| `variant` | `str?` | `primary` | Variante de estilo |
| `color` | `str?` | `None` | Color personalizado (hex) |
| `width` | `str?` | `None` | Ancho (`"full"` para 100%) |
| `border_radius` | `str?` | `8px` | Radio del borde |

---

## List

Listas ordenadas y desordenadas. Útil para contenido estructurado.

### Sintaxis

```markdown
- Primer elemento
- Segundo elemento
- Tercer elemento

1. Paso uno
2. Paso dos
3. Paso tres
```

### Campos

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `items` | `list[str]` | Elementos de la lista |
| `ordered` | `bool` | `True` si es lista ordenada |

---

## Quote

Blockquotes. Para citar contenido o destacar texto.

### Sintaxis

```markdown
> "La mejor manera de predecir el futuro es crearlo."
>
> — Peter Drucker
```

### Campos

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `text` | `str` | Contenido de la cita |

---

## Image

Imágenes responsive y centradas. Soporta block e inline.

### Sintaxis

```markdown
![Hero banner](https://example.com/hero.jpg)

![Product](https://example.com/product.jpg){width="400"}

![Avatar](https://example.com/avatar.jpg){width="80" border-radius="50%"}
```

### Campos

| Campo | Tipo | Default | Descripción |
|-------|------|---------|-------------|
| `src` | `str` | (requerido) | URL de la imagen |
| `alt` | `str` | `""` | Texto alternativo |
| `width` | `str?` | `None` | Ancho renderizado |
| `height` | `str?` | `None` | Alto renderizado |
| `alignment` | `str?` | `center` | Alineación (`left`, `center`, `right`) |
| `border_radius` | `str?` | `None` | Radio del borde |

---

## Divider

Reglas horizontales. Separadores visuales entre secciones.

### Sintaxis

```markdown
---
```

### Campos

| Campo | Tipo | Descripción |
|-------|------|-------------|
| — | — | Sin campos (elemento vacío) |

---

## Spacer

Espaciado vertical explícito. Control preciso de la separación entre elementos.

### Sintaxis

```markdown
::: spacer
:::

::: spacer height="32px"
:::
```

El cuerpo de un `spacer` debe estar vacío (solo espacios en blanco). El
atributo `height` es opcional y usa comillas: `height="32px"`.

### Campos

| Campo | Tipo | Default | Descripción |
|-------|------|---------|-------------|
| `height` | `str?` | `24px` | Altura del espacio |

---

## Columns

Layout multi-columna. Se apila automáticamente en móvil.

### Sintaxis

```markdown
::: columns

::: column
Contenido de la columna izquierda.
:::

::: column
Contenido de la columna derecha.
:::

:::

::: columns gap="24px"
::: column width="50%"
Contenido de la columna izquierda.
:::
::: column width="50%"
Contenido de la columna derecha.
:::
:::
```

El atributo `gap` es opcional y usa comillas: `gap="24px"`. Cada celda se
declara con `::: column` y debe cerrarse con `:::`. Los contenedores anidados
(`::: columns` dentro de una columna) no están soportados y quedan como texto
literal.

### Campos

| Campo | Tipo | Default | Descripción |
|-------|------|---------|-------------|
| `columns` | `list[ColumnCell]` | (requerido) | Lista de columnas |
| `gap` | `str?` | `16px` | Espacio entre columnas |

---

## ColumnCell

Una columna individual dentro de un bloque Columns.

### Sintaxis

```markdown
::: column width="50%"
**Contenido** de la columna.
:::
```

### Campos

| Campo | Tipo | Default | Descripción |
|-------|------|---------|-------------|
| `children` | `list[EmailStructure]` | (requerido) | Elementos dentro de la columna |
| `width` | `str?` | auto | Ancho de la columna (`width="50%"`) |

---

## Card

Superficie redondeada a nivel de sección. Agrupa bloques de Markdown dentro de
una tarjeta con el fondo, el borde y el espaciado del tema.

### Sintaxis

```markdown
::: card
### Título de la tarjeta
Cuerpo con **Markdown**.

- Un elemento
- Otro elemento
:::
```

### Campos

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `children` | `list[EmailStructure]` | Bloques dentro de la tarjeta |

### Render

Se renderiza como una sección (`<mj-section>`) con `background-color` =
`surface_color`, un borde `1px solid` en `border_color`, `border-radius` =
`content_radius` y `padding` = `card_padding` del [Theme v2](planning/contracts.md#theme-v2).
Usa `card_padding` (24px) y no `content_padding`, de modo que una tarjeta dentro
del contenedor exterior no duplica el padding de 32px. El cuerpo admite
encabezados, párrafos, listas, tablas, botones, imágenes, divisores,
espaciadores, código y matemáticas; los hijos se renderizan por el registro
normal de nodos, sin imágenes ni SVG decorativos.

### Límites

`card` es a nivel de sección: no puede contener otro `card`, un `callout` ni
`::: columns`, porque las secciones MJML no se anidan. Un contenedor anidado hace
que el bloque exterior completo quede como texto literal.

---

## Callout

Aviso teñido a nivel de sección con una barra de acento a la izquierda. Sirve
para mensajes de información, éxito, advertencia y error.

### Sintaxis

```markdown
::: callout warning
**No compartas este código.** Nunca te lo pediremos.
:::
```

La variante es opcional y se escribe como una palabra después de `callout`. Sin
variante, se usa `info`.

### Variantes

| Variante | Sintaxis | Fondo | Borde |
|----------|----------|-------|-------|
| Info | `::: callout info` o `::: callout` | `#F8FAFC` | `accent_color` del tema |
| Success | `::: callout success` | `#ECFDF5` | `#047857` |
| Warning | `::: callout warning` | `#FFFBEB` | `#B45309` |
| Error | `::: callout error` | `#FEF2F2` | `#B91C1C` |

### Campos

| Campo | Tipo | Default | Descripción |
|-------|------|---------|-------------|
| `children` | `list[EmailStructure]` | (requerido) | Bloques dentro del aviso |
| `variant` | `str?` | `info` | Variante semántica (`info`, `success`, `warning`, `error`) |

### Render

Se renderiza como una sección (`<mj-section>`) con el fondo de la variante, un
borde de acento izquierdo de `4px`, `padding` = `content_padding` y el texto en
`text_color` del tema. La variante `info` se integra con el tema: fondo neutro
`#F8FAFC` y borde izquierdo igual a `accent_color`. `success`, `warning` y
`error` conservan su paleta semántica fija. Los hijos se renderizan por el
registro normal de nodos; no se emiten imágenes, SVG ni recursos externos.

### Texto plano

En `result["text"]`, el aviso se antepone con una etiqueta y una línea en blanco:
`[INFO]`, `[SUCCESS]`, `[WARNING]` o `[ERROR]`, seguida del cuerpo. Un `card` en
texto plano aporta solo sus hijos, unidos como bloques normales.

### Límites

Igual que `card`: es a nivel de sección y no puede contener otro `card`, un
`callout` ni `::: columns`. Un contenedor anidado deja el bloque exterior
completo como texto literal.

---

## Table

Tablas GFM con alineación de columnas. Para datos estructurados.

### Sintaxis

```markdown
| Nombre | Rol        | Estado  |
| ------ | ---------- | ------- |
| Alice  | Engineer   | Active  |
| Bob    | Designer   | Active  |
| Carol  | Manager    | Away    |
```

### Campos

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `headers` | `list[str]` | Encabezados de columna |
| `rows` | `list[list[str]]` | Filas de datos |
| `alignment` | `list[str]?` | Alineación por columna (`left`, `center`, `right`) |

### Render

La tabla usa `table_cell_padding` (12px 14px por defecto), `border_color`, la
`font_size`/`line_height` del cuerpo y `table_header_background` en la fila de
encabezados, con un peso de fuente `600` en las celdas de cabecera. La alineación
por columna de la fila separadora GFM se conserva.

---

## Code

Bloques de código con syntax highlighting. Útil para contenido técnico.

### Sintaxis

```markdown
```python
def hello():
    print("Hello, world!")
```
```

### Campos

| Campo | Tipo | Default | Descripción |
|-------|------|---------|-------------|
| `code` | `str` | (requerido) | Contenido del código |
| `language` | `str?` | `None` | Lenguaje para syntax highlighting |

---

## Math (inline)

Expresiones matemáticas dentro de un párrafo o encabezado. Se renderizan con
`<sup>`, `<sub>`, Unicode y tablas con estilos inline; nunca con imágenes, SVG
ni MathML. Guía completa: [Math](math.md).

### Sintaxis

```markdown
La energía es $E = mc^2$ y la raíz es $\sqrt{x+1}$.

El precio es \$5 (dólar literal).
```

### Campos

| Campo | Tipo | Descripción |
|-------|------|-------------|
| — | — | No es un elemento de bloque: forma parte del texto inline de Paragraph/Heading |

El HTML usa un wrapper `<span class="math" role="math" data-tex="...">` con el
contenido renderizado dentro. `\$` escapa un dólar literal; `\(...\)` y
`\[...\]` no están soportados. El subconjunto TeX aceptado está en la
[guía](math.md#supported-tex).

---

## MathBlock

Ecuación en bloque. Se escribe como un párrafo que contiene únicamente
`$$...$$`.

### Sintaxis

```markdown
$$
\frac{a}{b}
$$
```

### Campos

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `tex` | `str` | Expresión TeX sin los delimitadores `$$` |

El HTML usa un wrapper de bloque `<div class="math math-display" role="math"
data-tex="...">`. Un `$$` mezclado con otro texto no se reconoce como bloque.

---

## Link

Enlaces. Referencias a recursos externos.

### Sintaxis

```markdown
[Visita nuestro sitio](https://example.com)
```

### Campos

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `href` | `str` | URL de destino |
| `text` | `str` | Texto del enlace |
