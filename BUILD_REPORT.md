# BUILD REPORT: Napkin to Production

Repo: https://github.com/7dracoder/napkin-to-production (public)
Open PR with everything after the first commit: https://github.com/7dracoder/napkin-to-production/pull/1 (branch `crew/aws-path-docs`). `main` has only the first commit (core, server, UI). A push to `main` was blocked by a host policy, so the rest went to a branch and PR; it needs a merge.
Live URL: none. The AWS path was never run live.

## Works and verified (offline demo mode)
- `./run.sh` serves the UI on 127.0.0.1:8787. Verified by running the server: status, upload of an image, sample page returned, gallery, QR (SVG).
- Safety pass `core.sanitize`: `pytest tests` gives 2 passed (script, handlers, javascript: URLs, external src, @import, remote url()).
- UI checked in headless Chrome at 1280px and 360px: `docs/screenshots/01-home.png`, `02-live-result.png`, `03-mobile-360.png`. The 360px image was written but not looked at by me.
- `cfn-lint infra/template.yaml` clean. `./deploy.sh --check` passes. Lambda handler called locally in offline mode (status route and a bad-upload 400).

## Written but NOT run
- Bedrock Converse vision call, S3 writes, DynamoDB gallery, Lambda function URL, CloudFormation deploy, `deploy.sh` full run. No AWS credentials were available.
- Screenshots show Offline demo mode (badge on screen). Nothing was sent to AWS.

## Not done
- Polly, CloudFront. No file-upload test through a real phone camera. Sanitizer is a deny list (noted in README).
