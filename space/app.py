"""Control System 240 Hugging Face Space entrypoint.

The Gradio Space launcher starts one Blocks server. Its launch call is wrapped
so Gradio mounts its routes onto the existing FastAPI application, preserving
the commercial UI, API, middleware and startup lifecycle.
"""
import os
import sys
import __main__
from pathlib import Path

import gradio as gr

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.main import app as fastapi_app

with gr.Blocks(title="Control System 240") as demo:
    gr.Markdown("Control System 240")

application = fastapi_app
_original_launch = demo.launch
_fastapi_lifespan = fastapi_app.router.lifespan_context


def _launch_with_fastapi(*args, **kwargs):
    kwargs["_app"] = fastapi_app
    app_kwargs = dict(kwargs.get("app_kwargs") or {})
    app_kwargs.setdefault("lifespan", _fastapi_lifespan)
    kwargs["app_kwargs"] = app_kwargs
    return _original_launch(*args, **kwargs)


# The Space runtime calls demo.launch(); make that single Gradio launch serve
# the existing FastAPI app instead of creating a second listener.
demo.launch = _launch_with_fastapi
setattr(__main__, "demo", demo)
