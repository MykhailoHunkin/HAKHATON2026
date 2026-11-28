"""Tiny safe Markdown subset for tutor messages: everything is escaped first, then formatted."""

from __future__ import annotations

import re
from html import escape

from markupsafe import Markup

_FENCE = re.compile(r"```([a-zA-Z0-9_+-]*)\n(.*?)```", re.DOTALL)
_INLINE_CODE = re.compile(r"`([^`\n]+)`")
_BOLD = re.compile(r"\*\*(.+?)\*\*")
_ITALIC = re.compile(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])")
_LINK = re.compile(r"\[([^\]]+)\]\((https?://[^\s)]+)\)")


def _inline(text: str) -> str:
    codes: list[str] = []

    def stash(match: re.Match) -> str:
        codes.append(f"<code>{match.group(1)}</code>")
        return f"\x00{len(codes) - 1}\x00"

    text = _INLINE_CODE.sub(stash, text)
    text = _BOLD.sub(r"<strong>\1</strong>", text)
    text = _ITALIC.sub(r"<em>\1</em>", text)
    text = _LINK.sub(r'<a href="\2" target="_blank" rel="noopener">\1</a>', text)
    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], text)


def _blocks(text: str) -> str:
    out: list[str] = []
    list_kind: str | None = None
    para: list[str] = []

    def flush_para() -> None:
        if para:
            out.append(f"<p>{'<br>'.join(_inline(p) for p in para)}</p>")
            para.clear()

    def close_list() -> None:
        nonlocal list_kind
        if list_kind:
            out.append(f"</{list_kind}>")
            list_kind = None

    for raw in text.split("\n"):
        line = raw.rstrip()
        bullet = re.match(r"^\s*[-*]\s+(.*)$", line)
        number = re.match(r"^\s*\d+[.)]\s+(.*)$", line)
        heading = re.match(r"^(#{1,4})\s+(.*)$", line)
        if bullet or number:
            flush_para()
            kind = "ul" if bullet else "ol"
            if list_kind != kind:
                close_list()
                out.append(f"<{kind}>")
                list_kind = kind
            out.append(f"<li>{_inline((bullet or number).group(1))}</li>")
        elif heading:
            flush_para()
            close_list()
            out.append(f"<h4>{_inline(heading.group(2))}</h4>")
        elif not line.strip():
            flush_para()
            close_list()
        else:
            close_list()
            para.append(line)
    flush_para()
    close_list()
    return "".join(out)


def render(text: str | None) -> Markup:
    source = escape(text or "", quote=True)
    parts: list[str] = []
    pos = 0
    for match in _FENCE.finditer(source):
        parts.append(_blocks(source[pos : match.start()]))
        lang = match.group(1) or "text"
        parts.append(f'<pre class="code" data-lang="{lang}"><code>{match.group(2).rstrip()}</code></pre>')
        pos = match.end()
    parts.append(_blocks(source[pos:]))
    return Markup("".join(parts))
