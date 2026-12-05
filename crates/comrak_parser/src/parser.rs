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
//!
//! The document root is part of the AST and therefore part of the count and the
//! position list.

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
/// # use amail_md_native::parse_count;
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
/// # use amail_md_native::parse_positions;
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
/// # use amail_md_native::parse_flat;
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
