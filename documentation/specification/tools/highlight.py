"""Renders code blocks to HTML with restrained syntax colouring."""

from __future__ import annotations

import html
import re

from hurosparse import ALIASES, FIXED_TYPES, KEYWORDS, SIZED_TYPE

LABELS = {
    "huros": "Huros",
    "huros-fragment": "Huros",
    "huros-reject": "Huros, rejected by the compiler",
    "huros-reject-fragment": "Huros, rejected by the compiler",
    "huros-invalid": "Not valid Huros",
    "output": "Output",
    "diagnostic": "Compiler diagnostic",
    "toml": "Manifest",
    "lock": "Lockfile",
    "console": "Command line",
    "ebnf": "Grammar",
    "text": "",
    "tree": "Directory tree",
    "matrix": "Target matrix",
}

WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
NUMBER = re.compile(r"0x[0-9A-Fa-f_.p+-]+|0o[0-7_]+|0b[01_]+|[0-9][0-9_]*(?:\.[0-9_]+)?(?:[eE][+-]?[0-9]+)?")


def span(css: str, text: str) -> str:
    return f'<span class="{css}">{html.escape(text)}</span>'


def word_class(word: str) -> str | None:
    if word in KEYWORDS or (word in ALIASES and ALIASES[word] not in FIXED_TYPES):
        return "kw"
    if word in FIXED_TYPES or SIZED_TYPE.match(word) or (word in ALIASES and ALIASES[word] in FIXED_TYPES):
        return "ty"
    return None


def highlight_string(text: str, start: int) -> tuple[str, int]:
    """Consumes a string literal starting at text[start] == '"'; returns html and end index."""
    index = start + 1
    depth = 0
    while index < len(text):
        char = text[index]
        if char == "\\":
            index += 2
            continue
        if char == "{":
            depth += 1
        elif char == "}":
            depth = max(depth - 1, 0)
        elif char == '"' and depth == 0:
            index += 1
            break
        index += 1
    return span("st", text[start:index]), index


def highlight_huros_line(line: str) -> tuple[str, bool]:
    """Returns the highlighted line and whether it opens a multi-line comment or documentation block."""
    output = []
    index = 0
    stripped = line.strip()
    if stripped in ("comment", "documentation"):
        css = "cm" if stripped == "comment" else "dc"
        return html.escape(line[: len(line) - len(line.lstrip())]) + span(css, stripped), True
    while index < len(line):
        char = line[index]
        if char == '"':
            rendered, index = highlight_string(line, index)
            output.append(rendered)
            continue
        if char.isalpha() or char == "_":
            match = WORD.match(line, index)
            word = match.group(0)
            if word == "comment":
                output.append(span("cm", line[index:]))
                return "".join(output), False
            if word == "documentation":
                output.append(span("dc", line[index:]))
                return "".join(output), False
            css = word_class(word)
            output.append(span(css, word) if css else html.escape(word))
            index = match.end()
            continue
        if char.isdigit():
            match = NUMBER.match(line, index)
            output.append(span("nu", match.group(0)))
            index = match.end()
            continue
        output.append(html.escape(char))
        index += 1
    return "".join(output), False


def highlight_huros(code: str) -> str:
    lines = code.split("\n")
    rendered = []
    block_indent = None
    block_css = "cm"
    for line in lines:
        indent = len(line) - len(line.lstrip(" "))
        if block_indent is not None:
            if not line.strip() or indent > block_indent:
                rendered.append(span(block_css, line))
                continue
            block_indent = None
        text, opens = highlight_huros_line(line)
        if opens:
            block_indent = indent
            block_css = "cm" if line.strip() == "comment" else "dc"
        rendered.append(text)
    return "\n".join(rendered)


def highlight_toml(code: str) -> str:
    rendered = []
    for line in code.split("\n"):
        position = line.find("#")
        if position >= 0 and line[:position].count('"') % 2 == 0:
            rendered.append(html.escape(line[:position]) + span("cm", line[position:]))
        else:
            rendered.append(html.escape(line))
    return "\n".join(rendered)


def render_block(language: str, code: str) -> str:
    if language.startswith("huros"):
        body = highlight_huros(code)
    elif language in ("toml", "lock"):
        body = highlight_toml(code)
    else:
        body = html.escape(code)
    label = LABELS.get(language, "")
    css = "reject" if "reject" in language or language == "huros-invalid" else language
    caption = f'<div class="code-label">{html.escape(label)}</div>' if label else ""
    return f'<div class="code-block code-{css}">{caption}<pre>{body}</pre></div>'
