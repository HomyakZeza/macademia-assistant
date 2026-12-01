FROM python:3.12-slim

WORKDIR /app

COPY wheels/ /app/wheels/
RUN pip install --no-cache-dir /app/wheels/*.whl

ENTRYPOINT ["python", "-m", "scores_import"]