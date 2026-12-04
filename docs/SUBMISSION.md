# Submission: Napkin to Production

**Status:** the AWS path is written and deployable but was not run live (no AWS credentials were available). Screenshots show Offline demo mode, which uses a built-in sample page.

## The problem
Getting from an idea to something you can show a person on a phone takes hours. The first draft of a page is often a sketch on paper.

## What it is
A photo of a hand-drawn web page goes in. A live URL and a QR code come out. The UI is a "launch control" page with a progress strip (Reading napkin, Designing, Safety check, Deploying, LIVE), a before/after view, and a gallery.

## How it is built with AWS
- **Amazon Bedrock (Claude vision, Converse API)** turns the photo into one HTML+CSS page.
- **A safety pass in code** removes scripts, event handlers and external resources before anything is published.
- **S3** stores private napkin photos and the public generated sites.
- **DynamoDB** keeps the gallery.
- **Lambda with a function URL** serves the UI and API. One CloudFormation template and `deploy.sh` create it all.

## What I learned
Never trust "no JavaScript" in a prompt. The generated page is untrusted input, so the sanitizer, the sandboxed iframe and the CSP matter more than the prompt. Next step: run it on real AWS and add CloudFront with a CSP header.
