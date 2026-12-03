"""Control System 240 Gradio Server entrypoint for Hugging Face Spaces."""
import os
import sys
from pathlib import Path

# Gradio 6 custom HTML frontends on Spaces use the proxy directly; disable SSR.
os.environ.setdefault("GRADIO_SSR_MODE", "false")

# Import ZeroGPU before Gradio/FastAPI so its runtime patch is installed first.
try:
    import spaces
except ImportError:
    spaces = None

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.main import app
application = app
demo = app

# ZeroGPU scans registered Gradio handlers, not merely module-level functions.
# This undocumented no-op endpoint satisfies that scan and is never invoked.
if spaces is not None:
    @app.api(name="zerogpu_startup_probe", api_visibility="undocumented")
    @spaces.GPU(duration=1)
    def _zerogpu_startup_probe():
        return None

# Hugging Face's Gradio launcher starts the exported demo; do not call launch()
# here as well, which would create competing asyncio event loops.
