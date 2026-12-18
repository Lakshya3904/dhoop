#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

rm -rf .cloud-build

mkdir -p .cloud-build/backend/dhoop
mkdir -p .cloud-build/data

cp backend/dhoop/*.py .cloud-build/backend/dhoop/
cp data/*.json .cloud-build/data/
cp cloud/handler.py .cloud-build/lambda_handler.py

uv export --locked --no-dev --no-hashes --no-emit-project \
    -o .cloud-build/requirements.txt

SAM_CLI_TELEMETRY=0 sam validate \
    --lint \
    --region ap-south-1

SAM_CLI_TELEMETRY=0 sam build \
    --use-container \
    --region ap-south-1
