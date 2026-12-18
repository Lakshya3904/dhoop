import re
from pathlib import Path

import boto3
import requests
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
from botocore.exceptions import BotoCoreError, ClientError
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.staticfiles import StaticFiles


REGION = "ap-south-1"
ROOT = Path(__file__).resolve().parents[1]
MAX_BODY = 512 * 1024

ORIGINS = {
    "http://localhost:8000",
    "http://127.0.0.1:8000"
}

GET_ROUTES = {
    "/api/health",
    "/api/scenarios",
    "/api/scenarios/small",
    "/api/scenarios/care_home",
    "/api/scenarios/constrained",
    "/api/scenarios/large"
}


def allowed_route(method, path):
    if method == "GET":
        return path in GET_ROUTES

    if method == "POST":
        return path == "/api/plans" or bool(
            re.fullmatch(
                r"/api/plans/[A-Za-z0-9_-]{16,128}/repair",
                path
            )
        )

    return False


class CloudGateway:
    def __init__(self):
        self.session = boto3.Session(
            profile_name="dhoop",
            region_name=REGION
        )

        stack = self.session.client(
            "cloudformation"
        ).describe_stacks(StackName="dhoop")["Stacks"][0]

        outputs = {
            entry["OutputKey"]: entry["OutputValue"]
            for entry in stack["Outputs"]
        }

        self.base_url = outputs["ApiUrl"].rstrip("/")

        if not re.fullmatch(
            r"https://[a-z0-9]+\.execute-api\.ap-south-1\.amazonaws\.com",
            self.base_url
        ):
            raise RuntimeError("Unexpected AWS API endpoint")

    def forward(self, method, path, body):
        url = self.base_url + path

        request = AWSRequest(
            method=method,
            url=url,
            data=body or None,
            headers={"Content-Type": "application/json"}
        )

        credentials = self.session.get_credentials()
        credentials = credentials.get_frozen_credentials()

        SigV4Auth(
            credentials, "execute-api", REGION
        ).add_auth(request)

        with requests.Session() as client:
            client.trust_env = False

            response = client.request(
                method,
                url,
                data=body or None,
                headers=dict(request.headers),
                timeout=(5, 25),
                allow_redirects=False
            )

            return response.status_code, response.content


def create_app(forward=None, dist=None):
    if forward is None:
        forward = CloudGateway().forward

    app = FastAPI(
        title="Dhoop Cloud Gateway",
        docs_url=None,
        redoc_url=None,
        openapi_url=None
    )

    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["localhost", "127.0.0.1"]
    )

    @app.api_route("/api/{path:path}", methods=["GET", "POST"])
    async def proxy(request: Request, path: str):
        route = "/api/" + path
        origin = request.headers.get("origin")
        fetch_site = request.headers.get("sec-fetch-site")

        if fetch_site not in (None, "same-origin", "none"):
            raise HTTPException(403, "Cross-site request rejected")

        if origin is not None and origin not in ORIGINS:
            raise HTTPException(403, "Invalid request origin")

        if not allowed_route(request.method, route):
            raise HTTPException(404, "Unknown API route")

        if request.url.query:
            raise HTTPException(400, "Unexpected query parameters")

        body = bytearray()

        if request.method == "POST":
            if origin not in ORIGINS:
                raise HTTPException(403, "Origin required")

            content_type = request.headers.get(
                "content-type", ""
            ).split(";")[0].strip().lower()

            if content_type != "application/json":
                raise HTTPException(415, "JSON required")

            async for chunk in request.stream():
                body.extend(chunk)

                if len(body) > MAX_BODY:
                    raise HTTPException(413, "Request too large")

        try:
            status, content = await run_in_threadpool(
                forward, request.method, route, bytes(body)
            )
        except (
            requests.RequestException,
            BotoCoreError,
            ClientError
        ):
            raise HTTPException(
                502, "AWS backend unavailable. Check AWS login."
            )

        return Response(
            content=content,
            status_code=status,
            media_type="application/json",
            headers={
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff"
            }
        )

    app.mount(
        "/",
        StaticFiles(
            directory=dist or ROOT / "frontend/dist",
            html=True
        ),
        name="frontend"
    )

    return app
