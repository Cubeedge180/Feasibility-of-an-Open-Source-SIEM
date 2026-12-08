FROM python:3.12.16-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016

WORKDIR /app
COPY ingest/requirements.txt ingest/requirements.txt
RUN pip install --no-cache-dir -r ingest/requirements.txt
COPY ingest/ ingest/
COPY db/ db/
COPY detect/ detect/
COPY normalize/ normalize/

RUN useradd --create-home --uid 10001 siem
USER siem

EXPOSE 8000
CMD ["uvicorn", "ingest.app:app", "--host", "0.0.0.0", "--port", "8000"]
