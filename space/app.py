"""Control System 240 Gradio Server entrypoint for Hugging Face Spaces."""
import os
import sys
from pathlib import Path

# Gradio 6 custom HTML frontends on Spaces use the proxy directly; disable SSR.
os.environ.setdefault("GRADIO_SSR_MODE", "false")

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.main import app
application = app
demo = app

if __name__ == "__main__":
    # Let Gradio/Hugging Face choose the host and port from its environment.
    app.launch(show_error=True)
