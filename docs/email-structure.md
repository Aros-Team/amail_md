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

## Kpis

Tiles de métricas para mostrar cifras clave (ingresos, clientes, churn...) como
una fila de tarjetas, al estilo de un dashboard. Se renderizan como tablas HTML
seguras para email, sin imágenes ni SVG.

### Sintaxis

```markdown
::: kpis
- Revenue: $12,400
- Customers: 1,240
- Churn: 2.1%
:::
```

El bloque lleva una única lista (con viñetas u ordenada, sin ítems de tarea) y
cada ítem se escribe `Etiqueta: Valor`. El separador es el **primer** `:` del
ítem; etiqueta y valor se recortan. Un bloque sin lista, con contenido extra o
con un ítem sin `:` o con etiqueta/valor vacíos queda como texto literal. No
acepta argumentos en la línea de apertura y se cierra con `:::`.

### Campos

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `items` | `list[KpiItem]` | Métricas del bloque, en orden |
| `KpiItem.label` | `str` | Etiqueta de la métrica (texto plano) |
| `KpiItem.value` | `str` | Valor de la métrica (texto plano) |

### Render

Dentro de `<mj-text>` se emite una tabla HTML `role="presentation"` al 100% de
ancho. Los ítems se agrupan en filas de como máximo tres: dos KPIs usan dos
celdas al 50% y tres o más usan filas de tres celdas al 33.33%. Las celdas usan
`vertical-align:top` y anchos porcentuales, de modo que la cuadrícula escala con
el ancho del contenido. Cada tile usa `table_header_background` como fondo, un
borde `1px solid` en `border_color`, `border_radius` como radio y
`table_cell_padding` como padding. El valor se muestra a 28px, peso 600 y
`accent_color`; la etiqueta es una leyenda pequeña (13px) en `muted_color`.

### Texto plano

En `result["text"]`, cada ítem ocupa una línea con el formato `Etiqueta: Valor`,
unidas por saltos de línea simples.

### Límites

Es un bloque de nivel superior (reconocido en la columna 1 y fence-safe). Puede
vivir dentro de `card`, `callout` o una celda `::: column`, pero no contiene
secciones, contenedores ni otras directivas. Para el linter es una hoja: sus
ítems son valores de texto, no elementos anidados.

---

## Steps

Tracker de progreso para flujos de varios pasos. Deriva el estado de cada paso a
partir de una lista de tareas GFM y lo renderiza con tablas y glifos de texto.

### Sintaxis

```markdown
::: steps
- [x] Account created
- [x] Identity verified
- [ ] Add a payment method
- [ ] Invite your team
:::
```

El bloque lleva una única lista cuyos ítems son todos tareas GFM (`- [x]` /
`- [ ]`). Las viñetas normales, una lista mixta o cualquier bloque extra dejan
el bloque completo como texto literal. No acepta argumentos en la línea de
apertura y se cierra con `:::`.

### Estados

| Estado | Entrada | Glifo | Color |
|--------|---------|-------|-------|
| `done` | `- [x]` | `✓` | `accent_color` |
| `current` | primer `- [ ]` sin marcar | `→` | `accent_color`, etiqueta en negrita |
| `pending` | siguientes `- [ ]` sin marcar | `○` | `muted_color` |

Si no queda ningún ítem sin marcar no hay paso `current`.

### Campos

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `items` | `list[StepItem]` | Pasos del tracker, en orden |
| `StepItem.text` | `str` | Texto del paso sin el checkbox (texto plano) |
| `StepItem.state` | `str` | `done`, `current` o `pending` |

### Render

Dentro de `<mj-text>` se emite una tabla HTML `role="presentation"` con una fila
por paso. Una celda estrecha lleva el glifo con `aria-label` (`✓`, `→` u `○`) y
una celda lleva el texto. El estado `done` usa el marcador en `accent_color` y
la etiqueta en `muted_color`; `current` usa marcador y etiqueta en
`accent_color` con peso 600; `pending` usa el marcador en `muted_color` y la
etiqueta en `text_color`. Las filas usan `font_size`, `line_height` y
`table_cell_padding`.

### Texto plano

En `result["text"]`, cada paso ocupa una línea: `[x] <texto>` para `done`,
`[→] <texto>` para `current` y `[ ] <texto>` para `pending`.

### Límites

Igual que `kpis`: nivel superior, fence-safe, sin secciones ni contenedores
anidados. Puede vivir dentro de `card`, `callout` o una celda `::: column`, y es
una hoja para el linter.

---

## Rating

Valoración de 1 a 5 estrellas con glifos Unicode, texto accesible y degradación
legible en texto plano.

### Sintaxis

```markdown
::: rating 4
:::
```

La línea de apertura lleva un único argumento posicional entero entre 1 y 5. El
cuerpo debe estar vacío. Un valor ausente, no entero o fuera de rango, argumentos
extra o contenido en el cuerpo dejan el bloque completo como texto literal. El
cierre `:::` es obligatorio.

### Campos

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `value` | `int` | Puntuación de 1 a 5 (nunca se aplica un valor por defecto) |

### Render

Dentro de `<mj-text>` se muestran cinco estrellas Unicode: las rellenas `★`
(U+2605) en `accent_color` y las vacías `☆` (U+2606) en `muted_color`, dentro de
un `span` con `role="img"` y `aria-label="N out of 5"`. Después aparece el texto
visible `N out of 5` en `muted_color`. No se usan imágenes, SVG ni fuentes de
iconos.

### Texto plano

En `result["text"]`, el bloque renderiza `★★★★☆ (4/5)`: cinco glifos (rellenos y
luego vacíos) más la puntuación numérica.

### Límites

Nivel superior y fence-safe, sin hijos. Puede vivir dentro de `card`, `callout`
o una celda `::: column`, y es una hoja para el linter.

---

## Chart

Gráfico de barras horizontales para comparar los valores de una lista. Se
renderiza con tablas HTML y estilos inline, sin imágenes ni SVG, y escala cada
barra respecto al valor máximo de la serie.

### Sintaxis

```markdown
::: chart
- Groceries: 420
- Dining: 260
- Transport: 180
- Shopping: 340
:::
```

El bloque lleva una única lista (con viñetas u ordenada, sin ítems de tarea) y
cada ítem se escribe `Etiqueta: Valor`. El separador es el **primer** `:` del
ítem; etiqueta y valor se recortan. El valor debe ser un número finito **no
negativo** (`>= 0`). Un bloque sin lista, con contenido extra, con un ítem sin
`:` o con un valor no numérico o negativo devuelve el cuerpo parseado como
`List` (sin perder contenido y sin filtrar `:::`). No acepta argumentos en la
línea de apertura y se cierra con `:::`.

### Campos

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `items` | `list[ChartItem]` | Barras del gráfico, en orden |
| `ChartItem.label` | `str` | Etiqueta de la barra (texto plano) |
| `ChartItem.value` | `float` | Valor no negativo de la barra |

### Render

Dentro de `<mj-text>` se emite una tabla HTML `role="presentation"` al 100% de
ancho, con una fila por ítem y tres celdas: la etiqueta (~30%) en `muted_color`;
una pista de fondo `table_header_background` con borde `1px solid` en
`border_color` y una barra interior con `background` = `accent_color` y unos
`10px` de alto, cuyo ancho es el porcentaje del valor respecto al máximo; y el
valor alineado a la derecha en `text_color`. Un valor `0` deja la barra vacía
(0%). Si todos los valores son `0`, todas las barras quedan vacías y no se
divide por cero. El padding y el espaciado salen de los tokens del
[Theme v2](planning/contracts.md#theme-v2).

### Texto plano

En `result["text"]`, cada ítem ocupa una línea `Etiqueta: █████ Valor`, donde la
secuencia de `█` es proporcional a `valor / máximo` (redondeada a bloques, con
al menos uno para un valor positivo). Un valor `0` no dibuja bloques; una serie
de solo ceros no dibuja ninguna barra.

### Límites

Es un bloque de nivel superior (columna 1 y fence-safe). Puede vivir dentro de
`card`, `callout` o una celda `::: column`, pero no contiene secciones,
contenedores ni otras directivas. Para el linter es una hoja.

---

## Sparkline

Tendencia compacta con glifos Unicode, sin imágenes ni SVG.

### Sintaxis

```markdown
::: sparkline
- 12
- 18
- 15
- 22
- 28
:::
```

El bloque lleva una única lista con al menos un ítem, y cada ítem es un valor
numérico. Un bloque sin lista, vacío, con contenido extra o con un ítem no
numérico devuelve el cuerpo parseado como `List` (sin perder contenido y sin
filtrar `:::`). No acepta argumentos en la línea de apertura y se cierra con
`:::`.

### Campos

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `values` | `list[float]` | Valores de la serie, en orden |

### Render

Dentro de `<mj-text>` se dibuja un glifo por valor con los bloques Unicode
`▁▂▃▄▅▆▇█` (ocho niveles) en `accent_color`. Los valores se normalizan entre el
mínimo y el máximo de la serie con `índice = round((valor - mínimo) /
(máximo - mínimo) * 7)`: el mínimo es `▁`, el máximo `█` y cada valor cae al
nivel más cercano. Si todos los valores son iguales, cada glifo es el bloque
central `▄`. La secuencia va dentro de un `span` con `role="img"` y un
`aria-label` que lista los valores y el rango `mín–máx`, para que la tendencia
sea legible con tecnologías de asistencia. No se usan imágenes, SVG ni librerías
de gráficos.

### Texto plano

En `result["text"]`, el bloque renderiza la misma secuencia de glifos más el
rango, por ejemplo `▁▄▂▅█ 12–28`.

### Límites

Igual que `chart`: nivel superior, fence-safe, sin secciones ni contenedores
anidados. Puede vivir dentro de `card`, `callout` o una celda `::: column`, y es
una hoja para el linter.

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
