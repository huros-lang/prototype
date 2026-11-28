"""Draws the specification's diagrams as inline SVG with a restrained palette."""

from __future__ import annotations

import html

from generators import raw

INK = "#1b1f24"
MUTED = "#5b6570"
LINE = "#8ea2b3"
FIELD = "#dbe6ee"
FIELD_ALT = "#e8eef3"
PADDING = "#f3f4f6"
ACCENT = "#2b5a78"
FONT = "Inter, sans-serif"
MONO = "JetBrains Mono, monospace"


def text(x: float, y: float, content: str, size: float = 9, anchor: str = "start", color: str = INK, font: str = FONT, weight: int = 400) -> str:
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-family="{font}" font-size="{size}" font-weight="{weight}" '
        f'fill="{color}" text-anchor="{anchor}">{html.escape(content)}</text>'
    )


def rect(x: float, y: float, width: float, height: float, fill: str, stroke: str = LINE, dashed: bool = False, radius: float = 0) -> str:
    dash = ' stroke-dasharray="3 2"' if dashed else ""
    return (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{height:.1f}" rx="{radius}" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="0.8"{dash}/>'
    )


def figure(svg_body: str, width: float, height: float, caption: str) -> str:
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:.0f} {height:.0f}" '
        f'width="{width * 0.75:.0f}pt" height="{height * 0.75:.0f}pt">{svg_body}</svg>'
    )
    return raw(f"<figure>{svg}<figcaption>{html.escape(caption)}</figcaption></figure>")


# Memory layout figures


def byte_row(y: float, label: str, total: int, fields: list[tuple[int, int, str]], cell: float, left: float) -> str:
    parts = [text(left - 8, y + 15, label, 8.5, "end", MUTED)]
    covered = [False] * total
    for index, (offset, size, name) in enumerate(fields):
        fill = FIELD if index % 2 == 0 else FIELD_ALT
        parts.append(rect(left + offset * cell, y, size * cell, 22, fill))
        parts.append(text(left + (offset + size / 2) * cell, y + 14.5, name, 7.6, "middle", INK, MONO))
        for byte in range(offset, offset + size):
            covered[byte] = True
    start = None
    for byte in range(total + 1):
        free = byte < total and not covered[byte]
        if free and start is None:
            start = byte
        if not free and start is not None:
            parts.append(rect(left + start * cell, y, (byte - start) * cell, 22, PADDING, LINE, dashed=True))
            if byte - start >= 2:
                parts.append(text(left + (start + (byte - start) / 2) * cell, y + 14.5, "padding", 7, "middle", MUTED))
            start = None
    parts.append(text(left + total * cell + 6, y + 15, f"size {total}", 8, "start", MUTED))
    return "".join(parts)


def offset_scale(y: float, count: int, cell: float, left: float) -> str:
    parts = []
    for byte in range(0, count + 1, 4):
        parts.append(text(left + byte * cell, y, str(byte), 7, "middle", MUTED))
        parts.append(f'<line x1="{left + byte * cell:.1f}" y1="{y + 3:.1f}" x2="{left + byte * cell:.1f}" y2="{y + 7:.1f}" stroke="{LINE}" stroke-width="0.8"/>')
    return "".join(parts)


def layout_figures(data: dict) -> str:
    cell = 17.0
    left = 118.0
    rows = [
        ("huros", 16, [(0, 8, "length"), (8, 2, "port"), (10, 1, "t")]),
        ("system", 24, [(0, 1, "t"), (8, 8, "length"), (16, 2, "port")]),
        ("packed", 11, [(0, 1, "t"), (1, 8, "length"), (9, 2, "port")]),
    ]
    body = [text(10, 16, "structure Packet with unsignedinteger8 tag (t), unsignedinteger64 length, unsignedinteger16 port; 64-bit target", 8.6, "start", INK, FONT, 600)]
    body.append(offset_scale(36, 24, cell, left))
    for index, (label, total, fields) in enumerate(rows):
        body.append(byte_row(46 + index * 32, f"layout {label}", total, fields, cell, left))
    first = figure("".join(body), 560, 150, "The same three fields under the huros, system and packed layouts. Offsets are in bytes.")

    bit_cell = 31.0
    bits = [(0, 1, "enable"), (1, 3, "mode"), (4, 4, "reserved"), (8, 8, "divider")]
    parts = [text(10, 16, "structure Control with pragma layout bits: boolean enable, unsignedinteger3 mode,", 8.4, "start", INK, FONT, 600)]
    parts.append(text(10, 28, "unsignedinteger4 reserved, unsignedinteger8 divider", 8.4, "start", INK, FONT, 600))
    for bit in range(16):
        x = 40 + (15 - bit) * bit_cell
        parts.append(text(x + bit_cell / 2, 40, str(bit), 7, "middle", MUTED))
    for index, (start, width, name) in enumerate(bits):
        x = 40 + (16 - start - width) * bit_cell
        parts.append(rect(x, 46, width * bit_cell, 24, FIELD if index % 2 == 0 else FIELD_ALT))
        parts.append(text(x + width * bit_cell / 2, 62, name, 7.0, "middle", INK, MONO))
    parts.append(text(40, 88, "Bit 0 is the least significant bit of the 16-bit integer that holds the structure, stored in the target's byte order.", 7.8, "start", MUTED))
    second = figure("".join(parts), 560, 100, "A hardware register described with the bits layout.")

    view_parts = [text(10, 16, "Two addresses on a 64-bit target", 8.6, "start", INK, FONT, 600)]
    view_parts.append(offset_scale(36, 16, cell, left))
    view_parts.append(byte_row(46, "string, view", 16, [(0, 8, "address"), (8, 8, "length")], cell, left))
    view_parts.append(byte_row(78, "optional of view", 16, [(0, 8, "address, 0 = none"), (8, 8, "length")], cell, left))
    view_parts.append(byte_row(110, "enumeration Shape", 24, [(0, 1, "d"), (8, 8, "radius or width"), (16, 8, "height")], cell, left))
    third = figure("".join(view_parts), 560, 146, "Views, the guaranteed optional representation, and an enumeration with discriminant d and payload.")
    return first + second + third


# Compilation pipeline


def boxes_column(entries: list[tuple[str, str]], x: float, y: float, width: float, height: float, gap: float) -> tuple[str, list[float]]:
    parts = []
    centres = []
    for index, (title, detail) in enumerate(entries):
        top = y + index * (height + gap)
        parts.append(rect(x, top, width, height, FIELD if index % 2 == 0 else FIELD_ALT, LINE, radius=3))
        parts.append(text(x + 8, top + 14, title, 8.6, "start", INK, FONT, 600))
        parts.append(text(x + 8, top + 27, detail, 7.6, "start", MUTED))
        centres.append(top)
        if index:
            arrow_top = top - gap
            parts.append(f'<line x1="{x + width / 2:.1f}" y1="{arrow_top:.1f}" x2="{x + width / 2:.1f}" y2="{top - 2:.1f}" stroke="{ACCENT}" stroke-width="1"/>')
            parts.append(f'<path d="M {x + width / 2 - 3.5:.1f} {top - 6:.1f} L {x + width / 2:.1f} {top - 1:.1f} L {x + width / 2 + 3.5:.1f} {top - 6:.1f}" fill="none" stroke="{ACCENT}" stroke-width="1"/>')
    return "".join(parts), centres


def pipeline_diagram(data: dict) -> str:
    stages = [
        ("Lexer and layout", "tokens, INDENT and DEDENT, comments removed"),
        ("Parser", "syntax tree per module"),
        ("Resolver", "imports, names, pragmas, configuration conditions"),
        ("Type checker", "inference, interfaces, conversions, checked tree"),
        ("Flow IR builder", "control-flow graph of places and loans"),
        ("Flow checks", "initialization, moves, loans, anchors, regions, facts"),
        ("Specializer", "one copy of each generic per type arguments"),
        ("LLVM IR emitter", "debug info, ABI lowering, residual checks"),
        ("LLVM optimizer", "per profile; thin or full link-time optimization"),
        ("Code generator", "object files for the target"),
        ("Linker", "LLD, or the platform linker for Apple targets"),
    ]
    column, centres = boxes_column(stages, 20, 20, 330, 34, 10)
    side = [
        (centres[2], "interface files read"),
        (centres[3], "interface files written"),
        (centres[5], "diagnostics, check and audit reports"),
        (centres[7], "DWARF or CodeView"),
        (centres[10], "executable, library, or object"),
    ]
    extras = []
    for top, label in side:
        extras.append(f'<line x1="352" y1="{top + 17:.1f}" x2="392" y2="{top + 17:.1f}" stroke="{LINE}" stroke-width="0.8" stroke-dasharray="3 2"/>')
        extras.append(text(398, top + 20, label, 7.8, "start", MUTED))
    height = 20 + len(stages) * 44 + 4
    return figure(column + "".join(extras), 560, height, "The compilation pipeline. Solid arrows carry the program; dashed lines show outputs and inputs.")


# Library layering


def layering_diagram(data: dict) -> str:
    layers = []
    for module in data["stdlib"]["modules"]:
        layers.append((module["layer"], module["name"]))
    order = ["core", "freestanding", "hosted"]
    titles = {
        "core": "core: always present, no operating system, no allocation",
        "freestanding": "freestanding: needs only memory and the processor",
        "hosted": "hosted: needs an operating system",
    }
    parts = []
    y = 20
    for layer in reversed(order):
        names = [name for kind, name in layers if kind == layer]
        rows = (len(names) + 6) // 7
        height = 30 + rows * 22
        parts.append(rect(20, y, 520, height, FIELD_ALT if layer != "freestanding" else FIELD, LINE, radius=3))
        parts.append(text(30, y + 15, titles[layer], 8.4, "start", INK, FONT, 600))
        for index, name in enumerate(names):
            column = index % 7
            row = index // 7
            x = 30 + column * 72
            top = y + 24 + row * 22
            parts.append(rect(x, top, 66, 17, "#ffffff", LINE, radius=2))
            parts.append(text(x + 33, top + 12, name, 7.6, "middle", INK, MONO))
        y += height + 12
    parts.append(text(20, y + 6, "A module may depend only on modules in its own layer or a layer drawn below it.", 7.8, "start", MUTED))
    return figure("".join(parts), 560, y + 16, "Layers of the standard library and the modules in each.")


# Result region


def region_diagram(data: dict) -> str:
    snapshots = [
        ("1. before the call", [], "top = mark of the statement"),
        ("2. x returns", [("Hello huros", 11)], "the result stays above the mark"),
        ("3. print has run", [("Hello huros", 11)], "still live: the statement has not ended"),
        ("4. statement ends", [], "top reset to the mark"),
    ]
    parts = [text(10, 16, "print(x(\"huros\")) as seen by the result region of the calling thread", 8.6, "start", INK, FONT, 600)]
    for index, (title, cells, note) in enumerate(snapshots):
        x = 20 + index * 134
        parts.append(text(x, 40, title, 8, "start", INK, FONT, 600))
        parts.append(rect(x, 50, 110, 120, "#ffffff", LINE))
        parts.append(f'<line x1="{x - 4}" y1="150" x2="{x + 114}" y2="150" stroke="{ACCENT}" stroke-width="1.2"/>')
        parts.append(text(x + 112, 162, "mark", 7, "end", ACCENT))
        if cells:
            parts.append(rect(x + 8, 122, 94, 26, FIELD))
            parts.append(text(x + 55, 139, cells[0][0], 7.6, "middle", INK, MONO))
        parts.append(text(x, 184, note, 7.2, "start", MUTED))
    return figure("".join(parts), 560, 196, "A fresh string lives in the caller's result region until the end of the calling statement.")


PRODUCERS = {
    "layout-figures": layout_figures,
    "pipeline-diagram": pipeline_diagram,
    "layering-diagram": layering_diagram,
    "region-diagram": region_diagram,
}
