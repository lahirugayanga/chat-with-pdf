FROM python:3.12-slim

WORKDIR /app

COPY requirements_docker.txt .
RUN pip install --no-cache-dir -r requirements_docker.txt

COPY . .

# Hosting platforms inject $PORT; default to 8000 for local `docker run`
ENV PORT=8000
CMD uvicorn app:app --host 0.0.0.0 --port ${PORT}