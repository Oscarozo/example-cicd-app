# example-cicd-app

Python (Flask) version of app-lesson-268.

Endpoints on port 8080:

- `GET /healthz` returns `OK`
- `GET /version` returns the contents of `version.txt`

On every push to `main`, the GitHub Actions workflow tags a new patch version,
builds the image and pushes it to ECR as `oscarozo/example-cicd-app:<tag>`.

Run locally:

```bash
pip install -r requirements.txt
python app.py
```
