"""Transparent normalization and source-preserving text passages."""
from __future__ import annotations

from html import unescape
from html.parser import HTMLParser
import re
import xml.etree.ElementTree as ET

STOPWORDS = frozenset("""a an and are as at be been being but by can could did do does
for from had has have how i if in into is it its may me my of on or our shall should
so than that the their them there these they this those to us was we were what when
where which who why will with would you your about find show tell please any some
also such under through over between each both all more most other new latest
document documents policy policies federal register information related relevant
""".split())


def tokenize(text: str) -> list[str]:
    return [word for word in re.findall(r"[a-z0-9]+", str(text).lower()) if word not in STOPWORDS]


def normalize_space(text: str) -> str:
    return re.sub(r"\s+", " ", unescape(text)).strip()


class PlainHTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self.hidden = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.hidden += 1
        if tag in {"p", "div", "br", "li", "h1", "h2", "h3", "h4"}:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in {"script", "style"} and self.hidden:
            self.hidden -= 1
        if tag in {"p", "div", "li"}:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def html_text(raw: str) -> str:
    parser = PlainHTML()
    parser.feed(raw)
    return "\n".join(normalize_space(line) for line in "".join(parser.parts).splitlines() if normalize_space(line))


def xml_text(raw: bytes) -> str:
    # ElementTree does not fetch external entities; also reject declarations explicitly.
    if b"<!ENTITY" in raw.upper() or b"<!DOCTYPE" in raw.upper():
        raise ValueError("XML declarations with entities/DOCTYPE are not accepted")
    root = ET.fromstring(raw)
    blocks = []
    for node in root.iter():
        tag = node.tag.rsplit("}", 1)[-1]
        if tag in {"P", "FP", "HD", "SUBJECT", "AGENCY", "SUBAGY", "SIGNER", "SIGJOB"}:
            value = normalize_space("".join(node.itertext()))
            if value and (not blocks or blocks[-1] != value):
                blocks.append(value)
    if not blocks:
        blocks = [normalize_space(" ".join(root.itertext()))]
    return "\n".join(blocks)


def make_passages(document_number: str, text: str, max_chars: int = 160_000) -> tuple[list[dict], bool]:
    truncated = len(text) > max_chars
    text = text[:max_chars]
    pieces = []
    for paragraph in text.splitlines():
        paragraph = normalize_space(paragraph)
        if len(paragraph) < 25:
            continue
        while len(paragraph) > 1400:
            stop = paragraph.rfind(" ", 800, 1400)
            if stop < 0:
                stop = 1400
            pieces.append(paragraph[:stop])
            paragraph = paragraph[stop:].lstrip()
        if paragraph:
            pieces.append(paragraph)
    return [{"passage_id": f"{document_number}:p{i+1:04d}", "text": value}
            for i, value in enumerate(pieces)], truncated


def retrieval_text(document: dict) -> str:
    # Frozen weighting: title x3, abstract x2, source paragraphs x1.
    title = document.get("title", "")
    abstract = document.get("abstract", "") or ""
    body = " ".join(p.get("text", "") for p in document.get("passages", []))
    return " ".join([title] * 3 + [abstract] * 2 + [body])

