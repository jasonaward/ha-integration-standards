"""The check's small Markdown reader agrees with GitHub's own parser."""

import random
import re
from html.parser import HTMLParser

import check_standard
import cmarkgfm
import pytest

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
]


class _Page(HTMLParser):
    """Top-level headings, and list items with their own text, from GitHub's HTML."""

    def __init__(self, text: str) -> None:
        super().__init__()
        self.found: list[list] = []
        self.items: list[int] = []
        self.heading: int | None = None
        self.code = False
        self.feed(cmarkgfm.github_flavored_markdown_to_html(text))

    def handle_starttag(self, tag, attrs):
        if tag == "li":
            self.items.append(len(self.found))
            self.found.append([0, ""])
        elif re.fullmatch("h[1-6]", tag) and not self.items:
            self.heading = len(self.found)
            self.found.append([int(tag[1]), ""])
        elif tag == "pre":
            self.code = True
        elif self.items:
            self.found[self.items[-1]][1] += " " * (tag == "p")

    def handle_endtag(self, tag):
        if tag == "li":
            self.items.pop()
        elif re.fullmatch("h[1-6]", tag):
            self.heading = None
        elif tag == "pre":
            self.code = False

    def handle_data(self, data):
        place = self.items[-1] if self.items else self.heading
        if place is not None and not self.code:
            self.found[place][1] += data


def expected(text: str) -> list[tuple[int, str]]:
    return [(k, " ".join(re.sub(r"[*_`~]", "", t).split())) for k, t in _Page(text).found]


def read(text: str) -> list[tuple[int, str]]:
    return [(block.level, block.text) for block in check_standard._blocks(text)]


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
        assert read(text) == expected(text), text
