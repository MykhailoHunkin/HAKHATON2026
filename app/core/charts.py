"""Server-side SVG charts, so the dashboards need no chart library from a CDN."""

from __future__ import annotations

import math
from html import escape

from markupsafe import Markup

ACCENT = "#22c55e"
TRACK = "#26262b"
MUTED = "#9a9aa3"
PALETTE = ("#22c55e", "#3b82f6", "#a855f7", "#f59e0b", "#ef4444", "#06b6d4", "#ec4899", "#eab308")


def ring(pct: float, size: int = 120, stroke: int = 12, label: str | None = None, color: str = ACCENT) -> Markup:
    pct = max(0.0, min(100.0, float(pct)))
    r = (size - stroke) / 2
    c = 2 * math.pi * r
    dash = c * pct / 100
    text = escape(label if label is not None else f"{round(pct)}%")
    return Markup(
        f'<svg class="chart ring" viewBox="0 0 {size} {size}" width="{size}" height="{size}" role="img" aria-label="{text}">'
        f'<circle cx="{size / 2}" cy="{size / 2}" r="{r}" fill="none" stroke="{TRACK}" stroke-width="{stroke}"/>'
        f'<circle cx="{size / 2}" cy="{size / 2}" r="{r}" fill="none" stroke="{color}" stroke-width="{stroke}" '
        f'stroke-linecap="round" stroke-dasharray="{dash:.2f} {c:.2f}" transform="rotate(-90 {size / 2} {size / 2})"/>'
        f'<text x="50%" y="50%" dominant-baseline="central" text-anchor="middle" fill="#ededf0" '
        f'font-size="{size // 6}" font-weight="700">{text}</text></svg>'
    )


def bars(values: list[float], labels: list[str] | None = None, width: int = 560, height: int = 120,
         color: str = ACCENT) -> Markup:
    n = max(1, len(values))
    top = max([*values, 1])
    gap = 3
    bw = (width - gap * (n - 1)) / n
    parts = []
    for i, v in enumerate(values):
        h = (height - 18) * (v / top)
        x = i * (bw + gap)
        tip = escape(f"{labels[i]}: {v:g}" if labels else f"{v:g}")
        parts.append(
            f'<rect x="{x:.1f}" y="{height - 16 - h:.1f}" width="{bw:.1f}" height="{max(h, 1.5):.1f}" '
            f'rx="2" fill="{color if v else TRACK}"><title>{tip}</title></rect>'
        )
    if labels:
        for i in (0, n - 1):
            anchor = "start" if i == 0 else "end"
            x = 0 if i == 0 else width
            parts.append(f'<text x="{x}" y="{height - 2}" fill="{MUTED}" font-size="10" text-anchor="{anchor}">{escape(labels[i])}</text>')
    return Markup(
        f'<svg class="chart" viewBox="0 0 {width} {height}" preserveAspectRatio="none" role="img">{"".join(parts)}</svg>'
    )


def line(values: list[float], labels: list[str] | None = None, width: int = 560, height: int = 140,
         color: str = ACCENT, max_value: float = 100) -> Markup:
    n = len(values)
    if n < 2:
        return Markup('<p class="muted">Not enough data yet.</p>')
    step = width / (n - 1)
    pts = [(i * step, (height - 20) * (1 - v / max_value) + 4) for i, v in enumerate(values)]
    path = " ".join(f"{'M' if i == 0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(pts))
    area = f"{path} L{width},{height - 16} L0,{height - 16} Z"
    dots = "".join(
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.5" fill="{color}"><title>{escape((labels or [""] * n)[i])}: {values[i]:g}</title></circle>'
        for i, (x, y) in enumerate(pts)
    )
    axis = ""
    if labels:
        axis = (
            f'<text x="0" y="{height - 2}" fill="{MUTED}" font-size="10">{escape(labels[0])}</text>'
            f'<text x="{width}" y="{height - 2}" fill="{MUTED}" font-size="10" text-anchor="end">{escape(labels[-1])}</text>'
        )
    return Markup(
        f'<svg class="chart" viewBox="0 0 {width} {height}" preserveAspectRatio="none" role="img">'
        f'<path d="{area}" fill="{color}" opacity="0.12"/><path d="{path}" fill="none" stroke="{color}" stroke-width="2"/>'
        f"{dots}{axis}</svg>"
    )


def hbars(items: list[tuple[str, float]], color: str | None = None) -> Markup:
    if not items:
        return Markup('<p class="muted">No data yet.</p>')
    top = max(v for _, v in items) or 1
    rows = []
    for i, (label, v) in enumerate(items):
        fill = color or PALETTE[i % len(PALETTE)]
        rows.append(
            f'<div class="hbar"><span class="hbar-label">{escape(str(label))}</span>'
            f'<span class="hbar-track"><span class="hbar-fill" style="width:{100 * v / top:.0f}%;background:{fill}"></span></span>'
            f'<span class="hbar-value">{v:g}</span></div>'
        )
    return Markup("".join(rows))
