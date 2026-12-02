"""Control System 240 Hugging Face Space entrypoint.

The Space discovers a Gradio Blocks demo, while its launch hook starts the
combined FastAPI + Gradio ASGI application on the Space's public port.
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
_launch_started = False


def _launch_business_server(*args, **kwargs):
    global _launch_started
    if _launch_started:
        return None
    _launch_started = True
    host = "0.0.0.0"
    # HF Gradio's launcher may pass a reserved sidecar port; the custom ASGI
    # app is exposed on the standard Spaces application port.
    port = 7860
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
    logging.info("Starting Control System 240 ASGI server on %s:%s", host, port)
    return uvicorn.run(
        application,
        host=host,
        port=port,
        log_level=os.getenv("LOG_LEVEL", "info").lower(),
        access_log=True,
    )


demo.launch = _launch_business_server

if __name__ == "__main__":
    demo.launch()
