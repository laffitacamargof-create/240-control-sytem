"""Hugging Face Space entrypoint.

Hugging Face starts this file with the Gradio SDK. The commercial web UI and
REST API are served by the existing FastAPI ASGI application on port 7860.
"""
import os
import logging
from pathlib import Path

import gradio as gr
import uvicorn

# Ensure imports resolve to the local app/ package, not another installed app.
ROOT = Path(__file__).resolve().parent
os.environ.setdefault("PYTHONPATH", str(ROOT))
import sys
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.main import app as fastapi_app

with gr.Blocks(title="Control System 240") as runtime_ui:
    gr.Markdown("## Control System 240")
    gr.Markdown("Interfaz comercial y API del sistema.")

# Keep a conventional Gradio demo object for Space tooling while the main
# ASGI application serves the real commercial UI at / and API at /api.
demo = runtime_ui
application = gr.mount_gradio_app(fastapi_app, demo, path="/_gradio")

if __name__ == "__main__":
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
    uvicorn.run(
        application,
        host="0.0.0.0",
        port=int(os.getenv("PORT", "7860")),
        log_level=os.getenv("LOG_LEVEL", "info").lower(),
        access_log=True,
    )
