# example-cicd-app

A small demo shop, used to practice deployments and monitoring. Endpoints on port 8080:

| Endpoint | What it does | Expected errors |
|---|---|---|
| `POST /login` | Logs in. The only user is `demo` / `demo` | 400, 401 |
| `GET /products` | Lists the products | |
| `GET /products/<id>` | Shows one product | 404 |
| `GET /cart` | Shows the cart | |
| `POST /cart` | Adds a product, for example `{"product_id": 1, "quantity": 2}` | 400, 404, 409 (more than 10) |
| `POST /checkout` | Places the order with a simulated payment. Needs a login | 400 (empty cart), 401 |
| `GET /version` | Contents of `version.txt`: a colored page in browsers, plain text for `curl` | |
| `GET /healthz` | Returns `OK` | |

The login and the cart are kept in a signed cookie, so every pod can answer every request.

## Breaking checkout on purpose

Two environment variables help test alerts and service levels:

- `CHECKOUT_ERROR_RATE`: share of checkouts that fail with a 500, from `0` (default) to `1`
- `CHECKOUT_DELAY_MS`: extra delay for each checkout, in milliseconds (default `0`)

On every push to `main`, the GitHub Actions workflow tags a new patch version,
builds the image and pushes it to ECR as `oscarozo/example-cicd-app:<tag>`.

Then, Argocd deploys the new version of the image on an EKS cluster with image-updater (see repo eks-cicd)

## Monitoring

The image includes the New Relic APM agent, configured with `NEW_RELIC_*` environment variables (set in the `eks-cicd`
repo). Without `NEW_RELIC_LICENSE_KEY`, the app runs normally and sends nothing.

Transactions are named after the endpoint, for example `POST /checkout`. `/healthz` is left out, because health checks
would inflate the success rate.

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
python -m unittest   # tests
```
