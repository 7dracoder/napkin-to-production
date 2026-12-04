"""Napkin to Production core: photo -> Bedrock vision -> sanitize -> S3 -> URL.
Provider switch: real AWS if credentials work, else clearly labelled OFFLINE demo."""
import base64, functools, io, json, os, re, time, uuid
from html.parser import HTMLParser

MODEL_ID = os.environ.get("NAPKIN_MODEL", "us.anthropic.claude-sonnet-4-5-20250929-v1:0")
REGION = os.environ.get("AWS_REGION", "us-east-1")
BUCKET = os.environ.get("NAPKIN_BUCKET", "")
TABLE = os.environ.get("NAPKIN_TABLE", "napkin-gallery")

PROMPT = ("You are a web designer. The image is a hand-drawn sketch of a web page. "
          "Return ONE complete self-contained HTML document (inline <style> only) that realises it: "
          "same layout, readable text from the sketch, tasteful modern design, responsive. "
          "STRICT: no JavaScript, no <script>, no external resources, no event attributes. "
          "Output only the HTML, no markdown fences.")

SAMPLE = """<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Sample site</title><style>
body{margin:0;font-family:system-ui,sans-serif;background:#fff7ed;color:#1c1917}
nav{display:flex;justify-content:space-between;padding:18px 28px;font-weight:700}
.hero{text-align:center;padding:56px 20px}.hero h1{font-size:2.4rem;margin:0 0 10px}
.btn{display:inline-block;background:#ea580c;color:#fff;padding:12px 26px;border-radius:999px;text-decoration:none;font-weight:700}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:14px;padding:20px 28px}
.card{background:#fff;border:2px solid #1c1917;border-radius:14px;padding:18px;box-shadow:4px 4px 0 #1c1917}
</style></head><body><nav><span>Sample Co.</span><span>About &middot; Menu &middot; Contact</span></nav>
<div class=hero><h1>Fresh ideas, shipped fast</h1><p>This is the built-in OFFLINE sample page, not a Bedrock result.</p><a class=btn href=#>Get started</a></div>
<div class=grid><div class=card>One</div><div class=card>Two</div><div class=card>Three</div></div></body></html>"""


class _San(HTMLParser):
    """Allow-list-ish sanitizer: drops script/iframe/object/embed/link/base/meta-refresh, on* attrs, javascript: urls."""
    DROP = {"script", "iframe", "object", "embed", "base", "link", "form"}
    VOID = {"meta", "br", "hr", "img", "input", "link", "base", "source", "col", "area", "wbr"}

    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.out, self.skip, self.removed = [], 0, 0

    def _attrs(self, attrs):
        keep = []
        for k, v in attrs:
            v = v or ""
            if k.lower().startswith("on") or re.match(r"\s*(javascript|data:text/html|vbscript)", v, re.I) \
               or (k.lower() in ("src", "href") and re.match(r"\s*(https?:)?//", v) and k.lower() == "src"):
                self.removed += 1
                continue
            keep.append(f' {k}="{v.replace(chr(34), "&quot;")}"')
        return "".join(keep)

    def handle_starttag(self, tag, attrs):
        if tag in self.DROP:
            self.removed += 1
            if tag not in self.VOID: self.skip += 1
            return
        if tag == "meta" and any(k == "http-equiv" for k, _ in attrs):
            self.removed += 1; return
        if not self.skip: self.out.append(f"<{tag}{self._attrs(attrs)}>")

    def handle_startendtag(self, tag, attrs):
        if tag in self.DROP: self.removed += 1; return
        if not self.skip: self.out.append(f"<{tag}{self._attrs(attrs)}>")

    def handle_endtag(self, tag):
        if tag in self.DROP:
            if tag not in self.VOID and self.skip: self.skip -= 1
            return
        if not self.skip and tag not in self.VOID: self.out.append(f"</{tag}>")

    def handle_data(self, d):
        if not self.skip: self.out.append(d)
    def handle_entityref(self, n):
        if not self.skip: self.out.append(f"&{n};")
    def handle_charref(self, n):
        if not self.skip: self.out.append(f"&#{n};")
    def handle_decl(self, d):
        self.out.append(f"<!{d}>")


def sanitize(html):
    """Safety pass: strip scripts, handlers, external JS/resources. Returns (clean_html, removed_count)."""
    html = re.sub(r"^```(?:html)?\s*|\s*```$", "", html.strip())
    # CSS external fetches (@import / remote url()) are also removed.
    p = _San(); p.feed(html); p.close()
    out = "".join(p.out)
    out, n = re.subn(r"@import[^;]*;", "", out); p.removed += n
    out, n = re.subn(r"url\(\s*['\"]?\s*(?:https?:)?//[^)]*\)", "none", out, flags=re.I); p.removed += n
    return out, p.removed


@functools.lru_cache(maxsize=1)
def aws_ok():
    if os.environ.get("NAPKIN_FORCE_OFFLINE"): return False
    if os.environ.get("AWS_LAMBDA_FUNCTION_NAME"): return bool(BUCKET)  # role creds are implicit in Lambda
    try:
        import boto3
        boto3.client("sts", region_name=REGION).get_caller_identity()
        return bool(BUCKET)
    except Exception:
        return False


def generate_html(img_bytes, media_type):
    import boto3
    br = boto3.client("bedrock-runtime", region_name=REGION)
    r = br.converse(modelId=MODEL_ID, inferenceConfig={"maxTokens": 8000, "temperature": 0.3},
                    messages=[{"role": "user", "content": [
                        {"image": {"format": media_type.split("/")[-1].replace("jpg", "jpeg"), "source": {"bytes": img_bytes}}},
                        {"text": PROMPT}]}])
    return r["output"]["message"]["content"][0]["text"]


def run(img_bytes, media_type, base_url=""):
    """Returns dict with mode ('aws'|'offline'), site_id, url, removed, timings."""
    t0 = time.time(); sid = uuid.uuid4().hex[:10]
    live = aws_ok()
    if live:
        raw = generate_html(img_bytes, media_type)
    else:
        time.sleep(1.2); raw = SAMPLE
    html, removed = sanitize(raw)
    if live:
        import boto3
        s3 = boto3.client("s3", region_name=REGION)
        s3.put_object(Bucket=BUCKET, Key=f"sites/{sid}/index.html", Body=html.encode(), ContentType="text/html; charset=utf-8")
        s3.put_object(Bucket=BUCKET, Key=f"napkins/{sid}.{media_type.split('/')[-1]}", Body=img_bytes, ContentType=media_type)
        url = f"https://{BUCKET}.s3.{REGION}.amazonaws.com/sites/{sid}/index.html"
        try:
            boto3.resource("dynamodb", region_name=REGION).Table(TABLE).put_item(Item={"id": sid, "url": url, "ts": int(time.time())})
        except Exception:
            pass
    else:
        os.makedirs("sites", exist_ok=True)
        with open(f"sites/{sid}.html", "w") as f: f.write(html)
        url = f"{base_url}/sites/{sid}.html"
    return {"mode": "aws" if live else "offline", "id": sid, "url": url, "removed": removed,
            "seconds": round(time.time() - t0, 1)}


def qr_svg(text):
    import segno
    b = io.BytesIO(); segno.make(text, error="m").save(b, kind="svg", scale=8, border=2, dark="#0b0f1a", light="#ffffff", xmldecl=False, nl=False)
    return b.getvalue().decode()
