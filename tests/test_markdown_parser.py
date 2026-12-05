"""Tests for MarkdownItParser reuse and thread isolation."""

from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from markdown_it import MarkdownIt

from amail_md.infrastructure.adapters import markdown_parser
from amail_md.infrastructure.adapters.markdown_parser import MarkdownItParser


class CountingMarkdownIt(MarkdownIt):
    """MarkdownIt subclass that counts constructor calls."""

    constructions: int = 0

    def __init__(self, *args: object, **kwargs: object) -> None:
        """Count the construction and delegate to MarkdownIt."""
        CountingMarkdownIt.constructions += 1
        super().__init__(*args, **kwargs)


def test_markdown_parser_parse_repeated_calls_return_equal_tokens() -> None:
    """Repeated parses of one source must return identical token lists."""
    adapter = MarkdownItParser()
    source = (
        "# Title\n\n"
        "Paragraph with **bold**, a [link](https://example.com), and a list.\n\n"
        "- first\n- second\n"
    )

    first = adapter.parse(source)
    second = adapter.parse(source)
    third = adapter.parse(source)

    assert second == first
    assert third == first


def test_markdown_parser_builds_parser_lazily_once_per_thread(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A fresh thread builds one parser on first use and reuses it afterwards."""
    CountingMarkdownIt.constructions = 0
    monkeypatch.setattr(markdown_parser, "MarkdownIt", CountingMarkdownIt)
    observed: dict[str, int] = {}

    def worker() -> None:
        adapter = MarkdownItParser()
        observed["before_first_parse"] = CountingMarkdownIt.constructions
        adapter.parse("# One")
        observed["after_first_parse"] = CountingMarkdownIt.constructions
        adapter.parse("# Two")
        observed["after_second_parse"] = CountingMarkdownIt.constructions

    thread = threading.Thread(target=worker)
    thread.start()
    thread.join()

    assert observed == {
        "before_first_parse": 0,
        "after_first_parse": 1,
        "after_second_parse": 1,
    }


def test_markdown_parser_concurrent_threads_build_own_parser(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Each thread must construct its own parser instead of sharing one."""
    CountingMarkdownIt.constructions = 0
    monkeypatch.setattr(markdown_parser, "MarkdownIt", CountingMarkdownIt)
    adapter = MarkdownItParser()
    thread_count = 4
    barrier = threading.Barrier(thread_count)

    def worker(index: int) -> None:
        barrier.wait()
        adapter.parse(f"# Thread {index}")

    threads = [
        threading.Thread(target=worker, args=(index,)) for index in range(thread_count)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert CountingMarkdownIt.constructions == thread_count


def test_markdown_parser_concurrent_threads_return_independent_tokens() -> None:
    """Concurrent parses must not leak content between sources."""
    sources = {
        index: (
            f"# Heading {index}\n\n"
            f"Unique marker {index} with a [link](https://example.com/{index}).\n"
        )
        for index in range(8)
    }
    expected = {
        index: MarkdownItParser().parse(source) for index, source in sources.items()
    }

    def worker(index: int) -> None:
        adapter = MarkdownItParser()
        for _ in range(20):
            assert adapter.parse(sources[index]) == expected[index]

    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = [executor.submit(worker, index) for index in sources]
        for future in futures:
            future.result()
