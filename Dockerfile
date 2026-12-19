FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Install security fixes published after the base image was built
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt ./
# pip isn't needed at runtime, and the libraries bundled inside it show up in vulnerability scans
RUN pip install --no-cache-dir -r requirements.txt && pip uninstall -y pip

COPY app.py version.txt ./

# Run as a non-root user
RUN useradd --uid 10001 --no-create-home app
USER 10001

EXPOSE 8080

# newrelic-admin loads the New Relic agent, then starts gunicorn. The agent is set up with NEW_RELIC_*
# environment variables, and does nothing without a license key.
# --no-control-socket: the runtime admin socket isn't needed in a container,
# and the app user has no home directory to create it in.
ENTRYPOINT ["newrelic-admin", "run-program", "gunicorn", "--bind", "0.0.0.0:8080", "--workers", "2", "--no-control-socket", "app:app"]
