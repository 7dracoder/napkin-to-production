#!/usr/bin/env bash
# One-script deploy. Needs AWS credentials + Bedrock model access in the region.
# STATUS: written but NOT run live (no AWS credentials were available during the hackathon).
# Usage: ./deploy.sh [region]    |    ./deploy.sh --check   (offline checks only)
set -euo pipefail
cd "$(dirname "$0")"
if [ "${1:-}" = "--check" ]; then
  python3 -m py_compile core.py lambda_handler.py server.py && echo "python OK"
  python3 - <<'E'
import yaml
class L(yaml.SafeLoader): pass
L.add_multi_constructor("!", lambda l, s, n: None)
t = yaml.load(open("infra/template.yaml"), L); print("template parses:", len(t["Resources"]), "resources")
E
  exit 0
fi
REGION="${1:-us-east-1}"; export AWS_REGION="$REGION" AWS_DEFAULT_REGION="$REGION"
ACCT=$(aws sts get-caller-identity --query Account --output text)
CODE_BUCKET="napkin-code-$ACCT-$REGION"
aws s3api head-bucket --bucket "$CODE_BUCKET" 2>/dev/null || aws s3 mb "s3://$CODE_BUCKET"
rm -rf build && mkdir build
pip install -q --target build --platform manylinux2014_x86_64 --only-binary=:all: --python-version 3.12 segno
cp core.py lambda_handler.py build/ && cp -r static build/
(cd build && zip -qr ../lambda.zip .)
aws s3 cp lambda.zip "s3://$CODE_BUCKET/napkin/lambda.zip"
aws cloudformation deploy --stack-name napkin-to-production --template-file infra/template.yaml \
  --capabilities CAPABILITY_IAM --parameter-overrides CodeBucket="$CODE_BUCKET"
aws cloudformation describe-stacks --stack-name napkin-to-production --query "Stacks[0].Outputs" --output table
