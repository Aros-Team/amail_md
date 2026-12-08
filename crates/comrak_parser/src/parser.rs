// Copyright 2026 Aros Team
//
// Licensed under the Apache License, Version 2.0 (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
//     http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.

//! Pure comrak parsing logic shared by the Rust tests and the PyO3 boundary.
//!
//! Every function parses the same GFM configuration and walks the AST in tree
//! order, so their results stay consistent:
//!
//! - [`parse_count`] counts the nodes.
//! - [`parse_positions`] reports one source position per node.
//! - [`parse_flat`] packs those positions into little-endian `u32` records.
//! - [`parse_tokens`] converts the AST into a markdown-it-compatible token
//!   stream, attaching `{.button}`-style attributes to the preceding link and
//!   emitting atomic `spacer`/`columns`/`column`/`card`/`callout`/`kpis`/
//!   `steps`/`rating`/`chart`/`sparkline` directive tokens.
//!
//! [`parse_tokens`] scans `:::` directives before comrak runs; the position and
//! count helpers keep describing the raw comrak AST. The document root is part
//! of the AST and therefore part of the count and the position list. The token
//! stream omits the document root, matching markdown-it. Source positions are
//! 1-based and columns count UTF-8 bytes.

use comrak::nodes::{AstNode, ListType, NodeValue, TableAlignment};
use comrak::options::Extension;
use comrak::{Arena, Options, parse_document};

/// A source position record: `(start_line, start_col, end_line, end_col)`.
///
/// Values are 1-based, as reported by comrak's `sourcepos`. The document node
/// of empty input is `(1, 1, 0, 0)`.
pub type Position = (u32, u32, u32, u32);

/// Build the GFM options used by every parse in this crate.
///
/// Enables the table, strikethrough, autolink, task list and footnote
/// extensions.
fn gfm_options() -> Options<'static> {
    let mut extension = Extension::default();
    extension.table = true;
    extension.strikethrough = true;
    extension.autolink = true;
    extension.tasklist = true;
    extension.footnotes = true;

    let mut options = Options::default();
    options.extension = extension;
    options
}

/// Count the AST nodes produced by a GFM parse.
///
/// The document root is included, so empty input returns `1`.
///
/// # Arguments
///
/// * `text` - Markdown source.
///
/// # Returns
///
/// Number of AST nodes.
///
/// # Examples
///
/// ```
/// # use amail_md_comrak::parse_count;
/// assert_eq!(parse_count(""), 1);
/// ```
pub fn parse_count(text: &str) -> usize {
    let arena = Arena::new();
    let options = gfm_options();
    let root = parse_document(&arena, text, &options);
    root.descendants().count()
}

/// Collect the source positions of every AST node in tree order.
fn collect_positions(text: &str) -> Vec<Position> {
    let arena = Arena::new();
    let options = gfm_options();
    let root = parse_document(&arena, text, &options);

    root.descendants()
        .map(|node| {
            let sourcepos = node.data.borrow().sourcepos;
            (
                sourcepos.start.line as u32,
                sourcepos.start.column as u32,
                sourcepos.end.line as u32,
                sourcepos.end.column as u32,
            )
        })
        .collect()
}

/// Collect the source position of every AST node produced by a GFM parse.
///
/// Nodes are visited in tree order and include the document root. Positions
/// come from comrak's `sourcepos` and are 1-based.
///
/// # Arguments
///
/// * `text` - Markdown source.
///
/// # Returns
///
/// One [`Position`] per AST node.
///
/// # Examples
///
/// ```
/// # use amail_md_comrak::parse_positions;
/// assert_eq!(parse_positions(""), vec![(1, 1, 0, 0)]);
/// ```
pub fn parse_positions(text: &str) -> Vec<Position> {
    collect_positions(text)
}

/// Pack the source positions of a GFM parse into little-endian `u32` records.
///
/// Each node contributes four `u32` values (`start_line`, `start_col`,
/// `end_line`, `end_col`) in that order, so one node is 16 bytes. The node
/// order and content match [`parse_positions`].
///
/// # Arguments
///
/// * `text` - Markdown source.
///
/// # Returns
///
/// `16 * parse_count(text)` bytes.
///
/// # Examples
///
/// ```
/// # use amail_md_comrak::parse_flat;
/// let records = parse_flat("");
/// assert_eq!(records, vec![1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]);
/// ```
pub fn parse_flat(text: &str) -> Vec<u8> {
    let positions = collect_positions(text);
    let mut bytes = Vec::with_capacity(positions.len() * 16);

    for (start_line, start_col, end_line, end_col) in positions {
        bytes.extend_from_slice(&start_line.to_le_bytes());
        bytes.extend_from_slice(&start_col.to_le_bytes());
        bytes.extend_from_slice(&end_line.to_le_bytes());
        bytes.extend_from_slice(&end_col.to_le_bytes());
    }

    bytes
}

/// One token in the comrak, markdown-it-compatible stream.
///
/// The `token_type`, `tag` and `nesting` values mirror `markdown-it-py`, so a
/// token list can be fed to the Python segmenter. Positions are richer than
/// markdown-it's: they come from comrak's `sourcepos` and are 1-based.
///
/// GFM tokens carry their state in [`Token::attrs`], never in a separate field:
///
/// - A task list item is emitted as `list_item_open` with
///   `attrs["class"] = "task-list-item"` and `attrs["checked"]` set to
///   `"true"` or `"false"` from comrak's `NodeValue::TaskItem` symbol.
/// - An inline footnote reference is a `footnote_ref`, nesting `0`, with
///   `attrs["label"]` holding the authored name (`[^name]` -> `"name"`). It has
///   no children.
/// - A footnote definition is `footnote_definition_open` (nesting `1`,
///   `attrs["label"]`) wrapping the normal block tokens (paragraphs, ...) and
///   closing with `footnote_definition_close` (nesting `-1`,
///   `attrs["label"]`).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Token {
    /// markdown-it-compatible type, e.g. `heading_open`, `inline`, `text`.
    pub token_type: &'static str,
    /// HTML tag name, e.g. `h1`, `p`, `a`, `img`.
    pub tag: String,
    /// Nesting level: `1` open, `0` self-closing, `-1` close.
    pub nesting: i8,
    /// Text content: raw inline source, code literal, alt text, HTML, etc.
    pub content: String,
    /// Ordered attributes. Rendered as a Python `dict` with string values.
    pub attrs: Vec<(String, String)>,
    /// Fence info string (language) for `fence` tokens, otherwise empty.
    pub info: String,
    /// 1-based source line of the node start.
    pub line: u32,
    /// 1-based source column (UTF-8 bytes) of the node start.
    pub column: u32,
    /// Nested inline children; only `inline` tokens populate this list.
    pub children: Vec<Token>,
}

impl Token {
    /// Build an empty token with the given type, tag, nesting and position.
    fn new(
        token_type: &'static str,
        tag: impl Into<String>,
        nesting: i8,
        line: u32,
        column: u32,
    ) -> Self {
        Self {
            token_type,
            tag: tag.into(),
            nesting,
            content: String::new(),
            attrs: Vec::new(),
            info: String::new(),
            line,
            column,
            children: Vec::new(),
        }
    }

    /// Set an attribute, replacing an existing key in place.
    fn set_attr(&mut self, key: &str, value: impl Into<String>) {
        let value = value.into();
        if let Some((_, current)) = self.attrs.iter_mut().find(|(existing, _)| existing == key) {
            *current = value;
        } else {
            self.attrs.push((key.to_string(), value));
        }
    }
}

/// UTF-8 byte offsets of the source lines, used to slice comrak positions.
struct Source<'a> {
    text: &'a str,
    line_starts: Vec<usize>,
}

impl<'a> Source<'a> {
    /// Index the start offset of every source line.
    fn new(text: &'a str) -> Self {
        let mut line_starts = vec![0];
        for (index, byte) in text.bytes().enumerate() {
            if byte == b'\n' {
                line_starts.push(index + 1);
            }
        }
        Self { text, line_starts }
    }

    /// Slice an inclusive 1-based `start_line:start_col` .. `end_line:end_col`.
    ///
    /// comrak columns are byte-based by default, so the offsets are valid UTF-8
    /// boundaries. Out-of-range or empty spans return an empty string.
    fn slice(&self, start_line: u32, start_col: u32, end_line: u32, end_col: u32) -> &'a str {
        let line_offset = |line: u32| {
            self.line_starts
                .get(line.saturating_sub(1) as usize)
                .copied()
                .unwrap_or(self.text.len())
        };
        let start = line_offset(start_line).saturating_add(start_col.saturating_sub(1) as usize);
        let end = line_offset(end_line).saturating_add(end_col as usize);
        if start >= end || end > self.text.len() {
            return "";
        }
        self.text.get(start..end).unwrap_or("")
    }
}

/// Return the 1-based start position of a node.
fn start_of(node: &AstNode<'_>) -> (u32, u32) {
    let sourcepos = node.data.borrow().sourcepos;
    (sourcepos.start.line as u32, sourcepos.start.column as u32)
}

/// Return the 1-based end position of a node.
fn end_of(node: &AstNode<'_>) -> (u32, u32) {
    let sourcepos = node.data.borrow().sourcepos;
    (sourcepos.end.line as u32, sourcepos.end.column as u32)
}

/// Concatenate the raw source of a block's immediate inline children.
///
/// This reproduces markdown-it's `inline.content` (including markup such as
/// `**bold**`) without the block markers (`#`, `>` or list bullets). Break
/// nodes become a single newline.
fn inline_content<'a>(node: &'a AstNode<'a>, source: &Source<'_>) -> String {
    let mut content = String::new();
    for child in node.children() {
        let data = child.data.borrow();
        match data.value {
            NodeValue::SoftBreak | NodeValue::LineBreak => content.push('\n'),
            _ => {
                let sourcepos = data.sourcepos;
                content.push_str(source.slice(
                    sourcepos.start.line as u32,
                    sourcepos.start.column as u32,
                    sourcepos.end.line as u32,
                    sourcepos.end.column as u32,
                ));
            }
        }
    }
    content
}

/// Concatenate the text descendants of a node (used for image alt text).
fn text_content<'a>(node: &'a AstNode<'a>) -> String {
    let mut content = String::new();
    for child in node.children() {
        let data = child.data.borrow();
        match &data.value {
            NodeValue::Text(text) => content.push_str(text),
            _ => content.push_str(&text_content(child)),
        }
    }
    content
}

/// Build an `inline` token for a block whose children are inline nodes.
fn inline_token<'a>(
    node: &'a AstNode<'a>,
    source: &Source<'_>,
    fallback_line: u32,
    fallback_column: u32,
) -> Token {
    let (line, column) = node
        .first_child()
        .map(start_of)
        .unwrap_or((fallback_line, fallback_column));
    let mut token = Token::new("inline", "", 0, line, column);
    token.content = inline_content(node, source);
    token.children = inline_children(node, source);
    token
}

/// Build the inline children of a block-level node.
///
/// `{.button}`-style attribute blocks emitted by comrak as a following `Text`
/// node are consumed and attached to the preceding `link_open` token.
fn inline_children<'a>(node: &'a AstNode<'a>, source: &Source<'_>) -> Vec<Token> {
    let mut tokens: Vec<Token> = Vec::new();
    let mut pending_link: Option<usize> = None;

    for child in node.children() {
        let is_text = matches!(&child.data.borrow().value, NodeValue::Text(_));
        if is_text {
            let (text, line, column) = {
                let data = child.data.borrow();
                let sourcepos = data.sourcepos;
                let text = match &data.value {
                    NodeValue::Text(text) => text.to_string(),
                    _ => String::new(),
                };
                (
                    text,
                    sourcepos.start.line as u32,
                    sourcepos.start.column as u32,
                )
            };

            if let Some(link_index) = pending_link {
                if let Some((attributes, consumed)) = parse_attributes(&text) {
                    for (key, value) in attributes {
                        tokens[link_index].set_attr(&key, value);
                    }
                    let remainder = &text[consumed..];
                    if !remainder.is_empty() {
                        let mut token = Token::new("text", "", 0, line, column);
                        token.content = remainder.to_string();
                        tokens.push(token);
                    }
                    pending_link = None;
                    continue;
                }
            }

            let mut token = Token::new("text", "", 0, line, column);
            token.content = text;
            tokens.push(token);
            pending_link = None;
            continue;
        }

        let mut child_tokens = inline_node_tokens(child, source);
        if let Some(open_index) = child_tokens
            .iter()
            .position(|token| token.token_type == "link_open")
        {
            pending_link = Some(tokens.len() + open_index);
        } else {
            pending_link = None;
        }
        tokens.append(&mut child_tokens);
    }

    tokens
}

/// Build the tokens for one inline node and its descendants.
fn inline_node_tokens<'a>(node: &'a AstNode<'a>, source: &Source<'_>) -> Vec<Token> {
    let (line, column) = start_of(node);
    let (end_line, end_column) = end_of(node);
    let data = node.data.borrow();

    match &data.value {
        NodeValue::SoftBreak => vec![Token::new("softbreak", "br", 0, line, column)],
        NodeValue::LineBreak => vec![Token::new("hardbreak", "br", 0, line, column)],
        NodeValue::Code(code) => {
            let mut token = Token::new("code_inline", "code", 0, line, column);
            token.content = code.literal.clone();
            vec![token]
        }
        NodeValue::HtmlInline(html) => {
            let mut token = Token::new("html_inline", "", 0, line, column);
            token.content = html.clone();
            vec![token]
        }
        NodeValue::Emph(_) => container_tokens(node, source, "em_open", "em", "em_close"),
        NodeValue::Strong(_) => {
            container_tokens(node, source, "strong_open", "strong", "strong_close")
        }
        NodeValue::Strikethrough(_) => container_tokens(node, source, "s_open", "s", "s_close"),
        NodeValue::Link(link) => {
            let mut open = Token::new("link_open", "a", 1, line, column);
            open.set_attr("href", link.url.clone());
            if !link.title.is_empty() {
                open.set_attr("title", link.title.clone());
            }
            let mut tokens = vec![open];
            tokens.extend(inline_children(node, source));
            tokens.push(Token::new("link_close", "a", -1, end_line, end_column));
            tokens
        }
        NodeValue::Image(link) => {
            let mut image = Token::new("image", "img", 0, line, column);
            image.content = text_content(node);
            image.set_attr("src", link.url.clone());
            image.set_attr("alt", "");
            if !link.title.is_empty() {
                image.set_attr("title", link.title.clone());
            }
            vec![image]
        }
        NodeValue::FootnoteReference(reference) => {
            // Inline reference: self-closing token, label in attrs, no children.
            let mut token = Token::new("footnote_ref", "", 0, line, column);
            token.set_attr("label", reference.name.clone());
            vec![token]
        }
        _ => inline_children(node, source),
    }
}

/// Build an inline container: open token, children, close token.
fn container_tokens<'a>(
    node: &'a AstNode<'a>,
    source: &Source<'_>,
    open_type: &'static str,
    tag: &'static str,
    close_type: &'static str,
) -> Vec<Token> {
    let (line, column) = start_of(node);
    let (end_line, end_column) = end_of(node);
    let mut tokens = vec![Token::new(open_type, tag, 1, line, column)];
    tokens.extend(inline_children(node, source));
    tokens.push(Token::new(close_type, tag, -1, end_line, end_column));
    tokens
}

/// Build the block tokens for the children of `node`.
fn block_children<'a>(node: &'a AstNode<'a>, source: &Source<'_>) -> Vec<Token> {
    let mut tokens = Vec::new();
    for child in node.children() {
        tokens.extend(block_tokens(child, source));
    }
    tokens
}

/// Build the block-level tokens for one AST node.
fn block_tokens<'a>(node: &'a AstNode<'a>, source: &Source<'_>) -> Vec<Token> {
    let (line, column) = start_of(node);
    let (end_line, end_column) = end_of(node);
    let data = node.data.borrow();

    match &data.value {
        NodeValue::Document => block_children(node, source),
        NodeValue::Paragraph => {
            let mut tokens = vec![Token::new("paragraph_open", "p", 1, line, column)];
            tokens.push(inline_token(node, source, line, column));
            tokens.push(Token::new("paragraph_close", "p", -1, end_line, end_column));
            tokens
        }
        NodeValue::Heading(heading) => {
            let tag = format!("h{}", heading.level);
            let mut tokens = vec![Token::new("heading_open", tag.clone(), 1, line, column)];
            tokens.push(inline_token(node, source, line, column));
            tokens.push(Token::new("heading_close", tag, -1, end_line, end_column));
            tokens
        }
        NodeValue::BlockQuote => {
            let mut tokens = vec![Token::new("blockquote_open", "blockquote", 1, line, column)];
            tokens.extend(block_children(node, source));
            tokens.push(Token::new(
                "blockquote_close",
                "blockquote",
                -1,
                end_line,
                end_column,
            ));
            tokens
        }
        NodeValue::List(list) => {
            let ordered = matches!(list.list_type, ListType::Ordered);
            let (open_type, close_type, tag) = if ordered {
                ("ordered_list_open", "ordered_list_close", "ol")
            } else {
                ("bullet_list_open", "bullet_list_close", "ul")
            };
            let mut open = Token::new(open_type, tag, 1, line, column);
            if ordered && list.start != 1 {
                open.set_attr("start", list.start.to_string());
            }
            let mut tokens = vec![open];
            tokens.extend(block_children(node, source));
            tokens.push(Token::new(close_type, tag, -1, end_line, end_column));
            tokens
        }
        NodeValue::Item(item) => {
            let mut open = Token::new("list_item_open", "li", 1, line, column);
            if matches!(item.list_type, ListType::Ordered) {
                open.info = item.start.to_string();
            }
            let mut tokens = vec![open];
            tokens.extend(block_children(node, source));
            tokens.push(Token::new(
                "list_item_close",
                "li",
                -1,
                end_line,
                end_column,
            ));
            tokens
        }
        NodeValue::TaskItem(item) => {
            // Task items are list items whose checkbox state travels in attrs.
            let mut open = Token::new("list_item_open", "li", 1, line, column);
            open.set_attr("class", "task-list-item");
            open.set_attr(
                "checked",
                if item.symbol.is_some() {
                    "true"
                } else {
                    "false"
                },
            );
            let mut tokens = vec![open];
            tokens.extend(block_children(node, source));
            tokens.push(Token::new(
                "list_item_close",
                "li",
                -1,
                end_line,
                end_column,
            ));
            tokens
        }
        NodeValue::FootnoteDefinition(definition) => {
            // Definitions are block containers; the label travels in attrs.
            let mut open = Token::new("footnote_definition_open", "", 1, line, column);
            open.set_attr("label", definition.name.clone());
            let mut tokens = vec![open];
            tokens.extend(block_children(node, source));
            let mut close = Token::new("footnote_definition_close", "", -1, end_line, end_column);
            close.set_attr("label", definition.name.clone());
            tokens.push(close);
            tokens
        }
        NodeValue::CodeBlock(code) => {
            if code.fenced {
                let mut token = Token::new("fence", "code", 0, line, column);
                token.content = code.literal.clone();
                token.info = code.info.clone();
                vec![token]
            } else {
                let mut token = Token::new("code_block", "code", 0, line, column);
                token.content = code.literal.clone();
                vec![token]
            }
        }
        NodeValue::ThematicBreak(_) => {
            vec![Token::new("hr", "hr", 0, line, column)]
        }
        NodeValue::HtmlBlock(html) => {
            let mut token = Token::new("html_block", "", 0, line, column);
            token.content = html.literal.clone();
            vec![token]
        }
        NodeValue::FrontMatter(front_matter) => {
            let mut token = Token::new("front_matter", "", 0, line, column);
            token.content = front_matter.clone();
            vec![token]
        }
        NodeValue::Table(table) => table_tokens(
            node,
            source,
            &table.alignments,
            line,
            column,
            end_line,
            end_column,
        ),
        _ => block_children(node, source),
    }
}

/// Build the markdown-it-style table token sequence.
fn table_tokens<'a>(
    node: &'a AstNode<'a>,
    source: &Source<'_>,
    alignments: &[TableAlignment],
    line: u32,
    column: u32,
    end_line: u32,
    end_column: u32,
) -> Vec<Token> {
    let mut tokens = vec![
        Token::new("table_open", "table", 1, line, column),
        Token::new("thead_open", "thead", 1, line, column),
    ];
    for row in node.children() {
        let header = match &row.data.borrow().value {
            NodeValue::TableRow(table_row) => table_row.header,
            _ => continue,
        };
        if header {
            tokens.extend(table_row_tokens(row, source, true, alignments));
        }
    }
    tokens.push(Token::new("thead_close", "thead", -1, line, column));
    tokens.push(Token::new("tbody_open", "tbody", 1, line, column));
    for row in node.children() {
        let header = match &row.data.borrow().value {
            NodeValue::TableRow(table_row) => table_row.header,
            _ => continue,
        };
        if !header {
            tokens.extend(table_row_tokens(row, source, false, alignments));
        }
    }
    tokens.push(Token::new("tbody_close", "tbody", -1, line, column));
    tokens.push(Token::new("table_close", "table", -1, end_line, end_column));
    tokens
}

/// Build the tokens for one table row (`tr` plus `th`/`td` cells).
fn table_row_tokens<'a>(
    row: &'a AstNode<'a>,
    source: &Source<'_>,
    header: bool,
    alignments: &[TableAlignment],
) -> Vec<Token> {
    let (line, column) = start_of(row);
    let (end_line, end_column) = end_of(row);
    let mut tokens = vec![Token::new("tr_open", "tr", 1, line, column)];

    for (index, cell) in row.children().enumerate() {
        let (cell_line, cell_column) = start_of(cell);
        let (cell_end_line, cell_end_column) = end_of(cell);
        let (open_type, close_type, tag) = if header {
            ("th_open", "th_close", "th")
        } else {
            ("td_open", "td_close", "td")
        };
        let mut open = Token::new(open_type, tag, 1, cell_line, cell_column);
        if let Some(alignment) = alignments.get(index) {
            if let Some(style) = alignment_style(alignment) {
                open.set_attr("style", style);
            }
        }
        tokens.push(open);
        tokens.push(inline_token(cell, source, cell_line, cell_column));
        tokens.push(Token::new(
            close_type,
            tag,
            -1,
            cell_end_line,
            cell_end_column,
        ));
    }

    tokens.push(Token::new("tr_close", "tr", -1, end_line, end_column));
    tokens
}

/// Return the inline style used by markdown-it for a table alignment.
fn alignment_style(alignment: &TableAlignment) -> Option<String> {
    let value = match alignment {
        TableAlignment::None => return None,
        TableAlignment::Left => "left",
        TableAlignment::Center => "center",
        TableAlignment::Right => "right",
    };
    Some(format!("text-align:{value}"))
}

/// Parse a `{...}` attribute block at the start of `input`.
///
/// Returns the parsed attributes and the number of consumed bytes. Only a
/// leading block is consumed; any trailing text stays as a normal text token.
fn parse_attributes(input: &str) -> Option<(Vec<(String, String)>, usize)> {
    if !input.starts_with('{') {
        return None;
    }

    let mut quote: Option<char> = None;
    let mut escaped = false;
    let mut closing = None;
    for (index, character) in input.char_indices().skip(1) {
        if let Some(open_quote) = quote {
            if escaped {
                escaped = false;
            } else if character == '\\' {
                escaped = true;
            } else if character == open_quote {
                quote = None;
            }
            continue;
        }
        match character {
            '"' | '\'' => quote = Some(character),
            '}' => {
                closing = Some(index);
                break;
            }
            _ => {}
        }
    }

    let closing = closing?;
    let body = &input[1..closing];
    Some((parse_attribute_body(body), closing + 1))
}

/// Parse the inside of a `{...}` block into ordered attributes.
///
/// Classes (`.name`) are merged into one `class` attribute appended last, as
/// `mdit-py-plugins` does. `#id` becomes `id` and `key=value` keeps the value
/// with surrounding quotes removed.
fn parse_attribute_body(body: &str) -> Vec<(String, String)> {
    let mut classes: Vec<String> = Vec::new();
    let mut attributes: Vec<(String, String)> = Vec::new();

    for part in split_attributes(body) {
        if let Some(class) = part.strip_prefix('.') {
            if !class.is_empty() {
                classes.push(class.to_string());
            }
        } else if let Some(id) = part.strip_prefix('#') {
            if !id.is_empty() {
                attributes.push(("id".to_string(), id.to_string()));
            }
        } else if let Some((key, value)) = part.split_once('=') {
            if !key.is_empty() {
                attributes.push((key.to_string(), unquote(value)));
            }
        }
    }

    if !classes.is_empty() {
        attributes.push(("class".to_string(), classes.join(" ")));
    }
    attributes
}

/// Split an attribute body on whitespace, keeping quoted values intact.
fn split_attributes(body: &str) -> Vec<&str> {
    let mut parts = Vec::new();
    let mut start = None;
    let mut quote: Option<char> = None;
    let mut escaped = false;

    for (index, character) in body.char_indices() {
        if let Some(open_quote) = quote {
            if escaped {
                escaped = false;
            } else if character == '\\' {
                escaped = true;
            } else if character == open_quote {
                quote = None;
            }
            continue;
        }
        match character {
            '"' | '\'' => {
                quote = Some(character);
                start.get_or_insert(index);
            }
            character if character.is_whitespace() => {
                if let Some(part_start) = start.take() {
                    parts.push(&body[part_start..index]);
                }
            }
            _ => {
                start.get_or_insert(index);
            }
        }
    }

    if let Some(part_start) = start {
        parts.push(&body[part_start..]);
    }
    parts
}

/// Remove matching quotes from an attribute value.
fn unquote(value: &str) -> String {
    let bytes = value.as_bytes();
    if bytes.len() >= 2 {
        let first = bytes[0];
        let last = bytes[bytes.len() - 1];
        if (first == b'"' || first == b'\'') && first == last {
            return value[1..value.len() - 1].to_string();
        }
    }
    value.to_string()
}

/// Directive names recognized by the top-level scanner.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum DirectiveKind {
    /// `::: spacer` — an empty block with an optional `height`.
    Spacer,
    /// `::: columns` — a container of `column` children with an optional `gap`.
    Columns,
    /// `::: column` — one cell inside `columns` with an optional `width`.
    Column,
    /// `::: card` — a section-level container of ordinary block Markdown.
    Card,
    /// `::: callout [variant]` — a section-level container of block Markdown.
    Callout,
    /// `::: kpis` — a data block whose body is parsed as ordinary blocks.
    Kpis,
    /// `::: steps` — a data block whose body is parsed as ordinary blocks.
    Steps,
    /// `::: rating N` — a leaf data block with an integer `value`.
    Rating,
    /// `::: chart` — a data block whose body is parsed as ordinary blocks.
    Chart,
    /// `::: sparkline` — a data block whose body is parsed as ordinary blocks.
    Sparkline,
}

/// One recognized directive opener: kind, marker width and authored attrs.
struct DirectiveOpener {
    kind: DirectiveKind,
    colon_count: usize,
    attrs: Vec<(String, String)>,
}

/// One scanner output: literal Markdown or an already-built directive token.
enum Segment {
    /// Markdown to parse with the normal pipeline, starting at `start_line`.
    Literal { start_line: u32, text: String },
    /// A directive token to splice into the stream.
    Directive(Token),
}

/// Return the source split into lines, keeping each trailing newline.
fn source_lines(text: &str) -> Vec<&str> {
    text.split_inclusive('\n').collect()
}

/// Drop a trailing `\n` or `\r\n` from one source line.
fn strip_line_ending(line: &str) -> &str {
    line.trim_end_matches(['\n', '\r'])
}

/// Return the marker width when `line` starts a `:::` directive attempt.
///
/// A candidate starts at column 1 with at least three colons, at least one
/// space, and a non-empty name. Unknown names are still candidates so the whole
/// block can stay literal instead of re-scanning its interior markers.
fn directive_marker_colons(line: &str) -> Option<usize> {
    let line = strip_line_ending(line);
    let colon_count = line.bytes().take_while(|byte| *byte == b':').count();
    if colon_count < 3 {
        return None;
    }

    let rest = &line[colon_count..];
    let first = rest.chars().next()?;
    if first != ' ' && first != '\t' {
        return None;
    }
    if rest.trim().is_empty() {
        return None;
    }
    Some(colon_count)
}

/// Split a directive attribute list on whitespace while preserving quotes.
///
/// Returns `None` when a quote is not closed.
fn split_directive_parts(input: &str) -> Option<Vec<String>> {
    let mut parts = Vec::new();
    let mut current = String::new();
    let mut quote: Option<char> = None;
    let mut escaped = false;

    for character in input.chars() {
        if let Some(open_quote) = quote {
            current.push(character);
            if escaped {
                escaped = false;
            } else if character == '\\' {
                escaped = true;
            } else if character == open_quote {
                quote = None;
            }
            continue;
        }
        match character {
            '"' | '\'' => {
                quote = Some(character);
                current.push(character);
            }
            character if character.is_whitespace() => {
                if !current.is_empty() {
                    parts.push(std::mem::take(&mut current));
                }
            }
            _ => current.push(character),
        }
    }

    if quote.is_some() {
        return None;
    }
    if !current.is_empty() {
        parts.push(current);
    }
    Some(parts)
}

/// Parse the `key=value` pairs that follow a directive name.
///
/// Values may be quoted or bare; matching quotes are stripped. A part without
/// `=` or an empty key makes the whole opener malformed, so the caller falls
/// back to literal Markdown.
fn parse_directive_attrs(input: &str) -> Option<Vec<(String, String)>> {
    let mut attrs = Vec::new();
    for part in split_directive_parts(input)? {
        let (key, value) = part.split_once('=')?;
        if key.is_empty() {
            return None;
        }
        attrs.push((key.to_string(), unquote(value)));
    }
    Some(attrs)
}

/// Report whether `value` is a callout variant accepted by the parser.
fn is_callout_variant(value: &str) -> bool {
    matches!(value, "info" | "success" | "warning" | "error")
}

/// Parse a directive opener line at column 1.
///
/// The line must start with at least three colons, then whitespace, then a
/// known directive name and its argument form:
///
/// - `spacer`, `columns` and `column` take zero or more `key=value` pairs.
/// - `card`, `kpis`, `steps`, `chart` and `sparkline` take no argument.
/// - `callout` takes at most one positional variant token.
/// - `rating` takes exactly one integer in `1..5`.
///
/// Unknown names and malformed arguments are not directives, so the caller
/// keeps the whole block literal.
fn parse_directive_opener(line: &str) -> Option<DirectiveOpener> {
    let colon_count = directive_marker_colons(line)?;
    let line = strip_line_ending(line);
    let rest = line[colon_count..].trim_start_matches([' ', '\t']);
    if rest.is_empty() {
        return None;
    }

    let (name, args_text) = match rest.find(char::is_whitespace) {
        Some(index) => (&rest[..index], &rest[index..]),
        None => (rest, ""),
    };
    let args = args_text.trim();

    let (kind, attrs) = match name {
        "spacer" => (DirectiveKind::Spacer, parse_directive_attrs(args)?),
        "columns" => (DirectiveKind::Columns, parse_directive_attrs(args)?),
        "column" => (DirectiveKind::Column, parse_directive_attrs(args)?),
        "card" => {
            if !args.is_empty() {
                return None;
            }
            (DirectiveKind::Card, Vec::new())
        }
        "callout" => {
            if args.is_empty() {
                (DirectiveKind::Callout, Vec::new())
            } else {
                let parts = split_directive_parts(args)?;
                if parts.len() != 1 || !is_callout_variant(&parts[0]) {
                    return None;
                }
                (
                    DirectiveKind::Callout,
                    vec![("variant".to_string(), parts[0].clone())],
                )
            }
        }
        "kpis" => {
            if !args.is_empty() {
                return None;
            }
            (DirectiveKind::Kpis, Vec::new())
        }
        "steps" => {
            if !args.is_empty() {
                return None;
            }
            (DirectiveKind::Steps, Vec::new())
        }
        "chart" => {
            if !args.is_empty() {
                return None;
            }
            (DirectiveKind::Chart, Vec::new())
        }
        "sparkline" => {
            if !args.is_empty() {
                return None;
            }
            (DirectiveKind::Sparkline, Vec::new())
        }
        "rating" => {
            let parts = split_directive_parts(args)?;
            if parts.len() != 1 {
                return None;
            }
            let value: u32 = parts[0].parse().ok()?;
            if !(1..=5).contains(&value) {
                return None;
            }
            (
                DirectiveKind::Rating,
                vec![("value".to_string(), value.to_string())],
            )
        }
        _ => return None,
    };

    Some(DirectiveOpener {
        kind,
        colon_count,
        attrs,
    })
}

/// Report whether `line` closes a block opened with `colon_count` colons.
fn is_directive_closer(line: &str, colon_count: usize) -> bool {
    let line = line.trim();
    line.len() == colon_count && line.bytes().all(|byte| byte == b':')
}

/// Detect a fenced code opener and return its marker character and length.
fn fence_open(line: &str) -> Option<(char, usize)> {
    let line = strip_line_ending(line);
    let spaces = line.bytes().take_while(|byte| *byte == b' ').count();
    if spaces > 3 {
        return None;
    }

    let rest = &line[spaces..];
    let marker = rest.chars().next()?;
    if marker != '`' && marker != '~' {
        return None;
    }
    let count = rest
        .chars()
        .take_while(|character| *character == marker)
        .count();
    if count < 3 {
        return None;
    }
    let info = &rest[count..];
    if marker == '`' && info.contains('`') {
        return None;
    }
    Some((marker, count))
}

/// Report whether `line` closes a fence opened with `marker` repeated `count`.
fn fence_close(line: &str, marker: char, count: usize) -> bool {
    let line = line.trim();
    let found = line
        .chars()
        .take_while(|character| *character == marker)
        .count();
    found >= count && line[found..].trim().is_empty()
}

/// Return the index after a fenced block starting at `start`.
fn skip_fence(lines: &[&str], start: usize, marker: char, count: usize) -> usize {
    let mut index = start + 1;
    while index < lines.len() {
        if fence_close(lines[index], marker, count) {
            return index + 1;
        }
        index += 1;
    }
    lines.len()
}

/// Copy the recognized attribute keys from an opener onto a token.
fn apply_directive_attrs(token: &mut Token, attrs: Vec<(String, String)>, allowed: &[&str]) {
    for (key, value) in attrs {
        if allowed.contains(&key.as_str()) {
            token.set_attr(&key, value);
        }
    }
}

/// Shift every token (and nested child) line by an absolute offset.
fn shift_token_lines(tokens: &mut [Token], offset: u32) {
    if offset == 0 {
        return;
    }
    for token in tokens {
        if token.line > 0 {
            token.line += offset;
        }
        shift_token_lines(&mut token.children, offset);
    }
}

/// Parse `::: spacer` until its same-length closer.
///
/// The body must contain only whitespace; any other line makes the block
/// malformed and returns `None` for the literal fallback.
fn parse_spacer(lines: &[&str], start: usize, opener: DirectiveOpener) -> Option<(Token, usize)> {
    let DirectiveOpener {
        colon_count, attrs, ..
    } = opener;
    let mut index = start + 1;

    while index < lines.len() {
        if is_directive_closer(lines[index], colon_count) {
            let mut token = Token::new("spacer", "", 0, (start + 1) as u32, 1);
            apply_directive_attrs(&mut token, attrs, &["height"]);
            return Some((token, index + 1));
        }
        if !lines[index].trim().is_empty() {
            return None;
        }
        index += 1;
    }
    None
}

/// Parse `::: columns` and its `::: column` cells.
///
/// The columns body accepts whitespace and column directives only. Each cell
/// body is parsed with the normal block pipeline (no directive scan) and its
/// token lines are shifted to absolute source lines.
fn parse_columns(lines: &[&str], start: usize, opener: DirectiveOpener) -> Option<(Token, usize)> {
    let DirectiveOpener {
        colon_count, attrs, ..
    } = opener;
    let mut index = start + 1;
    let mut columns = Vec::new();

    loop {
        if index >= lines.len() {
            return None;
        }

        let line = lines[index];
        if line.trim().is_empty() {
            index += 1;
            continue;
        }
        if is_directive_closer(line, colon_count) {
            let mut token = Token::new("columns", "", 0, (start + 1) as u32, 1);
            apply_directive_attrs(&mut token, attrs, &["gap"]);
            token.children = columns;
            return Some((token, index + 1));
        }

        let cell = parse_directive_opener(line)?;
        if cell.kind != DirectiveKind::Column {
            return None;
        }
        let DirectiveOpener {
            colon_count: cell_colons,
            attrs: cell_attrs,
            ..
        } = cell;

        let cell_open = index;
        let mut cell_index = index + 1;
        let mut cell_close = None;
        while cell_index < lines.len() {
            if let Some((marker, count)) = fence_open(lines[cell_index]) {
                cell_index = skip_fence(lines, cell_index, marker, count);
                continue;
            }
            if is_directive_closer(lines[cell_index], cell_colons) {
                cell_close = Some(cell_index);
                break;
            }
            cell_index += 1;
        }
        let cell_close = cell_close?;

        let body_start = (cell_open + 2) as u32;
        let body: String = lines[cell_open + 1..cell_close].concat();
        let mut column = Token::new("column", "", 0, (cell_open + 1) as u32, 1);
        apply_directive_attrs(&mut column, cell_attrs, &["width"]);
        column.children = parse_plain_tokens(&body);
        shift_token_lines(&mut column.children, body_start - 1);
        columns.push(column);

        index = cell_close + 1;
    }
}

/// Parse a content container (`card`, `callout`, `kpis`, `steps`, `chart` or
/// `sparkline`) until its closer.
///
/// The body admits ordinary block Markdown but no nested directive opener:
/// a nested opener makes the whole outer container literal so no content is
/// promoted out of it. Fenced code is skipped while looking for the closer.
/// The body is parsed with the normal block pipeline and every token line is
/// shifted to its absolute source line.
fn parse_content_container(
    lines: &[&str],
    start: usize,
    opener: DirectiveOpener,
    token_type: &'static str,
    variant_attr: bool,
) -> Option<(Token, usize)> {
    let DirectiveOpener {
        colon_count, attrs, ..
    } = opener;
    let mut index = start + 1;

    let close = loop {
        if index >= lines.len() {
            return None;
        }
        let line = lines[index];
        if let Some((marker, count)) = fence_open(line) {
            index = skip_fence(lines, index, marker, count);
            continue;
        }
        if directive_marker_colons(line).is_some() {
            return None;
        }
        if is_directive_closer(line, colon_count) {
            break index;
        }
        index += 1;
    };

    let body_start = (start + 2) as u32;
    let body: String = lines[start + 1..close].concat();
    let mut token = Token::new(token_type, "", 0, (start + 1) as u32, 1);
    if variant_attr {
        apply_directive_attrs(&mut token, attrs, &["variant"]);
    }
    token.children = parse_plain_tokens(&body);
    shift_token_lines(&mut token.children, body_start - 1);
    Some((token, close + 1))
}

/// Parse `::: rating N` until its same-length closer.
///
/// The opener already carries the validated `value` attribute. The body must be
/// whitespace only; any other line makes the block malformed and returns `None`
/// for the literal fallback.
fn parse_rating(lines: &[&str], start: usize, opener: DirectiveOpener) -> Option<(Token, usize)> {
    let DirectiveOpener {
        colon_count, attrs, ..
    } = opener;
    let mut index = start + 1;

    while index < lines.len() {
        if is_directive_closer(lines[index], colon_count) {
            let mut token = Token::new("rating", "", 0, (start + 1) as u32, 1);
            apply_directive_attrs(&mut token, attrs, &["value"]);
            return Some((token, index + 1));
        }
        if !lines[index].trim().is_empty() {
            return None;
        }
        index += 1;
    }
    None
}

/// Parse one directive block beginning at `start`.
fn parse_directive_block(
    lines: &[&str],
    start: usize,
    opener: DirectiveOpener,
) -> Option<(Token, usize)> {
    match opener.kind {
        DirectiveKind::Spacer => parse_spacer(lines, start, opener),
        DirectiveKind::Columns => parse_columns(lines, start, opener),
        DirectiveKind::Card => parse_content_container(lines, start, opener, "card", false),
        DirectiveKind::Callout => parse_content_container(lines, start, opener, "callout", true),
        DirectiveKind::Kpis => parse_content_container(lines, start, opener, "kpis", false),
        DirectiveKind::Steps => parse_content_container(lines, start, opener, "steps", false),
        DirectiveKind::Rating => parse_rating(lines, start, opener),
        DirectiveKind::Chart => parse_content_container(lines, start, opener, "chart", false),
        DirectiveKind::Sparkline => {
            parse_content_container(lines, start, opener, "sparkline", false)
        }
        DirectiveKind::Column => None,
    }
}

/// Return the first line after a malformed directive block.
///
/// Unknown names, a top-level `column` and malformed bodies must stay literal.
/// Consuming through the first same-length closer (or the rest of the source
/// when there is none) keeps interior markers from being re-scanned as
/// directives, so nothing is promoted out of a literal fallback.
fn failed_directive_end(lines: &[&str], start: usize, colon_count: usize) -> usize {
    let mut index = start + 1;
    while index < lines.len() {
        if let Some((marker, count)) = fence_open(lines[index]) {
            index = skip_fence(lines, index, marker, count);
            continue;
        }
        if is_directive_closer(lines[index], colon_count) {
            return index + 1;
        }
        index += 1;
    }
    lines.len()
}

/// Split the source into literal Markdown segments and directive tokens.
///
/// The scan is top level only (openers start at column 1) and fence-safe. A
/// malformed or unknown block leaves its whole extent in the literal stream.
fn scan_directives(text: &str) -> Vec<Segment> {
    let lines = source_lines(text);
    let mut segments = Vec::new();
    let mut literal = String::new();
    let mut literal_start = 1u32;
    let mut index = 0usize;

    while index < lines.len() {
        if let Some((marker, count)) = fence_open(lines[index]) {
            if literal.is_empty() {
                literal_start = (index + 1) as u32;
            }
            let next = skip_fence(&lines, index, marker, count);
            for line in &lines[index..next] {
                literal.push_str(line);
            }
            index = next;
            continue;
        }

        if let Some(colon_count) = directive_marker_colons(lines[index]) {
            let parsed = parse_directive_opener(lines[index])
                .and_then(|opener| parse_directive_block(&lines, index, opener));

            if let Some((token, next)) = parsed {
                if !literal.is_empty() {
                    segments.push(Segment::Literal {
                        start_line: literal_start,
                        text: std::mem::take(&mut literal),
                    });
                }
                segments.push(Segment::Directive(token));
                index = next;
                continue;
            }

            // Malformed or unknown directive: keep the whole block literal so
            // interior markers cannot become directives.
            if literal.is_empty() {
                literal_start = (index + 1) as u32;
            }
            let end = failed_directive_end(&lines, index, colon_count);
            for line in &lines[index..end] {
                literal.push_str(line);
            }
            index = end;
            continue;
        }

        if literal.is_empty() {
            literal_start = (index + 1) as u32;
        }
        literal.push_str(lines[index]);
        index += 1;
    }

    if !literal.is_empty() {
        segments.push(Segment::Literal {
            start_line: literal_start,
            text: literal,
        });
    }
    segments
}

/// Parse a literal segment with the plain GFM pipeline (no directive scan).
fn parse_plain_tokens(text: &str) -> Vec<Token> {
    let arena = Arena::new();
    let options = gfm_options();
    let root = parse_document(&arena, text, &options);
    let source = Source::new(text);
    block_children(root, &source)
}

/// Parse Markdown into a flat, markdown-it-compatible token stream.
///
/// The returned list contains the block tokens of the document in tree order.
/// `inline` tokens carry their inline children in [`Token::children`]. Tokens
/// use markdown-it types (`heading_open`, `paragraph_open`, `link_open`,
/// `image`, `fence`, `hr`, `text`, `em_open`, ...), plus `content`, `attrs`,
/// `tag`, `nesting`, `info`, `line` and `column`.
///
/// Attribute blocks written after a link (`{.button}`,
/// `{.button-secondary}`, `{.button color="#dc2626"}`) are attached to the
/// preceding `link_open` token as `class`/`color`/etc. attributes, and the raw
/// text is removed from the inline children.
///
/// Email directives (`::: spacer`, `::: columns`, `::: column`, `::: card`,
/// `::: callout`, `::: kpis`, `::: steps`, `::: rating`, `::: chart`,
/// `::: sparkline`) are scanned before comrak runs and emitted as atomic tokens
/// with their nested content in [`Token::children`]. Only authored directive
/// attributes are kept, directive tokens start at column 1, and malformed or
/// unknown blocks stay literal Markdown. A nested directive opener inside a
/// `card`, `callout`, `kpis`, `steps`, `chart` or `sparkline` makes the whole
/// outer container literal. Fenced code is never scanned for directives.
/// `kpis`, `steps`, `chart` and `sparkline` carry the parsed body blocks;
/// `rating` carries only `attrs["value"]` and no children.
///
/// # Arguments
///
/// * `text` - Markdown source.
///
/// # Returns
///
/// Block tokens in tree order. Inline children are nested under `inline`.
///
/// # Examples
///
/// ```
/// # use amail_md_comrak::parse_tokens;
/// let tokens = parse_tokens("# Hello\n");
/// assert_eq!(tokens[0].token_type, "heading_open");
/// assert_eq!(tokens[1].content, "Hello");
/// ```
///
/// ```
/// # use amail_md_comrak::parse_tokens;
/// let tokens = parse_tokens("::: spacer\n:::\n");
/// assert_eq!(tokens.len(), 1);
/// assert_eq!(tokens[0].token_type, "spacer");
/// ```
pub fn parse_tokens(text: &str) -> Vec<Token> {
    let mut tokens = Vec::new();
    for segment in scan_directives(text) {
        match segment {
            Segment::Literal { start_line, text } => {
                let mut literal = parse_plain_tokens(&text);
                shift_token_lines(&mut literal, start_line - 1);
                tokens.extend(literal);
            }
            Segment::Directive(token) => tokens.push(token),
        }
    }
    tokens
}

#[cfg(test)]
mod tests {
    use super::*;

    const GFM_TABLE: &str = "| a | b |\n|---|---|\n| c | d |\n";
    const PARAGRAPH: &str = "Hello world\n";

    #[test]
    fn parse_count_gfm_table_returns_all_table_nodes() {
        assert_eq!(parse_count(GFM_TABLE), 12);
    }

    #[test]
    fn parse_positions_gfm_table_spans_three_columns() {
        let positions = parse_positions(GFM_TABLE);

        assert_eq!(positions.len(), 12);
        assert_eq!(positions[0], (1, 1, 3, 9));
        assert_eq!(positions[1], (1, 1, 3, 9));
        assert_eq!(positions[11], (3, 7, 3, 7));
    }

    #[test]
    fn parse_positions_non_empty_input_are_one_based() {
        let positions = parse_positions(PARAGRAPH);

        assert_eq!(positions.len(), 3);
        assert_eq!(positions[1], (1, 1, 1, 11));
        for (start_line, start_col, end_line, end_col) in positions {
            assert!(start_line >= 1);
            assert!(start_col >= 1);
            assert!(end_line >= 1);
            assert!(end_col >= 1);
        }
    }

    #[test]
    fn parse_count_empty_input_counts_only_the_document() {
        assert_eq!(parse_count(""), 1);
    }

    #[test]
    fn parse_positions_empty_input_returns_document_position() {
        assert_eq!(parse_positions(""), vec![(1, 1, 0, 0)]);
    }

    #[test]
    fn parse_flat_packs_little_endian_position_records() {
        let positions = parse_positions(PARAGRAPH);
        let flat = parse_flat(PARAGRAPH);

        assert_eq!(flat.len(), positions.len() * 16);
        for (index, (start_line, start_col, end_line, end_col)) in positions.iter().enumerate() {
            let offset = index * 16;
            assert_eq!(&flat[offset..offset + 4], &start_line.to_le_bytes());
            assert_eq!(&flat[offset + 4..offset + 8], &start_col.to_le_bytes());
            assert_eq!(&flat[offset + 8..offset + 12], &end_line.to_le_bytes());
            assert_eq!(&flat[offset + 12..offset + 16], &end_col.to_le_bytes());
        }
    }
}

#[cfg(test)]
mod token_tests {
    use super::*;

    fn types(tokens: &[Token]) -> Vec<&str> {
        tokens.iter().map(|token| token.token_type).collect()
    }

    fn child_types(token: &Token) -> Vec<&str> {
        types(&token.children)
    }

    fn find<'a>(tokens: &'a [Token], token_type: &str) -> &'a Token {
        tokens
            .iter()
            .find(|token| token.token_type == token_type)
            .unwrap_or_else(|| panic!("missing token {token_type} in {:?}", types(tokens)))
    }

    fn inline(tokens: &[Token]) -> &Token {
        find(tokens, "inline")
    }

    fn attr<'a>(token: &'a Token, name: &str) -> Option<&'a str> {
        token
            .attrs
            .iter()
            .find(|(key, _)| key == name)
            .map(|(_, value)| value.as_str())
    }

    #[test]
    fn heading_tokens_have_markdown_it_shape_and_positions() {
        let tokens = parse_tokens("# Hello\n");

        assert_eq!(
            types(&tokens),
            vec!["heading_open", "inline", "heading_close"]
        );
        let open = &tokens[0];
        assert_eq!(open.tag, "h1");
        assert_eq!(open.nesting, 1);
        assert_eq!((open.line, open.column), (1, 1));

        let inline = &tokens[1];
        assert_eq!(inline.content, "Hello");
        assert_eq!((inline.line, inline.column), (1, 3));
        assert_eq!(child_types(inline), vec!["text"]);
        assert_eq!(inline.children[0].content, "Hello");
        assert_eq!((inline.children[0].line, inline.children[0].column), (1, 3));

        let close = &tokens[2];
        assert_eq!(close.tag, "h1");
        assert_eq!(close.nesting, -1);
    }

    #[test]
    fn paragraph_tokens_carry_raw_inline_content() {
        let tokens = parse_tokens("Hello world\n");

        assert_eq!(
            types(&tokens),
            vec!["paragraph_open", "inline", "paragraph_close"]
        );
        assert_eq!(tokens[0].tag, "p");
        assert_eq!((tokens[0].line, tokens[0].column), (1, 1));
        assert_eq!(inline(&tokens).content, "Hello world");
        assert_eq!(child_types(inline(&tokens)), vec!["text"]);
    }

    #[test]
    fn link_tokens_have_href_and_inline_children() {
        let tokens = parse_tokens("[Click](https://example.com)\n");
        let inline = inline(&tokens);

        assert_eq!(child_types(inline), vec!["link_open", "text", "link_close"]);
        let link = &inline.children[0];
        assert_eq!(link.tag, "a");
        assert_eq!(link.nesting, 1);
        assert_eq!(attr(link, "href"), Some("https://example.com"));
        assert_eq!((link.line, link.column), (1, 1));
        assert_eq!(inline.children[1].content, "Click");
        assert_eq!((inline.children[1].line, inline.children[1].column), (1, 2));
        assert_eq!(inline.children[2].nesting, -1);
    }

    #[test]
    fn image_token_has_src_alt_and_alt_text_content() {
        let tokens = parse_tokens("![Alt text](https://example.com/a.png)\n");
        let inline = inline(&tokens);

        assert_eq!(child_types(inline), vec!["image"]);
        let image = &inline.children[0];
        assert_eq!(image.tag, "img");
        assert_eq!(image.nesting, 0);
        assert_eq!(image.content, "Alt text");
        assert_eq!(attr(image, "src"), Some("https://example.com/a.png"));
        assert_eq!(attr(image, "alt"), Some(""));
        assert_eq!((image.line, image.column), (1, 1));
    }

    #[test]
    fn button_attr_class_is_attached_to_the_link() {
        let tokens = parse_tokens("[Click me](https://example.com){.button}\n");
        let inline = inline(&tokens);
        let link = &inline.children[0];

        assert_eq!(link.token_type, "link_open");
        assert_eq!(attr(link, "class"), Some("button"));
        assert!(
            inline
                .children
                .iter()
                .all(|child| !child.content.contains("{.button}")),
            "attrs text must be removed from the inline children"
        );
        assert_eq!(inline.content, "[Click me](https://example.com){.button}");
    }

    #[test]
    fn button_attr_variant_is_attached_to_the_link() {
        let tokens = parse_tokens("[Learn](https://example.com){.button-secondary}\n");

        let link = &inline(&tokens).children[0];

        assert_eq!(attr(link, "class"), Some("button-secondary"));
    }

    #[test]
    fn button_attr_color_is_attached_to_the_link() {
        let tokens = parse_tokens("[Shop](https://example.com){.button color=\"#dc2626\"}\n");

        let link = &inline(&tokens).children[0];

        assert_eq!(attr(link, "class"), Some("button"));
        assert_eq!(attr(link, "color"), Some("#dc2626"));
    }

    #[test]
    fn bullet_list_tokens_match_markdown_it_order_and_positions() {
        let tokens = parse_tokens("- one\n- two\n");

        assert_eq!(
            types(&tokens),
            vec![
                "bullet_list_open",
                "list_item_open",
                "paragraph_open",
                "inline",
                "paragraph_close",
                "list_item_close",
                "list_item_open",
                "paragraph_open",
                "inline",
                "paragraph_close",
                "list_item_close",
                "bullet_list_close",
            ]
        );
        assert_eq!(tokens[0].tag, "ul");
        assert_eq!((tokens[0].line, tokens[0].column), (1, 1));
        assert_eq!((tokens[1].line, tokens[1].column), (1, 1));
        assert_eq!((tokens[2].line, tokens[2].column), (1, 3));
        let second_item = &tokens[6];
        assert_eq!((second_item.line, second_item.column), (2, 1));
        assert_eq!(tokens[3].content, "one");
    }

    #[test]
    fn ordered_list_tokens_carry_start_and_item_ordinal() {
        let tokens = parse_tokens("3. three\n");

        assert_eq!(tokens[0].token_type, "ordered_list_open");
        assert_eq!(tokens[0].tag, "ol");
        assert_eq!(attr(&tokens[0], "start"), Some("3"));
        assert_eq!(tokens[1].token_type, "list_item_open");
        assert_eq!(tokens[1].info, "3");
    }

    #[test]
    fn blockquote_tokens_keep_inner_block_positions() {
        let tokens = parse_tokens("> hello\n");

        assert_eq!(
            types(&tokens),
            vec![
                "blockquote_open",
                "paragraph_open",
                "inline",
                "paragraph_close",
                "blockquote_close",
            ]
        );
        assert_eq!(tokens[0].tag, "blockquote");
        let paragraph = &tokens[1];
        assert_eq!((paragraph.line, paragraph.column), (1, 3));
        assert_eq!(tokens[2].content, "hello");
    }

    #[test]
    fn fence_token_carries_info_and_literal_content() {
        let tokens = parse_tokens("```js\nx=1\n```\n");

        assert_eq!(types(&tokens), vec!["fence"]);
        let fence = &tokens[0];
        assert_eq!(fence.tag, "code");
        assert_eq!(fence.nesting, 0);
        assert_eq!(fence.info, "js");
        assert_eq!(fence.content, "x=1\n");
        assert_eq!((fence.line, fence.column), (1, 1));
    }

    #[test]
    fn thematic_break_token_is_hr() {
        let tokens = parse_tokens("---\n");

        assert_eq!(types(&tokens), vec!["hr"]);
        assert_eq!(tokens[0].tag, "hr");
        assert_eq!(tokens[0].nesting, 0);
    }

    #[test]
    fn inline_emphasis_strike_and_code_have_compatible_types() {
        let tokens = parse_tokens("a **b** _c_ ~~d~~ `e`\n");
        let inline = inline(&tokens);

        assert_eq!(
            child_types(inline),
            vec![
                "text",
                "strong_open",
                "text",
                "strong_close",
                "text",
                "em_open",
                "text",
                "em_close",
                "text",
                "s_open",
                "text",
                "s_close",
                "text",
                "code_inline",
            ]
        );
        assert_eq!(inline.children[1].tag, "strong");
        assert_eq!(inline.children[5].tag, "em");
        assert_eq!(inline.children[9].tag, "s");
        assert_eq!(inline.children[13].content, "e");
    }

    #[test]
    fn multiline_document_reports_each_block_and_inline_line() {
        let tokens = parse_tokens("# Title\n\nParagraph\n\nSee [x](/page)\n");

        let heading = find(&tokens, "heading_open");
        let paragraph = find(&tokens, "paragraph_open");
        let link = tokens
            .iter()
            .filter(|token| token.token_type == "inline")
            .flat_map(|token| token.children.iter())
            .find(|child| child.token_type == "link_open")
            .expect("link_open child");

        assert_eq!((heading.line, heading.column), (1, 1));
        assert_eq!((paragraph.line, paragraph.column), (3, 1));
        assert_eq!((link.line, link.column), (5, 5));
    }

    #[test]
    fn task_item_checked_and_unchecked_set_the_checked_attr() {
        let checked = parse_tokens("- [x] done\n");
        let unchecked = parse_tokens("- [ ] todo\n");

        let checked_open = find(&checked, "list_item_open");
        assert_eq!(attr(checked_open, "class"), Some("task-list-item"));
        assert_eq!(attr(checked_open, "checked"), Some("true"));

        let unchecked_open = find(&unchecked, "list_item_open");
        assert_eq!(attr(unchecked_open, "class"), Some("task-list-item"));
        assert_eq!(attr(unchecked_open, "checked"), Some("false"));
    }

    #[test]
    fn mixed_task_and_normal_items_keep_distinct_item_tokens() {
        let tokens = parse_tokens("- [x] done\n- normal\n- [ ] todo\n");

        let items: Vec<&Token> = tokens
            .iter()
            .filter(|token| token.token_type == "list_item_open")
            .collect();

        assert_eq!(items.len(), 3);
        assert_eq!(attr(items[0], "checked"), Some("true"));
        assert_eq!(attr(items[1], "class"), None);
        assert_eq!(attr(items[1], "checked"), None);
        assert_eq!(attr(items[2], "checked"), Some("false"));
    }

    #[test]
    fn footnote_reference_emits_label_attr_and_no_children() {
        let tokens = parse_tokens("Text[^note]\n\n[^note]: A note.\n");

        let inline = inline(&tokens);
        let reference = inline
            .children
            .iter()
            .find(|child| child.token_type == "footnote_ref")
            .expect("footnote_ref child");

        assert_eq!(reference.nesting, 0);
        assert_eq!(attr(reference, "label"), Some("note"));
        assert!(reference.children.is_empty());
    }

    #[test]
    fn footnote_definition_emits_open_label_children_and_close() {
        let tokens = parse_tokens("Text[^note]\n\n[^note]: A **note**.\n");

        let open_index = tokens
            .iter()
            .position(|token| token.token_type == "footnote_definition_open")
            .expect("footnote_definition_open");
        let close_index = tokens
            .iter()
            .position(|token| token.token_type == "footnote_definition_close")
            .expect("footnote_definition_close");

        let open = &tokens[open_index];
        assert_eq!(open.nesting, 1);
        assert_eq!(attr(open, "label"), Some("note"));

        let inner: Vec<&str> = tokens[open_index + 1..close_index]
            .iter()
            .map(|token| token.token_type)
            .collect();
        assert_eq!(inner, vec!["paragraph_open", "inline", "paragraph_close"]);

        let close = &tokens[close_index];
        assert_eq!(close.nesting, -1);
        assert_eq!(attr(close, "label"), Some("note"));
    }

    #[test]
    fn directive_spacer_emits_atomic_token_at_the_opener_line() {
        let tokens = parse_tokens("::: spacer height=\"32px\"\n:::\n");

        assert_eq!(types(&tokens), vec!["spacer"]);
        let spacer = &tokens[0];
        assert_eq!(spacer.tag, "");
        assert_eq!(spacer.nesting, 0);
        assert_eq!(spacer.content, "");
        assert_eq!(spacer.info, "");
        assert_eq!(attr(spacer, "height"), Some("32px"));
        assert_eq!((spacer.line, spacer.column), (1, 1));
        assert!(spacer.children.is_empty());
    }

    #[test]
    fn directive_minimal_spacer_has_no_attrs() {
        let tokens = parse_tokens("::: spacer\n:::\n");

        assert_eq!(types(&tokens), vec!["spacer"]);
        assert!(tokens[0].attrs.is_empty());
        assert!(tokens[0].children.is_empty());
    }

    #[test]
    fn directive_columns_wrap_cells_with_absolute_body_lines() {
        let tokens =
            parse_tokens("::: columns\n::: column\nLeft\n:::\n::: column\nRight\n:::\n:::\n");

        assert_eq!(types(&tokens), vec!["columns"]);
        let columns = &tokens[0];
        assert_eq!((columns.line, columns.column), (1, 1));
        assert_eq!(types(&columns.children), vec!["column", "column"]);

        let first = &columns.children[0];
        assert_eq!((first.line, first.column), (2, 1));
        assert_eq!(
            types(&first.children),
            vec!["paragraph_open", "inline", "paragraph_close"]
        );
        assert_eq!(first.children[1].content, "Left");
        assert_eq!(first.children[0].line, 3);
        assert_eq!(first.children[1].line, 3);
        assert_eq!(first.children[1].children[0].line, 3);

        let second = &columns.children[1];
        assert_eq!((second.line, second.column), (5, 1));
        assert_eq!(second.children[1].content, "Right");
        assert_eq!(second.children[0].line, 6);
    }

    #[test]
    fn directive_attrs_strip_quotes_and_drop_unknown_keys() {
        let tokens = parse_tokens(
            "::: columns gap='8px' ignored=\"x\"\n::: column width=\"50%\"\nA\n:::\n:::\n",
        );

        assert_eq!(attr(&tokens[0], "gap"), Some("8px"));
        assert_eq!(attr(&tokens[0], "ignored"), None);
        assert_eq!(attr(&tokens[0].children[0], "width"), Some("50%"));
    }

    #[test]
    fn directive_bare_attr_value_is_accepted() {
        let tokens = parse_tokens("::: spacer height=32px\n:::\n");

        assert_eq!(attr(&tokens[0], "height"), Some("32px"));
    }

    #[test]
    fn directive_unknown_container_is_literal() {
        let tokens = parse_tokens("::: alert\nBody\n:::\n");

        assert_eq!(
            types(&tokens),
            vec!["paragraph_open", "inline", "paragraph_close"]
        );
        assert_eq!(tokens[1].content, "::: alert\nBody\n:::");
    }

    #[test]
    fn directive_minimal_card_wraps_body_with_absolute_lines() {
        let tokens = parse_tokens("::: card\nBody\n:::\n");

        assert_eq!(types(&tokens), vec!["card"]);
        let card = &tokens[0];
        assert_eq!(
            (card.nesting, card.tag.as_str(), card.info.as_str()),
            (0, "", "")
        );
        assert_eq!(card.content, "");
        assert!(card.attrs.is_empty());
        assert_eq!((card.line, card.column), (1, 1));
        assert_eq!(
            types(&card.children),
            vec!["paragraph_open", "inline", "paragraph_close"]
        );
        assert_eq!(card.children[1].content, "Body");
        assert_eq!((card.children[0].line, card.children[0].column), (2, 1));
        assert_eq!(card.children[1].line, 2);
        assert_eq!(card.children[1].children[0].line, 2);
    }

    #[test]
    fn directive_card_body_keeps_heading_list_and_fence_lines() {
        let tokens = parse_tokens("::: card\n### Title\n\n- one\n- two\n\n```js\nx=1\n```\n:::\n");

        assert_eq!(types(&tokens), vec!["card"]);
        let card = &tokens[0];
        let heading = &card.children[0];
        assert_eq!(heading.token_type, "heading_open");
        assert_eq!(heading.tag, "h3");
        assert_eq!((heading.line, heading.column), (2, 1));
        assert_eq!(card.children[1].content, "Title");

        let list = find(&card.children, "bullet_list_open");
        assert_eq!((list.line, list.column), (4, 1));

        let fence = find(&card.children, "fence");
        assert_eq!(
            (fence.info.as_str(), fence.content.as_str()),
            ("js", "x=1\n")
        );
        assert_eq!((fence.line, fence.column), (7, 1));
    }

    #[test]
    fn directive_callout_default_has_no_attrs_and_keeps_body_lines() {
        let tokens = parse_tokens("::: callout\nBody\n:::\n");

        assert_eq!(types(&tokens), vec!["callout"]);
        let callout = &tokens[0];
        assert_eq!(
            (callout.nesting, callout.tag.as_str(), callout.info.as_str()),
            (0, "", "")
        );
        assert!(callout.attrs.is_empty());
        assert_eq!((callout.line, callout.column), (1, 1));
        assert_eq!(
            types(&callout.children),
            vec!["paragraph_open", "inline", "paragraph_close"]
        );
        assert_eq!(callout.children[1].content, "Body");
        assert_eq!(callout.children[0].line, 2);
    }

    #[test]
    fn directive_callout_variants_reach_the_variant_attr() {
        for variant in ["info", "success", "warning", "error"] {
            let source = format!("::: callout {variant}\nBody\n:::\n");
            let tokens = parse_tokens(&source);

            assert_eq!(types(&tokens), vec!["callout"]);
            assert_eq!(attr(&tokens[0], "variant"), Some(variant));
            assert_eq!(tokens[0].children[1].content, "Body");
        }
    }

    #[test]
    fn directive_unknown_callout_variant_is_literal() {
        let tokens = parse_tokens("::: callout danger\nBody\n:::\n");

        assert_eq!(
            types(&tokens),
            vec!["paragraph_open", "inline", "paragraph_close"]
        );
        assert_eq!(tokens[1].content, "::: callout danger\nBody\n:::");
    }

    #[test]
    fn directive_callout_key_value_arguments_are_literal() {
        let tokens = parse_tokens("::: callout variant=warning\nBody\n:::\n");

        assert_eq!(
            types(&tokens),
            vec!["paragraph_open", "inline", "paragraph_close"]
        );
        assert_eq!(tokens[1].content, "::: callout variant=warning\nBody\n:::");
    }

    #[test]
    fn directive_card_argument_is_literal() {
        let tokens = parse_tokens("::: card extra\nBody\n:::\n");

        assert_eq!(
            types(&tokens),
            vec!["paragraph_open", "inline", "paragraph_close"]
        );
        assert_eq!(tokens[1].content, "::: card extra\nBody\n:::");
    }

    #[test]
    fn directive_unclosed_card_is_literal() {
        let tokens = parse_tokens("::: card\nBody\n");

        assert_eq!(
            types(&tokens),
            vec!["paragraph_open", "inline", "paragraph_close"]
        );
        assert_eq!(tokens[1].content, "::: card\nBody");
    }

    #[test]
    fn directive_nested_container_makes_the_outer_block_literal() {
        let tokens = parse_tokens("::: card\n::: callout\nBody\n:::\n:::\n");

        assert_eq!(
            types(&tokens),
            vec!["paragraph_open", "inline", "paragraph_close"]
        );
        assert_eq!(tokens[1].content, "::: card\n::: callout\nBody\n:::\n:::");
        assert!(
            !types(&tokens).contains(&"card") && !types(&tokens).contains(&"callout"),
            "a nested opener must not promote either container"
        );
    }

    #[test]
    fn directive_card_body_fence_with_marker_does_not_close_the_card() {
        let tokens = parse_tokens("::: card\n```\n:::\n```\n:::\n");

        assert_eq!(types(&tokens), vec!["card"]);
        let card = &tokens[0];
        assert_eq!(types(&card.children), vec!["fence"]);
        assert_eq!(card.children[0].content, ":::\n");
        assert_eq!((card.children[0].line, card.children[0].column), (2, 1));
    }

    #[test]
    fn directive_markers_inside_a_fence_stay_code() {
        let tokens = parse_tokens("```markdown\n::: spacer\n:::\n```\n");

        assert_eq!(types(&tokens), vec!["fence"]);
        assert_eq!(tokens[0].content, "::: spacer\n:::\n");
        assert_eq!(tokens[0].info, "markdown");
    }

    #[test]
    fn directive_unclosed_columns_is_literal() {
        let tokens = parse_tokens("::: columns\n::: column\nLeft\n");

        assert_eq!(
            types(&tokens),
            vec!["paragraph_open", "inline", "paragraph_close"]
        );
        assert_eq!(tokens[1].content, "::: columns\n::: column\nLeft");
    }

    #[test]
    fn directive_top_level_column_is_literal() {
        let tokens = parse_tokens("::: column\nLeft\n:::\n");

        assert_eq!(
            types(&tokens),
            vec!["paragraph_open", "inline", "paragraph_close"]
        );
        assert_eq!(tokens[1].content, "::: column\nLeft\n:::");
    }

    #[test]
    fn directive_spacer_non_whitespace_body_is_literal() {
        let tokens = parse_tokens("::: spacer\nLeft\n:::\n");

        assert_eq!(
            types(&tokens),
            vec!["paragraph_open", "inline", "paragraph_close"]
        );
        assert_eq!(tokens[1].content, "::: spacer\nLeft\n:::");
    }

    #[test]
    fn directive_malformed_columns_keeps_interior_markers_literal() {
        let tokens = parse_tokens("::: columns\n::: spacer\n:::\n:::\n");

        assert_eq!(
            types(&tokens),
            vec!["paragraph_open", "inline", "paragraph_close"]
        );
        assert_eq!(tokens[1].content, "::: columns\n::: spacer\n:::\n:::");
        assert!(
            !types(&tokens).contains(&"spacer"),
            "a malformed columns block must not emit an interior spacer"
        );
    }

    #[test]
    fn directive_spacer_requires_a_same_length_closer() {
        let tokens = parse_tokens(":::: spacer\n:::\n");

        assert_eq!(
            types(&tokens),
            vec!["paragraph_open", "inline", "paragraph_close"]
        );
        assert_eq!(tokens[1].content, ":::: spacer\n:::");

        let closed = parse_tokens(":::: spacer height=32px\n::::\n");
        assert_eq!(types(&closed), vec!["spacer"]);
        assert_eq!(attr(&closed[0], "height"), Some("32px"));
    }

    #[test]
    fn directive_cell_fence_with_marker_does_not_close_the_cell() {
        let tokens = parse_tokens("::: columns\n::: column\n```\n:::\n```\n:::\n:::\n");

        assert_eq!(types(&tokens), vec!["columns"]);
        let column = &tokens[0].children[0];
        assert_eq!(types(&column.children), vec!["fence"]);
        assert_eq!(column.children[0].content, ":::\n");
    }

    #[test]
    fn directive_kpis_emits_atomic_token_with_list_children_and_lines() {
        let tokens = parse_tokens("::: kpis\n- Revenue: $12,400\n- Customers: 1,240\n:::\n");

        assert_eq!(types(&tokens), vec!["kpis"]);
        let kpis = &tokens[0];
        assert_eq!(
            (
                kpis.nesting,
                kpis.tag.as_str(),
                kpis.info.as_str(),
                kpis.content.as_str()
            ),
            (0, "", "", "")
        );
        assert!(kpis.attrs.is_empty());
        assert_eq!((kpis.line, kpis.column), (1, 1));
        assert_eq!(
            types(&kpis.children),
            vec![
                "bullet_list_open",
                "list_item_open",
                "paragraph_open",
                "inline",
                "paragraph_close",
                "list_item_close",
                "list_item_open",
                "paragraph_open",
                "inline",
                "paragraph_close",
                "list_item_close",
                "bullet_list_close",
            ]
        );
        assert_eq!((kpis.children[0].line, kpis.children[0].column), (2, 1));
        assert_eq!(kpis.children[3].content, "Revenue: $12,400");
        assert_eq!((kpis.children[6].line, kpis.children[6].column), (3, 1));
        assert_eq!(kpis.children[8].content, "Customers: 1,240");
    }

    #[test]
    fn directive_steps_emits_atomic_token_with_task_list_children() {
        let tokens = parse_tokens("::: steps\n- [x] Done\n- [ ] Next\n:::\n");

        assert_eq!(types(&tokens), vec!["steps"]);
        let steps = &tokens[0];
        assert_eq!((steps.line, steps.column), (1, 1));
        assert!(steps.attrs.is_empty());
        assert_eq!(steps.children[0].token_type, "bullet_list_open");

        let items: Vec<&Token> = steps
            .children
            .iter()
            .filter(|token| token.token_type == "list_item_open")
            .collect();
        assert_eq!(items.len(), 2);
        assert_eq!(attr(items[0], "class"), Some("task-list-item"));
        assert_eq!(attr(items[0], "checked"), Some("true"));
        assert_eq!(attr(items[1], "checked"), Some("false"));
        assert_eq!((items[0].line, items[0].column), (2, 1));
        assert_eq!((items[1].line, items[1].column), (3, 1));
    }

    #[test]
    fn directive_rating_emits_value_attr_and_no_children() {
        let tokens = parse_tokens("::: rating 4\n:::\n");

        assert_eq!(types(&tokens), vec!["rating"]);
        let rating = &tokens[0];
        assert_eq!(
            (
                rating.nesting,
                rating.tag.as_str(),
                rating.info.as_str(),
                rating.content.as_str()
            ),
            (0, "", "", "")
        );
        assert_eq!(rating.attrs, vec![("value".to_string(), "4".to_string())]);
        assert!(rating.children.is_empty());
        assert_eq!((rating.line, rating.column), (1, 1));
    }

    #[test]
    fn directive_rating_accepts_every_value_in_range() {
        for value in 1..=5 {
            let source = format!("::: rating {value}\n:::\n");
            let tokens = parse_tokens(&source);
            let expected = value.to_string();

            assert_eq!(types(&tokens), vec!["rating"]);
            assert_eq!(attr(&tokens[0], "value"), Some(expected.as_str()));
        }
    }

    #[test]
    fn directive_rating_invalid_arguments_are_literal() {
        for opener in [
            "::: rating 0",
            "::: rating 6",
            "::: rating",
            "::: rating four",
            "::: rating 4 5",
            "::: rating 4.0",
        ] {
            let source = format!("{opener}\n:::\n");
            let tokens = parse_tokens(&source);

            assert_eq!(
                types(&tokens),
                vec!["paragraph_open", "inline", "paragraph_close"],
                "{opener} must stay literal"
            );
            assert_eq!(tokens[1].content, format!("{opener}\n:::"));
        }
    }

    #[test]
    fn directive_rating_non_whitespace_body_is_literal() {
        let tokens = parse_tokens("::: rating 4\nBody\n:::\n");

        assert_eq!(
            types(&tokens),
            vec!["paragraph_open", "inline", "paragraph_close"]
        );
        assert_eq!(tokens[1].content, "::: rating 4\nBody\n:::");
    }

    #[test]
    fn directive_unclosed_rating_is_literal() {
        let tokens = parse_tokens("::: rating 4\n");

        assert_eq!(
            types(&tokens),
            vec!["paragraph_open", "inline", "paragraph_close"]
        );
        assert_eq!(tokens[1].content, "::: rating 4");
    }

    #[test]
    fn directive_kpis_argument_is_literal() {
        let tokens = parse_tokens("::: kpis color=red\n- Revenue: 1\n:::\n");

        assert!(!types(&tokens).contains(&"kpis"));
        let inline: Vec<&str> = tokens
            .iter()
            .filter(|token| token.token_type == "inline")
            .map(|token| token.content.as_str())
            .collect();
        assert_eq!(inline, vec!["::: kpis color=red", "Revenue: 1\n:::"]);
    }

    #[test]
    fn directive_unclosed_kpis_is_literal() {
        let tokens = parse_tokens("::: kpis\n- Revenue: 1\n");

        assert!(!types(&tokens).contains(&"kpis"));
        let inline: Vec<&str> = tokens
            .iter()
            .filter(|token| token.token_type == "inline")
            .map(|token| token.content.as_str())
            .collect();
        assert_eq!(inline, vec!["::: kpis", "Revenue: 1"]);
    }

    #[test]
    fn directive_kpis_nested_opener_keeps_the_whole_block_literal() {
        let tokens = parse_tokens("::: kpis\n::: card\n- Revenue: 1\n:::\n:::\n");

        assert!(!types(&tokens).contains(&"kpis"));
        assert!(!types(&tokens).contains(&"card"));
        let inline: Vec<&str> = tokens
            .iter()
            .filter(|token| token.token_type == "inline")
            .map(|token| token.content.as_str())
            .collect();
        assert_eq!(inline, vec!["::: kpis\n::: card", "Revenue: 1\n:::\n:::"]);
    }

    #[test]
    fn directive_steps_nested_opener_keeps_the_whole_block_literal() {
        let tokens = parse_tokens("::: steps\n::: callout\n- [x] Done\n:::\n:::\n");

        assert!(!types(&tokens).contains(&"steps"));
        assert!(!types(&tokens).contains(&"callout"));
        let inline: Vec<&str> = tokens
            .iter()
            .filter(|token| token.token_type == "inline")
            .map(|token| token.content.as_str())
            .collect();
        assert_eq!(inline, vec!["::: steps\n::: callout", "Done\n:::\n:::"]);
    }

    #[test]
    fn directive_data_positions_keep_the_opener_and_body_lines() {
        let tokens = parse_tokens("# Intro\n\n::: rating 3\n:::\n\n::: kpis\n- Revenue: 1\n:::\n");

        assert_eq!(
            types(&tokens),
            vec!["heading_open", "inline", "heading_close", "rating", "kpis",]
        );
        assert_eq!((tokens[3].line, tokens[3].column), (3, 1));
        assert_eq!((tokens[4].line, tokens[4].column), (6, 1));
        assert_eq!(tokens[4].children[0].line, 7);
    }

    #[test]
    fn directive_data_markers_inside_a_fence_stay_code() {
        let tokens = parse_tokens("```markdown\n::: rating 4\n:::\n```\n");

        assert_eq!(types(&tokens), vec!["fence"]);
        assert_eq!(tokens[0].content, "::: rating 4\n:::\n");
        assert_eq!(tokens[0].info, "markdown");
    }

    #[test]
    fn directive_kpis_body_fence_with_marker_does_not_close_the_block() {
        let tokens = parse_tokens("::: kpis\n```\n:::\n```\n- Revenue: 1\n:::\n");

        assert_eq!(types(&tokens), vec!["kpis"]);
        let fence = find(&tokens[0].children, "fence");
        assert_eq!(fence.content, ":::\n");
        assert_eq!((fence.line, fence.column), (2, 1));
    }

    #[test]
    fn directive_four_colon_rating_closes_with_four_colons() {
        let tokens = parse_tokens(":::: rating 2\n::::\n");

        assert_eq!(types(&tokens), vec!["rating"]);
        assert_eq!(attr(&tokens[0], "value"), Some("2"));
        assert_eq!((tokens[0].line, tokens[0].column), (1, 1));
    }

    #[test]
    fn directive_chart_emits_atomic_token_with_list_children_and_lines() {
        let tokens = parse_tokens("::: chart\n- Groceries: 420\n- Dining: 260\n:::\n");

        assert_eq!(types(&tokens), vec!["chart"]);
        let chart = &tokens[0];
        assert_eq!(
            (
                chart.nesting,
                chart.tag.as_str(),
                chart.info.as_str(),
                chart.content.as_str()
            ),
            (0, "", "", "")
        );
        assert!(chart.attrs.is_empty());
        assert_eq!((chart.line, chart.column), (1, 1));
        assert_eq!(
            types(&chart.children),
            vec![
                "bullet_list_open",
                "list_item_open",
                "paragraph_open",
                "inline",
                "paragraph_close",
                "list_item_close",
                "list_item_open",
                "paragraph_open",
                "inline",
                "paragraph_close",
                "list_item_close",
                "bullet_list_close",
            ]
        );
        assert_eq!((chart.children[0].line, chart.children[0].column), (2, 1));
        assert_eq!(chart.children[3].content, "Groceries: 420");
        assert_eq!((chart.children[6].line, chart.children[6].column), (3, 1));
        assert_eq!(chart.children[8].content, "Dining: 260");
    }

    #[test]
    fn directive_sparkline_emits_atomic_token_with_list_children_and_lines() {
        let tokens = parse_tokens("::: sparkline\n- 12\n- 18\n:::\n");

        assert_eq!(types(&tokens), vec!["sparkline"]);
        let sparkline = &tokens[0];
        assert_eq!(
            (
                sparkline.nesting,
                sparkline.tag.as_str(),
                sparkline.info.as_str(),
                sparkline.content.as_str()
            ),
            (0, "", "", "")
        );
        assert!(sparkline.attrs.is_empty());
        assert_eq!((sparkline.line, sparkline.column), (1, 1));
        assert_eq!(sparkline.children[0].token_type, "bullet_list_open");
        assert_eq!(
            (sparkline.children[0].line, sparkline.children[0].column),
            (2, 1)
        );
        assert_eq!(sparkline.children[3].content, "12");
        assert_eq!(
            (sparkline.children[6].line, sparkline.children[6].column),
            (3, 1)
        );
        assert_eq!(sparkline.children[8].content, "18");
    }

    #[test]
    fn directive_chart_accepts_an_ordered_list_body() {
        let tokens = parse_tokens("::: chart\n1. A: 1\n2. B: 2\n:::\n");

        assert_eq!(types(&tokens), vec!["chart"]);
        assert_eq!(tokens[0].children[0].token_type, "ordered_list_open");
        assert_eq!(tokens[0].children[3].content, "A: 1");
        assert_eq!(tokens[0].children[8].content, "B: 2");
    }

    #[test]
    fn directive_chart_passes_the_body_to_the_builder_without_validation() {
        let tokens = parse_tokens("::: chart\n- Debt: -20\n:::\n");

        assert_eq!(types(&tokens), vec!["chart"]);
        assert_eq!(tokens[0].children[3].content, "Debt: -20");
    }

    #[test]
    fn directive_sparkline_passes_the_body_to_the_builder_without_validation() {
        let tokens = parse_tokens("::: sparkline\n- high\n:::\n");

        assert_eq!(types(&tokens), vec!["sparkline"]);
        assert_eq!(tokens[0].children[3].content, "high");
    }

    #[test]
    fn directive_chart_argument_is_literal() {
        let tokens = parse_tokens("::: chart color=red\n- A: 1\n:::\n");

        assert!(!types(&tokens).contains(&"chart"));
        let inline: Vec<&str> = tokens
            .iter()
            .filter(|token| token.token_type == "inline")
            .map(|token| token.content.as_str())
            .collect();
        assert_eq!(inline, vec!["::: chart color=red", "A: 1\n:::"]);
    }

    #[test]
    fn directive_sparkline_argument_is_literal() {
        let tokens = parse_tokens("::: sparkline height=40\n- 12\n:::\n");

        assert!(!types(&tokens).contains(&"sparkline"));
        let inline: Vec<&str> = tokens
            .iter()
            .filter(|token| token.token_type == "inline")
            .map(|token| token.content.as_str())
            .collect();
        assert_eq!(inline, vec!["::: sparkline height=40", "12\n:::"]);
    }

    #[test]
    fn directive_unclosed_chart_is_literal() {
        let tokens = parse_tokens("::: chart\n- A: 1\n");

        assert!(!types(&tokens).contains(&"chart"));
        let inline: Vec<&str> = tokens
            .iter()
            .filter(|token| token.token_type == "inline")
            .map(|token| token.content.as_str())
            .collect();
        assert_eq!(inline, vec!["::: chart", "A: 1"]);
    }

    #[test]
    fn directive_unclosed_sparkline_is_literal() {
        let tokens = parse_tokens("::: sparkline\n- 12\n");

        assert!(!types(&tokens).contains(&"sparkline"));
        let inline: Vec<&str> = tokens
            .iter()
            .filter(|token| token.token_type == "inline")
            .map(|token| token.content.as_str())
            .collect();
        assert_eq!(inline, vec!["::: sparkline", "12"]);
    }

    #[test]
    fn directive_chart_nested_opener_keeps_the_whole_block_literal() {
        let tokens = parse_tokens("::: chart\n::: card\n- A: 1\n:::\n:::\n");

        assert!(!types(&tokens).contains(&"chart"));
        assert!(!types(&tokens).contains(&"card"));
        let inline: Vec<&str> = tokens
            .iter()
            .filter(|token| token.token_type == "inline")
            .map(|token| token.content.as_str())
            .collect();
        assert_eq!(inline, vec!["::: chart\n::: card", "A: 1\n:::\n:::"]);
    }

    #[test]
    fn directive_sparkline_nested_opener_keeps_the_whole_block_literal() {
        let tokens = parse_tokens("::: sparkline\n::: callout\n- 12\n:::\n:::\n");

        assert!(!types(&tokens).contains(&"sparkline"));
        assert!(!types(&tokens).contains(&"callout"));
        let inline: Vec<&str> = tokens
            .iter()
            .filter(|token| token.token_type == "inline")
            .map(|token| token.content.as_str())
            .collect();
        assert_eq!(inline, vec!["::: sparkline\n::: callout", "12\n:::\n:::"]);
    }

    #[test]
    fn directive_chart_markers_inside_a_fence_stay_code() {
        let tokens = parse_tokens("```markdown\n::: chart\n:::\n```\n");

        assert_eq!(types(&tokens), vec!["fence"]);
        assert_eq!(tokens[0].content, "::: chart\n:::\n");
        assert_eq!(tokens[0].info, "markdown");
    }

    #[test]
    fn directive_chart_body_fence_with_marker_does_not_close_the_block() {
        let tokens = parse_tokens("::: chart\n```\n:::\n```\n- A: 1\n:::\n");

        assert_eq!(types(&tokens), vec!["chart"]);
        let fence = find(&tokens[0].children, "fence");
        assert_eq!(fence.content, ":::\n");
        assert_eq!((fence.line, fence.column), (2, 1));
    }

    #[test]
    fn directive_four_colon_chart_closes_with_four_colons() {
        let tokens = parse_tokens(":::: chart\n- A: 1\n::::\n");

        assert_eq!(types(&tokens), vec!["chart"]);
        assert_eq!((tokens[0].line, tokens[0].column), (1, 1));
        assert_eq!(tokens[0].children[3].content, "A: 1");
    }
}
