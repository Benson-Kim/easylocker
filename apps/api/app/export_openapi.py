import json
import sys
from pathlib import Path

from fastapi import FastAPI

from app.main import app


def render(application: FastAPI) -> str:
    document = application.openapi()
    return json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python -m app.export_openapi OUTPUT_FILE")
    Path(sys.argv[1]).write_text(render(app), encoding="utf-8")
