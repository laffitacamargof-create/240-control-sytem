"""Control System 240 Gradio Server entrypoint for Hugging Face Spaces."""
import os
import sys
from pathlib import Path

# Run a custom HTML frontend behind the Spaces proxy without SSR/hot reload.
os.environ.setdefault("GRADIO_SSR_MODE", "false")

# ZeroGPU startup probe; this function is never called by the application.
try:
    import spaces

    @spaces.GPU(duration=1)
    def _zerogpu_startup_probe():
        return None
except ImportError:
    pass

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.main import app, startup
from app.enterprise_extensions import router as enterprise_router
app.include_router(enterprise_router)  # Tenant UI, read-only integrations and MCP routes

# FastAPI's native telemetry logger currently calls the OpenTelemetry Logs API
# with an incompatible signature when a global LoggerProvider is installed.
# Business API responses do not depend on telemetry logs; disable only that
# optional instrumentation so the Gradio ASGI server remains executable.
try:
    app._telemetry["logs"] = False
except (AttributeError, TypeError):
    pass

# Gradio's Spaces launcher does not reliably execute FastAPI startup hooks
# when it wraps a raw Server. Initialize SQLite and import data.CAB on import.
startup()

application = app
demo = app

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860, show_error=True, ssr_mode=False)
