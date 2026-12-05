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

//! Native comrak Markdown parser for amail-md.
//!
//! This crate is the PyO3 boundary selected by ADR-011. It exposes three
//! parse-only functions to Python in the `amail_md_native` extension module:
//!
//! - `parse_count(text)` — number of AST nodes.
//! - `parse_positions(text)` — one `(start_line, start_col, end_line, end_col)`
//!   record per node.
//! - `parse_flat(text)` — the same records packed as little-endian `u32`
//!   values (16 bytes per node).
//!
//! All functions enable the GFM table, strikethrough, autolink, task list and
//! footnote extensions and report 1-based positions from comrak's `sourcepos`.
//! The Python segmenter and linter remain in Python; this crate only parses.
//!
//! See `README.md` for the build and benchmark commands.

pub mod parser;

pub use parser::{Position, parse_count, parse_flat, parse_positions};

#[cfg(feature = "extension-module")]
mod python {
    use pyo3::prelude::*;
    use pyo3::types::PyBytes;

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

    /// Register the `amail_md_native` extension module.
    #[pymodule]
    fn amail_md_native(m: &Bound<'_, PyModule>) -> PyResult<()> {
        m.add_function(wrap_pyfunction!(parse_count, m)?)?;
        m.add_function(wrap_pyfunction!(parse_positions, m)?)?;
        m.add_function(wrap_pyfunction!(parse_flat, m)?)?;
        Ok(())
    }
}
