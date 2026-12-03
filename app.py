from pathlib import Path

from flask import Flask, Response

app = Flask(__name__)

VERSION_FILE = Path(__file__).parent / "version.txt"


@app.get("/healthz")
def get_health():
    return Response("OK", mimetype="text/plain")


@app.get("/version")
def get_version():
    try:
        data = VERSION_FILE.read_text()
    except OSError as err:
        return Response(f"Error reading file: {err}", status=500, mimetype="text/plain")
    return Response(data, mimetype="text/plain")


if __name__ == "__main__":
    # Local development only; the container runs gunicorn.
    print("Server starting on :8080")
    app.run(host="0.0.0.0", port=8080)
