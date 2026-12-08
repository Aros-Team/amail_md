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

//! comrak Markdown parser for amail-md.
//!
//! This crate is the PyO3 boundary selected by ADR-011. It exposes four
//! parse-only functions to Python in the `amail_md_comrak` extension module:
//!
//! - `parse_count(text)` — number of AST nodes.
//! - `parse_positions(text)` — one `(start_line, start_col, end_line, end_col)`
//!   record per node.
//! - `parse_flat(text)` — the same records packed as little-endian `u32`
//!   values (16 bytes per node).
//! - `parse_tokens(text)` — a flat, markdown-it-compatible token stream with
//!   nested inline children, `{.button}`-style attributes attached to links,
//!   and atomic `spacer`/`columns`/`column`/`card`/`callout`/`kpis`/`steps`/
//!   `rating`/`chart`/`sparkline` directive tokens.
//!
//! All functions enable the GFM table, strikethrough, autolink, task list and
//! footnote extensions and report 1-based positions from comrak's `sourcepos`.
//! `parse_tokens` scans `:::` directives before comrak runs; the position and
//! count helpers still describe the raw comrak AST. The Python segmenter and
//! linter remain in Python; this crate only parses.
//!
//! See `README.md` for the token and attrs contract and the build commands.

pub mod parser;

pub use parser::{Position, Token, parse_count, parse_flat, parse_positions, parse_tokens};

#[cfg(feature = "extension-module")]
mod python {
    use pyo3::prelude::*;
    use pyo3::types::{PyBytes, PyDict, PyList};

    /// Count the AST nodes produced by a GFM parse.
    ///
    /// Includes the document root, so empty input returns `1`.
    #[pyfunction]
    fn parse_count(text: &str) -> usize {
        crate::parser::parse_count(text)
    }

    /// Return one `(start_line, start_col, end_line, end_col)` per AST node.
    ///
    /// Includes the document root; positions are 1-based.
    #[pyfunction]
    fn parse_positions(text: &str) -> Vec<(u32, u32, u32, u32)> {
        crate::parser::parse_positions(text)
    }

    /// Return the AST positions packed as little-endian `u32` records.
    ///
    /// Each node is 16 bytes: `start_line`, `start_col`, `end_line`, `end_col`.
    #[pyfunction]
    fn parse_flat(py: Python<'_>, text: &str) -> Py<PyBytes> {
        let bytes = crate::parser::parse_flat(text);
        PyBytes::new(py, &bytes).unbind()
    }

    /// Convert one comrak token to a Python `dict`.
    fn token_to_py<'py>(
        py: Python<'py>,
        token: &crate::parser::Token,
    ) -> PyResult<Bound<'py, PyDict>> {
        let dict = PyDict::new(py);
        dict.set_item("type", token.token_type)?;
        dict.set_item("tag", &token.tag)?;
        dict.set_item("nesting", token.nesting)?;
        dict.set_item("content", &token.content)?;
        dict.set_item("info", &token.info)?;
        dict.set_item("line", token.line)?;
        dict.set_item("column", token.column)?;

        let attrs = PyDict::new(py);
        for (key, value) in &token.attrs {
            attrs.set_item(key, value)?;
        }
        dict.set_item("attrs", attrs)?;

        let children = PyList::empty(py);
        for child in &token.children {
            children.append(token_to_py(py, child)?)?;
        }
        dict.set_item("children", children)?;

        Ok(dict)
    }

    /// Parse Markdown into a markdown-it-compatible list of token dicts.
    ///
    /// Each token dict has `type`, `tag`, `nesting`, `content`, `attrs`,
    /// `info`, `line`, `column` and `children`. `inline` tokens carry their
    /// inline children, `columns` carries `column` children, `column`, `card`,
    /// `callout`, `kpis`, `steps`, `chart` and `sparkline` carry their block
    /// children, `rating` is a leaf with `attrs["value"]`, and attribute blocks
    /// after a link are attached to it. `:::` directives are scanned before
    /// comrak runs.
    #[pyfunction]
    fn parse_tokens(py: Python<'_>, text: &str) -> PyResult<Py<PyList>> {
        let list = PyList::empty(py);
        for token in crate::parser::parse_tokens(text) {
            list.append(token_to_py(py, &token)?)?;
        }
        Ok(list.unbind())
    }

    /// Register the `amail_md_comrak` extension module.
    #[pymodule]
    fn amail_md_comrak(m: &Bound<'_, PyModule>) -> PyResult<()> {
        m.add_function(wrap_pyfunction!(parse_count, m)?)?;
        m.add_function(wrap_pyfunction!(parse_positions, m)?)?;
        m.add_function(wrap_pyfunction!(parse_flat, m)?)?;
        m.add_function(wrap_pyfunction!(parse_tokens, m)?)?;
        Ok(())
    }
}
