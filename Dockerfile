FROM python:3.12-slim

RUN useradd --create-home app
WORKDIR /home/app/src

# Dependencies first: this layer is reused until requirements.txt changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=app agent agent
COPY --chown=app prompts prompts
COPY --chown=app data/kb.json data/kb.json
COPY --chown=app app.py .
RUN chown app /home/app/src

USER app
ENV PORT=7860 PYTHONUNBUFFERED=1 GRADIO_ANALYTICS_ENABLED=False
EXPOSE 7860
HEALTHCHECK --start-period=60s CMD python -c "import os,urllib.request as u; u.urlopen(f'http://localhost:{os.environ[\"PORT\"]}/')"
CMD ["python", "app.py"]
