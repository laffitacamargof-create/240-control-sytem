"""Control System 240 entrypoint using Gradio Server mode.

Gradio owns the Hugging Face Space server lifecycle; the original FastAPI
routes, middleware and startup hooks are integrated into that server.
"""
import logging
import os
import sys
import __main__
from pathlib import Path

import gradio as gr

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.main import app as fastapi_app

server = gr.Server(
    title="Control System 240",
    description="Commercial management interface and API",
    openapi_url=None,
    docs_url=None,
    redoc_url=None,
)

# Preserve every FastAPI route, including mounted static files and the root UI.
server.router.routes.extend(fastapi_app.router.routes)
server.router.on_startup.extend(fastapi_app.router.on_startup)
server.router.on_shutdown.extend(fastapi_app.router.on_shutdown)
for middleware in reversed(fastapi_app.user_middleware):
    server.add_middleware(middleware.cls, **middleware.kwargs)
server.exception_handlers.update(fastapi_app.exception_handlers)
application = server
demo = server
setattr(__main__, "demo", server)

if __name__ == "__main__":
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
    print("CS240 Space ports:", {"PORT": os.getenv("PORT"), "GRADIO_SERVER_PORT": os.getenv("GRADIO_SERVER_PORT"), "GRADIO_HOT_RELOAD": os.getenv("GRADIO_HOT_RELOAD")}, flush=True)
    server.launch(
        server_name="0.0.0.0",
        server_port=int(os.getenv("PORT", "7860")),
        show_error=True,
        prevent_thread_lock=False,
        ssr_mode=False,
        footer_links=[],
    )
