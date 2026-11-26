# MindMate container (works on Render and Hugging Face Spaces). Build from the repo root:
#   docker build -f app/Dockerfile .
# Render: Dockerfile Path ./app/Dockerfile, env PORT=7860.
# Runs as user 1000 (needed on HF; harmless elsewhere) so the app can write retrieval/index/.
FROM python:3.11-slim

RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH \
    PYTHONUNBUFFERED=1
WORKDIR /home/user/app

COPY --chown=user requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

COPY --chown=user . .

# Build the retrieval index INTO the image (retrieval/index/ is not in git).
# Free hosts wipe the disk when the app sleeps, so without this every cold start would rebuild it.
# If retrieval isn't ready yet, the build still succeeds and the index is built at startup instead.
RUN python -c "from retrieval.src.retrieve import retrieve; retrieve('hello'); print('retrieval index built into image')" \
    || echo "retrieval warm-up skipped at build time"

EXPOSE 7860
CMD ["uvicorn", "app.server:app", "--host", "0.0.0.0", "--port", "7860"]
