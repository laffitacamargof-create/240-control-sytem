"""Control System 240 Hugging Face Space entrypoint.

Use Gradio 6 Server mode as the single ASGI server. The existing FastAPI
application contributes its routes, startup handlers, middleware and exception
handlers; Hugging Face's Gradio launcher owns the process lifecycle.
"""
import sys
from pathlib import Path

import gradio as gr

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.main import app as fastapi_app

# Gradio Server is a FastAPI application with the Gradio 6 runtime integrated.
# It is designed for custom HTML frontends and custom FastAPI routes on Spaces.
demo = gr.Server()

# Transfer the existing application's routes and lifecycle hooks without
# starting a second Uvicorn process or monkey-patching demo.launch().
demo.include_router(fastapi_app.router)

# Preserve the middleware stack configured by the business API.
for middleware in reversed(fastapi_app.user_middleware):
    demo.add_middleware(middleware.cls, **middleware.kwargs)

# Preserve custom exception handlers.
demo.exception_handlers.update(fastapi_app.exception_handlers)

# Keep a stable name for the CI smoke test.
application = demo

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860)
