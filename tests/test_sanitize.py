import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from core import sanitize

def test_strips_scripts_handlers_and_external():
    html, n = sanitize('<body onload="x()"><script>alert(1)</script><p onclick="y()">hi</p><a href="javascript:1">a</a><img src="http://e.com/a.png"><style>@import url(http://x);</style></body>')
    low = html.lower()
    assert "script" not in low and "onclick" not in low and "onload" not in low
    assert "javascript:" not in low and "e.com" not in low and "@import" not in low
    assert "hi" in html and n >= 5

def test_fences_removed():
    assert sanitize("```html\n<p>ok</p>\n```")[0] == "<p>ok</p>"
