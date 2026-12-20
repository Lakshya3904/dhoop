# AWS Deployment

Dhoop uses serverless AWS infrastructure for simulation,
optimisation and persistent schedule management.

## Infrastructure

| Resource | Configuration |
|---|---|
| Region | ap-south-1 |
| Lambda memory | 512 MB |
| Lambda timeout | 15 seconds |
| API authentication | AWS IAM |
| API rate limit | 2 requests per second |
| API burst limit | 5 |
| DynamoDB read capacity | 5 RCU |
| DynamoDB write capacity | 25 WCU |
| Plan lifetime | 24 hours |
| CloudWatch retention | 7 days |

Deployment artifacts are stored in a private, encrypted
SAM-managed S3 bucket.

## Authentication

Use an authorised AWS account with appropriate permissions.
Temporary browser-based authentication is preferred.

    aws login --remote --profile dhoop --region ap-south-1

Decline optional coding-agent and MCP integrations.

Enable MFA and configure a billing budget before deployment.

## Build

Requirements include AWS CLI, AWS SAM CLI, Docker,
Python 3.12, uv and Node.js.

    uv sync --locked
    ./scripts/build_cloud.sh

## New deployment

For a fresh deployment, use AWS SAM with the repository's
template.yaml and inspect the generated CloudFormation
change set before executing it.

Use the Mumbai region and the dhoop AWS profile.

The stack name expected by the verification scripts and
local gateway is dhoop.

Do not redeploy an existing working installation unnecessarily.

## Cloud verification

    uv run --locked python scripts/verify_cloud.py

This checks anonymous request rejection, authenticated
schedule generation, DynamoDB persistence, adaptive
rescheduling and stale revision protection.

## Start the application

Build the frontend:

    cd frontend
    npm ci
    npm run build
    cd ..

Start the local authenticated gateway:

    PYTHONPATH=.:backend uv run --locked uvicorn cloud.proxy:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers

Open http://localhost:8000.

Do not expose the authenticated local gateway publicly.

## Verified cloud results

| Check | Observed result |
|---|---|
| Anonymous API request | HTTP 403 |
| Authenticated health request | HTTP 200 |
| Schedule generation | HTTP 201 |
| Residents accommodated | 24/24 |
| Wheelchair users accommodated | 5/5 |
| Allocated sunlight | 480 minutes |
| Adaptive repair | HTTP 200 |
| Appointments preserved | 21/24 |
| Stale revision rejection | HTTP 409 |

## Cost management

No EC2, RDS, NAT Gateway, paid foundation models or
provisioned Lambda concurrency are required.

DynamoDB uses fixed provisioned capacity.
API Gateway uses best-effort request throttling.

Monitor billing and remaining credits.
Budget alerts are not hard spending caps.

## Resource management

An attempted stack deletion failed with an invalid security
token error. Subsequent inspection confirmed that all seven
application resources remained registered in the stack.

The stack management status is DELETE_FAILED. The application
must be verified independently of this management status.

Do not retry deletion or modify infrastructure while the
demonstration depends on the existing resources.

After the judging period, an authorised administrator should
resolve the stack status and clean up unused application
resources and deployment artifacts.

Post-incident verification passed all live AWS checks.
