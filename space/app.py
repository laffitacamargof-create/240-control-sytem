"""Control System 240 Hugging Face Space entrypoint.

Gradio owns the single server process. The business FastAPI routes, middleware,
startup hooks and shutdown hooks are mounted into the Gradio Server app.
"""
import sys
from pathlib import Path

import gradio as gr

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.main import app as fastapi_app

demo = gr.Server()

# Copy route definitions.
demo.include_router(fastapi_app.router)

# IMPORTANT: include_router() does not transfer the source app's startup hooks.
# Without these, SQLite is never initialized and data.CAB is never imported.
demo.router.on_startup.extend(fastapi_app.router.on_startup)
demo.router.on_shutdown.extend(fastapi_app.router.on_shutdown)

# Preserve middleware and exception handling from the business API.
for middleware in reversed(fastapi_app.user_middleware):
    demo.add_middleware(middleware.cls, **middleware.kwargs)
demo.exception_handlers.update(fastapi_app.exception_handlers)

application = demo

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860)
