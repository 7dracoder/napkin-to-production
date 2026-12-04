# Napkin to Production

Draw a web page on paper. Snap a photo. Get a live website and a QR code in about 30 seconds.

![Result view, offline demo mode](docs/screenshots/02-live-result.png)

> **Honest status.** The AWS path (Bedrock, S3, DynamoDB, Lambda) is **written and deployable but was never run live**. No AWS credentials were available during the hackathon. The screenshots and the one-command demo run in **Offline demo mode**, which returns a built-in sample page and is labelled as such on screen. Nothing was sent to AWS.

## How it works

```mermaid
flowchart LR
  P[Napkin photo] --> U[Web UI]
  U -->|POST image| L[Lambda function URL]
  L -->|vision prompt| B[Amazon Bedrock Claude]
  B -->|HTML + CSS| S[Safety pass: strip script, on* handlers, external resources]
  S --> S3[(S3 sites/ public, napkins/ private)]
  L --> D[(DynamoDB gallery)]
  S3 --> Q[Public URL + QR code]
```

Locally, `server.py` plays the Lambda role. Without AWS access it takes the offline branch instead of Bedrock and S3.

## AWS services

| Service | Job | Status |
|---|---|---|
| Amazon Bedrock (Claude, Converse API) | Reads the sketch, writes one HTML+CSS page | code written, not run |
| Amazon S3 | `napkins/` private photos, `sites/` public generated sites | code + template written, not run |
| Amazon DynamoDB | Gallery of past launches | code + template written, not run |
| AWS Lambda + function URL | Serves UI and API | code + template written, not run |
| AWS CloudFormation | One template for all of the above | passes `cfn-lint`, not deployed |

## Run (offline demo, one command)

```bash
./run.sh        # http://127.0.0.1:8787, bound to localhost only
```

Open it and press **Use sample napkin**. `http://127.0.0.1:8787/#autorun` runs it on load.

## Deploy (needs AWS credentials and Bedrock model access)

```bash
./deploy.sh us-east-1      # builds lambda.zip, deploys infra/template.yaml, prints the app URL
./deploy.sh --check        # offline syntax and template check
```

## Safety

- The model is told to emit no JavaScript. That is not trusted: `core.sanitize` removes `<script>`, `<iframe>`, `<object>`, `<embed>`, `<form>`, `<link>`, `<base>`, `on*` attributes, `javascript:` URLs, meta refresh, external `src`, CSS `@import` and remote `url()`. Two unit tests cover it (`pytest tests`).
- Local sites are served with a strict `Content-Security-Policy`, and the preview iframe is sandboxed.
- Napkin photos stay private; only `sites/*` is public. Uploads are limited by type and size.
- Shortcut: the sanitizer is a parser-based deny list, not an allow list. Move to an allow-list library such as `nh3` before real use.
- Shortcut: S3 objects cannot carry a CSP header. Put CloudFront in front to add one.

## What is verified

- Offline pipeline end to end (upload, sample page, sanitize, QR, gallery) in headless Chrome: see `docs/screenshots/`.
- `pytest tests`: 2 pass. `cfn-lint infra/template.yaml`: clean. `./deploy.sh --check`: passes.
- Not verified: any Bedrock call, S3 write, DynamoDB write, Lambda run, or the deploy itself.

## Next

Run it live; CloudFront with CSP; Polly voice-over of a launch announcement; voice edits after launch.
