"""The check's small Markdown reader agrees with GitHub's own parser."""

import random
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

import cmarkgfm
import pytest
from cmarkgfm.cmark import Options

sys.path.insert(0, str(Path(__file__).parents[1] / "check"))
import check_standard  # noqa: E402

LINES = [
    "",
    "",
    "- 6.7.2: Keep.",
    "- **6.6.1:** Remove. Done.",
    "* `6.7.2`: _Keep_. Text &amp; more",
    "+ [6.7.2](STANDARD.md): Change",
    "-  two spaces",
    "-      code",
    "-",
    "- - nested",
    "- 1. nested",
    "1. one",
    "2. two",
    "2) two",
    "plain text",
    "No second reviewer yet.",
    "**2027 migration**",
    "## 0.9.0",
    "## [0.9.0](notes.md) ##",
    "## 0\\.9.0",
    "##",
    "##no space",
    "- ## 0.9.0",
    "# Changelog",
    "### Notes",
    "```",
    "```html",
    "````",
    "~~~",
    "- ```",
    "---",
    "***",
    "- - -",
    "===",
    "\ttabbed",
    "-\ttabbed",
    "> quoted text",
    ">",
    "> ## quoted heading",
    "| a | b |\n| - | - |\n| c | d |",
    "| not a table |",
    "<details>",
    "</details>",
    "<br>",
    "<summary>More</summary>",
    "text <br> text",
    "<!-- comment -->",
    "<!-- open",
    "closed -->",
    "text <!-- inline --> text",
    "a `<!--` in code",
    "`<domain>` and a <b",
    "Keep. <https://example.com/1>",
    "[v]: https://example.com",
    "- 2026.12: text",
]


class _Page(HTMLParser):
    """Top-level headings, and list items with their own text, from GitHub's HTML."""

    def __init__(self, text: str) -> None:
        super().__init__()
        self.found: list[list] = []
        self.items: list[int] = []
        self.heading: int | None = None
        self.code = False
        self.quotes = 0
        html = cmarkgfm.github_flavored_markdown_to_html(text, Options.CMARK_OPT_UNSAFE)
        # What a comment hides after its own block is up to the browser.
        self.unclear = "<!--" in re.sub(r"(?s)<!--(?:(?!</|-->).)*-->", "", html)
        if not self.unclear:
            self.feed(html)

    def handle_starttag(self, tag, attrs):
        if tag == "li":
            self.items.append(len(self.found))
            self.found.append([0, ""])
        elif re.fullmatch("h[1-6]", tag) and not self.items and not self.quotes:
            self.heading = len(self.found)
            self.found.append([int(tag[1]), ""])
        elif tag == "pre":
            self.code = True
        elif tag == "blockquote":
            self.quotes += 1

    def handle_endtag(self, tag):
        if tag == "li":
            self.items.pop()
        elif re.fullmatch("h[1-6]", tag):
            self.heading = None
        elif tag == "pre":
            self.code = False
        elif tag == "blockquote":
            self.quotes -= 1

    def handle_data(self, data):
        place = self.items[-1] if self.items else self.heading
        if place is not None and not self.code:
            self.found[place][1] += data


def _plain(text: str) -> str:
    """Text without spaces, table borders and any formatting shown as it's written."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return re.sub(r"[\[\]*_`~|:\s-]", "", text)


def _shown(blocks) -> list[tuple[int, str]]:
    """Blocks to compare, without the headings that have no text."""
    plain = [(kind, _plain(text)) for kind, text in blocks]
    return [(kind, text) for kind, text in plain if text or not kind]


def expected(text: str) -> list[tuple[int, str]] | None:
    page = _Page(text)
    return None if page.unclear else _shown(page.found)


def read(text: str) -> list[tuple[int, str]]:
    return _shown((block.level, block.text) for block in check_standard.Markdown(text).blocks)


def document(rng: random.Random, most: int) -> str:
    indents = [0, 0, 0, 1, 2, 2, 3, 4, 5, 6]
    return "".join(
        " " * rng.choice(indents) + rng.choice(LINES) + "\n" for _ in range(rng.randint(1, most))
    )


@pytest.mark.parametrize("seed", range(10))
def test_the_reader_agrees_with_github(seed):
    rng = random.Random(seed)  # noqa: S311
    for _ in range(1000):
        text = document(rng, 7)
        page = expected(text)
        assert page is None or read(text) == page, text


def test_an_indented_line_ends_a_table():
    text = "| a | b |\n| - | - |\n    code\nTitle\n---\n"
    assert read(text) == expected(text) == [(2, "Title")]
