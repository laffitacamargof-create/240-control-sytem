"""Control System 240 Gradio Server entrypoint.

The FastAPI routes, middleware, and lifecycle hooks are registered directly
on gradio.Server in app.main. Gradio launches this ASGI server on port 7860.
"""
import os
import sys
from pathlib import Path

# Gradio 6 custom HTML frontends on Spaces use the proxy directly; disable SSR.
os.environ.setdefault("GRADIO_SSR_MODE", "false")

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.main import app

demo = app
application = app

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860, show_error=True)
