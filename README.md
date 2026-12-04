# Napkin to Production

![A smiling napkin sketch becomes a website, with four illustrated AWS service stickers](cover.png)

**Draw a page. Snap a photo. Share a website.**

Napkin to Production turns a hand-drawn wireframe into a self-contained HTML and CSS page. Upload a photo or try the built-in sketch. The app shows the sketch beside the published result and gives you a shareable URL and a QR code. A gallery keeps recent launches easy to find.

[Open the live app](https://napkin-to-production.vercel.app) · [Try the sample sketch](https://napkin-to-production.vercel.app/#autorun)

## What the demo looks like

| Launch screen | Published result |
| --- | --- |
| ![Launch screen with camera, file upload, and sample sketch controls](docs/screenshots/01-home.png) | ![Original sketch next to the demo webpage, its share link, and its QR code](docs/screenshots/02-live-result.png) |

These screenshots show the original local demo with a built-in sample result. See the [mobile layout](docs/screenshots/03-mobile-360.png).

## From sketch to share link

1. **Capture** a napkin sketch with a phone camera, drag in a file, or select **Use sample napkin**.
2. **Generate** a responsive page. The vision model receives the image and a prompt to preserve the visible layout and readable copy. It returns HTML and inline CSS.
3. **Sanitize** the response. The app removes elements such as scripts and forms, event handlers, and common external-resource references before publishing. The browser preview runs in a sandboxed iframe.
4. **Publish** the generated HTML and store the original sketch privately. The original image is sent to the configured inference provider as part of generation.
5. **Share** the public page through its URL or an SVG QR code. The recent-launch gallery links to generated pages.

The progress strip shows Reading napkin, Designing, Safety check, Deploying, and Live. The early stages are timed UI feedback, and the final stage waits for the publish response.

## Original AWS architecture

This repository contains the original AWS implementation and its CloudFormation template. The AWS stack was linted during the hackathon and was never deployed. The production link above serves a separate Vercel deployment.

```mermaid
flowchart LR
    Browser["Browser or phone"] -->|"Upload sketch"| Lambda["AWS Lambda Function URL"]
    Lambda -->|"Image + prompt"| Bedrock["Amazon Bedrock · Claude"]
    Bedrock -->|"HTML + CSS"| Lambda
    Lambda -->|"Store source image"| Private["Amazon S3 · private napkins/"]
    Lambda -->|"Sanitize and publish HTML"| Public["Amazon S3 · public sites/"]
    Lambda -->|"Record launch"| Dynamo["Amazon DynamoDB · gallery"]
    Lambda -->|"Share URL + QR"| Browser
    Browser -->|"Open generated page"| Public
```

| AWS service | Role in the original implementation |
| --- | --- |
| **AWS Lambda** | A Python 3.12 function serves the launch UI, sample sketch, image upload, gallery, and QR endpoints. The template configures 512 MB of memory and a 120-second timeout. |
| **Lambda Function URL** | Gives the browser a same-origin HTTPS entry point for the UI and API. The demo template uses public access. [Function URL reference](https://docs.aws.amazon.com/lambda/latest/dg/urls-configuration.html) |
| **Amazon Bedrock** | The Converse API passes the sketch and generation prompt to a Claude Sonnet 4.5 inference profile. [Bedrock inference reference](https://docs.aws.amazon.com/bedrock/latest/userguide/inference.html) |
| **Amazon S3** | A deployment bucket holds the Lambda ZIP. An app bucket stores generated HTML under `sites/` and photos under `napkins/`. The bucket policy grants public reads only to `sites/*`, and a lifecycle rule expires app objects after 30 days. |
| **Amazon DynamoDB** | An on-demand table stores `id`, `url`, and `ts`. The demo scans a bounded batch, sorts the returned items by timestamp, and displays up to 12. |
| **AWS IAM and CloudWatch Logs** | The Lambda execution role grants object writes, gallery reads and writes, and Bedrock invocation. The basic Lambda execution policy grants log delivery. |
| **AWS CloudFormation** | Provisions the application bucket and policy, gallery table, role, function, and Function URL. The deployment script packages the function ZIP and uploads it before creating or updating the stack. |

### Reproduce the AWS edition

From the app source directory that contains the original Git checkpoint, extract the historical AWS edition into a separate local directory.

```bash
mkdir napkin-aws-original
git archive 0778dfa | tar -x -C napkin-aws-original
cd napkin-aws-original
./run.sh
```

For an AWS deployment, use an AWS CLI session with the required permissions, Python with pip, `zip`, and access to the configured Bedrock inference profile. Review the original infrastructure template before running it. In particular, the public Function URL policy must meet AWS's current invocation-permission requirements, and account-level S3 Block Public Access may prevent serving public objects. [Lambda access controls](https://docs.aws.amazon.com/lambda/latest/dg/urls-auth.html) · [S3 Block Public Access](https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html)

```bash
aws sts get-caller-identity
./deploy.sh us-east-1
```

The historical script prints the Function URL and app bucket name. In that edition, S3 lifecycle expiration can leave a DynamoDB gallery record pointing at an expired object. Public generated HTML is served directly from S3. The stricter response CSP described below applies to the Vercel edition.
