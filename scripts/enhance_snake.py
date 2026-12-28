#!/usr/bin/env python3
"""Add restrained circuit traces and a soft comet glow to Platane/snk SVGs.

The contribution cells remain untouched. The decorative traces are drawn in the
existing margins behind the grid, so the calendar stays legible and responsive.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from xml.etree import ElementTree

VIEWBOX_RE = re.compile(
    r'<svg\b[^>]*\bviewBox="\s*([-\d.]+)[ ,]+([-\d.]+)[ ,]+'
    r'([-\d.]+)[ ,]+([-\d.]+)"'
)
CELL_RE = re.compile(
    r'<rect\s+class="c(?:\s+[^"]*)?"\s+x="([-\d.]+)"\s+y="([-\d.]+)"'
)
CELL_SIZE_RE = re.compile(
    r'\.c\{[^}]*?width:([-\d.]+)px;height:([-\d.]+)px'
)


def number(value: float) -> str:
    """Format compact SVG coordinates without unnecessary trailing zeroes."""
    return f"{value:.2f}".rstrip("0").rstrip(".")


def circuit_layer(svg: str, dark: bool) -> str:
    viewbox_match = VIEWBOX_RE.search(svg)
    cell_matches = list(CELL_RE.finditer(svg))
    cell_size_match = CELL_SIZE_RE.search(svg)
    if not viewbox_match or not cell_matches or not cell_size_match:
        raise ValueError("Could not determine the contribution-grid SVG geometry")

    view_x, view_y, view_width, view_height = map(float, viewbox_match.groups())
    cell_width, cell_height = map(float, cell_size_match.groups())
    cell_xs = [float(match.group(1)) for match in cell_matches]
    cell_ys = [float(match.group(2)) for match in cell_matches]
    grid_left = min(cell_xs)
    grid_top = min(cell_ys)
    grid_right = max(cell_xs) + cell_width
    grid_bottom = max(cell_ys) + cell_height

    top_gap = grid_top - view_y
    bottom_gap = view_y + view_height - grid_bottom
    left_gap = grid_left - view_x
    right_gap = view_x + view_width - grid_right
    # Stay out of the calendar cells if a future generator changes its layout.
    if min(top_gap, bottom_gap, left_gap, right_gap) < 10:
        raise ValueError("Not enough SVG margin for the circuit accents")

    right_edge = view_x + view_width
    stroke = "#6366f1" if dark else "#4f46e5"
    opacity = "0.24" if dark else "0.18"

    top_a = view_y + top_gap * 0.34
    top_b = view_y + top_gap * 0.68
    top_c = view_y + top_gap * 0.12
    bottom_a = grid_bottom + bottom_gap * 0.38
    bottom_b = grid_bottom + bottom_gap * 0.73
    bottom_c = grid_bottom + bottom_gap * 0.88

    def x(fraction: float) -> float:
        return view_x + view_width * fraction

    paths = [
        f"M {number(view_x + 5)} {number(top_a)} H {number(x(0.06))} "
        f"L {number(x(0.07))} {number(top_c)} H {number(x(0.14))}",
        f"M {number(x(0.19))} {number(top_b)} H {number(x(0.25))} "
        f"L {number(x(0.26))} {number(top_a)} H {number(x(0.33))}",
        f"M {number(x(0.40))} {number(top_a)} H {number(x(0.47))} "
        f"L {number(x(0.48))} {number(top_c)} H {number(x(0.56))}",
        f"M {number(x(0.63))} {number(top_b)} H {number(x(0.70))} "
        f"L {number(x(0.71))} {number(top_a)} H {number(x(0.79))}",
        f"M {number(x(0.85))} {number(top_c)} H {number(right_edge - 28)} "
        f"L {number(right_edge - 7)} {number(top_a)} V {number(top_b)}",
        f"M {number(view_x + 5)} {number(bottom_a)} H {number(x(0.05))} "
        f"L {number(x(0.06))} {number(bottom_b)} H {number(x(0.13))}",
        f"M {number(x(0.20))} {number(bottom_c)} H {number(x(0.28))} "
        f"L {number(x(0.29))} {number(bottom_a)} H {number(x(0.35))}",
        f"M {number(x(0.42))} {number(bottom_a)} H {number(x(0.49))} "
        f"L {number(x(0.50))} {number(bottom_c)} H {number(x(0.58))}",
        f"M {number(x(0.65))} {number(bottom_b)} H {number(x(0.72))} "
        f"L {number(x(0.73))} {number(bottom_a)} H {number(x(0.81))}",
        f"M {number(x(0.88))} {number(bottom_c)} H {number(right_edge - 27)} "
        f"L {number(right_edge - 7)} {number(bottom_a)}",
    ]

    # Small side branches fit within the narrow left/right gutters.
    side_y = grid_top + (grid_bottom - grid_top) * 0.36
    side_y2 = grid_top + (grid_bottom - grid_top) * 0.60
    paths.extend(
        [
            f"M {number(view_x + 5)} {number(side_y)} V {number(side_y2)} "
            f"H {number(view_x + left_gap * 0.75)} V {number(side_y2 + cell_height * 0.7)}",
            f"M {number(right_edge - 5)} {number(side_y)} V {number(side_y2)} "
            f"H {number(right_edge - right_gap * 0.75)} V {number(side_y2 + cell_height * 0.7)}",
        ]
    )

    nodes = [
        (x(0.06), top_a),
        (x(0.14), top_c),
        (x(0.25), top_b),
        (x(0.33), top_a),
        (x(0.47), top_a),
        (x(0.56), top_c),
        (x(0.70), top_b),
        (x(0.79), top_a),
        (x(0.05), bottom_a),
        (x(0.13), bottom_b),
        (x(0.28), bottom_c),
        (x(0.35), bottom_a),
        (x(0.49), bottom_a),
        (x(0.58), bottom_c),
        (x(0.72), bottom_b),
        (x(0.81), bottom_a),
    ]

    path_markup = "\n".join(f'<path d="{path}"/>' for path in paths)
    node_markup = "\n".join(
        f'<circle cx="{number(cx)}" cy="{number(cy)}" r="1.45" '
        f'fill="{stroke}" stroke="none"/>'
        for cx, cy in nodes
    )
    return (
        f'<g id="circuit-traces" fill="none" stroke="{stroke}" '
        f'stroke-width="1" stroke-linecap="round" stroke-linejoin="round" '
        f'opacity="{opacity}" aria-hidden="true">\n'
        f'{path_markup}\n'
        f'<g opacity="0.9">\n{node_markup}\n</g>\n'
        f'</g>\n'
    )


def enhance(path: Path) -> None:
    svg = path.read_text(encoding="utf-8")
    if 'id="circuit-traces"' in svg:
        return  # Idempotent when testing a generated file more than once.

    dark = "dark" in path.stem.lower()
    trace_markup = circuit_layer(svg, dark)
    style_end = "</style>"
    if style_end not in svg:
        raise ValueError(f"No embedded SVG style block found in {path}")

    glow = "\n/* Indigo Circuit Comet */ .s{filter:drop-shadow(0 0 1.6px var(--cs))}\n"
    svg = svg.replace(style_end, f"{glow}{style_end}{trace_markup}", 1)
    # Parse before writing so a malformed SVG cannot be published.
    ElementTree.fromstring(svg)
    path.write_text(svg, encoding="utf-8")
    print(f"Enhanced {path}")


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: enhance_snake.py <snake.svg> [<snake.svg> ...]", file=sys.stderr)
        return 2
    try:
        for argument in sys.argv[1:]:
            enhance(Path(argument))
    except (OSError, ValueError, ElementTree.ParseError) as error:
        print(f"Snake enhancement failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
