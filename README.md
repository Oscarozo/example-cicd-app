# example-cicd-app

Endpoints on port 8080:

- `GET /healthz` returns `OK`
- `GET /version` returns the contents of `version.txt`

On every push to `main`, the GitHub Actions workflow tags a new patch version,
builds the image and pushes it to ECR as `oscarozo/example-cicd-app:<tag>`.

Then, Argocd deploys the new version of the image on an EKS cluster with image-updater (see repo eks-cicd)

## How the version is set

The `version.txt` in git is only a placeholder (`v0.1.0`), used when running locally. For each release, the workflow:

1. Creates the next git tag with `scripts/git_update.sh` (e.g. `v0.1.4`).
2. Overwrites `version.txt` with that tag on the CI runner. This change is never committed.
3. Builds the image, which copies in the updated file, and pushes it with the same tag.

`GET /version` reads the file inside the running image, so it changes once the new image is deployed.

## Run locally

```bash
pip install -r requirements.txt
python app.py
```
