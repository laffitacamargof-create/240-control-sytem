"""Hugging Face Gradio-SDK entrypoint.

The existing commercial UI and REST API remain in the FastAPI application.
Gradio is mounted separately so the Space can use the Gradio runtime required
by ZeroGPU without rewriting the business application.
"""
import os
import gradio as gr
import uvicorn
from app.main import app as fastapi_app

with gr.Blocks(title="Control System 240 · Space runtime") as runtime_ui:
    gr.Markdown("## Control System 240")
    gr.Markdown("La interfaz comercial se carga desde la ruta principal de este Space.")

application = gr.mount_gradio_app(fastapi_app, runtime_ui, path="/_gradio")

if __name__ == "__main__":
    uvicorn.run(
        application,
        host="0.0.0.0",
        port=int(os.getenv("PORT", "7860")),
        log_level="info",
    )
