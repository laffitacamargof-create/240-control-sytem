"""Control System 240 Hugging Face Space entrypoint.

Hugging Face's Gradio launcher discovers the demo variable. Its launch method
is redirected to one Uvicorn process that serves the FastAPI business interface
and mounts Gradio only as an auxiliary route.
"""
import logging
import os
import sys
from pathlib import Path

import gradio as gr
import uvicorn

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.main import app as fastapi_app

with gr.Blocks(title="Control System 240") as demo:
    gr.Markdown("Control System 240")

application = gr.mount_gradio_app(fastapi_app, demo, path="/_gradio")


def _launch_business_server(*args, **kwargs):
    host = kwargs.get("server_name") or "0.0.0.0"
    port = int(kwargs.get("server_port") or os.getenv("PORT", "7860"))
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
    logging.info("Starting Control System 240 ASGI server on %s:%s", host, port)
    return uvicorn.run(
        application,
        host=host,
        port=port,
        log_level=os.getenv("LOG_LEVEL", "info").lower(),
        access_log=True,
    )


# The Space launcher calls demo.launch(); redirect that single launch to the
# combined FastAPI + Gradio ASGI app instead of starting a second Gradio server.
demo.launch = _launch_business_server

if __name__ == "__main__":
    demo.launch()
