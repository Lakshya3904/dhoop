import os
import sys
from pathlib import Path

from mangum import Mangum


sys.path.insert(
    0, str(Path(__file__).resolve().parent / "backend")
)

from dhoop.api import create_app
from dhoop.dynamo_store import DynamoPlanStore


store = DynamoPlanStore(os.environ["PLAN_TABLE"])
app = create_app(store)

handler = Mangum(app, lifespan="off")
