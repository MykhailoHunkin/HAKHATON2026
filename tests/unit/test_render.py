import pytest

from app.core import charts
from app.core.markdown import render

pytestmark = pytest.mark.unit


def test_html_is_escaped() -> None:
    html = render('<script>alert(1)</script> **x** <img src=x onerror="y">')
    assert "<script>" not in html and "<img" not in html
    assert "&lt;script&gt;" in html and "<strong>x</strong>" in html


def test_formatting_subset() -> None:
    html = render("Hi *there* and `a < b`\n\n- one\n- two\n\n1. first\n\n```python\nx = 1\n```")
    assert "<em>there</em>" in html
    assert "<code>a &lt; b</code>" in html
    assert "<ul><li>one</li><li>two</li></ul>" in html
    assert "<ol><li>first</li></ol>" in html
    assert '<pre class="code" data-lang="python"><code>x = 1</code></pre>' in html


def test_inline_code_is_not_formatted() -> None:
    assert "<code>**not bold**</code>" in render("`**not bold**`")


def test_only_http_links() -> None:
    assert 'href="https://docs.python.org"' in render("[docs](https://docs.python.org)")
    assert "href" not in render("[x](javascript:alert(1))")


def test_charts_render_svg_and_escape_labels() -> None:
    assert "<svg" in charts.ring(42)
    assert "42%" in charts.ring(42)
    assert "&lt;b&gt;" in charts.bars([1, 2], ["<b>", "z"])
    assert "Not enough data" in charts.line([5])
    assert "<path" in charts.line([1, 50, 100], ["a", "b", "c"])
    assert "No data yet" in charts.hbars([])
    assert "&lt;i&gt;" in charts.hbars([("<i>", 3)])


def test_link_cannot_break_out_of_href() -> None:
    html = render('[x](https://a.example/"onmouseover="alert(1))')
    assert 'onmouseover="' not in html
