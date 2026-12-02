"""Control System 240 Hugging Face Space entrypoint.

This Space uses the Gradio Python SDK as its managed Python runtime, but serves
its own FastAPI ASGI application and commercial HTML interface directly.
"""
import logging
import os
import sys
from pathlib import Path

import uvicorn

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.main import app as application

if __name__ == "__main__":
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
    port = int(os.getenv("PORT", "7860"))
    uvicorn.run(
        application,
        host="0.0.0.0",
        port=port,
        log_level=os.getenv("LOG_LEVEL", "info").lower(),
        access_log=True,
    )
