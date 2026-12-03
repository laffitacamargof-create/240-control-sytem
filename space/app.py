"""Control System 240 Gradio Server entrypoint for Hugging Face Spaces."""
import os
import sys
from pathlib import Path

# Gradio 6 custom HTML frontends on Spaces use the proxy directly; disable SSR.
os.environ.setdefault("GRADIO_SSR_MODE", "false")

# ZeroGPU requires at least one decorated probe, even for CPU-only applications.
# This probe is never invoked and therefore does not allocate GPU time.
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

from app.main import app
application = app
demo = app

# Hugging Face's Gradio launcher starts the exported demo. Do not call launch()
# here as well: double-launching creates competing asyncio event loops.
