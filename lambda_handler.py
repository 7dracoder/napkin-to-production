"""AWS Lambda (function URL) entry point. Serves the same UI + API as server.py.
NOT RUN LIVE in this submission (no AWS credentials were available); see README."""
import base64, json, os
import core

HERE = os.path.dirname(os.path.abspath(__file__))
MAX = 6 * 1024 * 1024  # Lambda function URL payload limit is 6 MB


def _r(code, body, ctype="application/json", b64=False):
    return {"statusCode": code, "headers": {"Content-Type": ctype, "X-Content-Type-Options": "nosniff"},
            "body": body, "isBase64Encoded": b64}


def handler(event, _ctx=None):
    http = event["requestContext"]["http"]; m, p = http["method"], http["path"]
    if m == "GET" and p == "/":
        return _r(200, open(f"{HERE}/static/index.html").read(), "text/html; charset=utf-8")
    if m == "GET" and p == "/napkin-sample.svg":
        return _r(200, open(f"{HERE}/static/napkin-sample.svg").read(), "image/svg+xml")
    if m == "GET" and p == "/api/status":
        return _r(200, json.dumps({"mode": "aws" if core.aws_ok() else "offline", "model": core.MODEL_ID}))
    if m == "GET" and p == "/api/gallery":
        import boto3
        items = boto3.resource("dynamodb", region_name=core.REGION).Table(core.TABLE).scan(Limit=50)["Items"]
        items.sort(key=lambda i: -int(i["ts"]))
        return _r(200, json.dumps([{"id": i["id"], "url": i["url"], "mode": "aws"} for i in items[:12]]))
    if m == "GET" and p == "/api/qr":
        u = (event.get("queryStringParameters") or {}).get("u", "")
        return _r(200, core.qr_svg(u), "image/svg+xml")
    if m == "POST" and p == "/api/napkin":
        ct = (event.get("headers") or {}).get("content-type", "")
        raw = base64.b64decode(event["body"]) if event.get("isBase64Encoded") else (event.get("body") or "").encode()
        if ct not in ("image/png", "image/jpeg", "image/webp", "image/gif") or not 0 < len(raw) <= MAX:
            return _r(400, '{"error":"send a png/jpeg/webp/gif image up to 6MB as the raw body"}')
        try:
            return _r(200, json.dumps(core.run(raw, ct)))
        except Exception as e:
            return _r(502, json.dumps({"error": f"{type(e).__name__}: {e}"[:300]}))
    return _r(404, '{"error":"not found"}')
