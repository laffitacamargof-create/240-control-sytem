FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=7860 CS240_AUTH_REQUIRED=1 SUPABASE_URL=https://mpejkdzuofwsbdjitonr.supabase.co SUPABASE_PUBLISHABLE_KEY=sb_publishable_aDCI79qJNnOcMXd9fSXBbg_rYAKYV9d
RUN apt-get update && apt-get install -y --no-install-recommends mdbtools ca-certificates \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY static ./static
COPY data.CAB ./data.CAB
EXPOSE 7860
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","7860"]