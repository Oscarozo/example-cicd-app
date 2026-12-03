FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py version.txt ./

# Run as a non-root user
RUN useradd --uid 10001 --no-create-home app
USER 10001

EXPOSE 8080

# --no-control-socket: the runtime admin socket isn't needed in a container,
# and the app user has no home directory to create it in.
ENTRYPOINT ["gunicorn", "--bind", "0.0.0.0:8080", "--workers", "2", "app:app"]
#ENTRYPOINT ["gunicorn", "--bind", "0.0.0.0:8080", "--workers", "2", "--no-control-socket", "app:app"]
