FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

# Só as dependências do pyproject.toml, antes do código: mudar o código não
# reinstala tudo. O app roda da pasta (imports a partir de src. e interfaces.).
COPY pyproject.toml ./
RUN python -c "import tomllib; print('\n'.join(tomllib.load(open('pyproject.toml', 'rb'))['project']['dependencies']))" > /tmp/requirements.txt \
    && pip install --no-cache-dir -r /tmp/requirements.txt \
    && rm /tmp/requirements.txt

COPY alembic.ini ./
COPY alembic ./alembic
COPY src ./src
COPY interfaces ./interfaces
COPY scripts ./scripts

# data/ é onde os scripts de ingestão guardam downloads e cache.
RUN useradd --system --uid 10001 ff15 && install -d -o ff15 /app/data
USER ff15

EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=30s --retries=6 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"]

CMD ["python", "-m", "uvicorn", "interfaces.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
