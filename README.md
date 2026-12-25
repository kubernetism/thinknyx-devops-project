# My First Fully Structured GitOps Project 🚀

A small Flask application delivered to Kubernetes through a Git-driven CI/CD
workflow. A push to `main` builds and tests a container, publishes an image
tagged with the commit SHA, updates the production Kubernetes manifest, and
asks Argo CD to sync the application.

![GitOps project overview: application flow and technology stack](GitOps.png)

## How the delivery flow works

1. **Push code to GitHub.** The workflow runs on pushes to `main` (changes
   limited to `k8s/**` are ignored by this workflow).
2. **Build and test the app.** Docker builds the image; its test stage runs
   `pytest` and prevents the final image from being built if tests fail.
3. **Publish the image.** GitHub Actions pushes
   `safdaralishah/thinknyx-flask:<commit-sha>` to Docker Hub.
4. **Update the production manifest.** The workflow writes the new image tag
   into `k8s/production/prod/prod_deployement.yaml` and pushes that change to
   `main`.
5. **Reconcile the cluster.** A self-hosted GitHub Actions runner logs in to
   Argo CD and syncs the `flaskappproduction` application. Argo CD applies the
   desired state from Git to Kubernetes.

This makes Git the record of the intended release: the production manifest
identifies the image version that should be running.

## Application

The Python 3.13 Flask app includes:

- Home and services pages.
- A health page and `/health` endpoint.
- `/api/version`, which reports build and runtime details.
- A Linux cron expression builder at `/linux-cron-job-creator`. It generates
  cron text; it does not execute the command.

## Technology

- **Application and tests:** Python, Flask, pytest
- **Container:** Docker, published to Docker Hub
- **CI/CD:** GitHub Actions and a self-hosted runner
- **Deployment:** Kubernetes manifests reconciled by Argo CD
- **Architecture illustration:** AWS, Kubernetes, Helm, Prometheus, and Grafana

The image illustrates the wider target stack. This repository contains the app,
workflow, and Kubernetes app manifests; it does not provision AWS infrastructure
or configure Prometheus, Grafana, or Helm.

## Kubernetes manifests

- `k8s/development/dev/` — development namespace, Deployment (3 replicas), and
  NodePort Service.
- `k8s/production/prod/` — production namespace, rolling-update Deployment
  (2 replicas), and Service. The CI workflow updates the Deployment image.
- `k8s/testing/` — reserved for testing environment manifests.

## Run locally

Requires Python 3.13 or later.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
PYTHONPATH=src python -c "from thinknyx_devops_project import main; main()"
```

Open <http://localhost:8080>. Run the test suite with:

```bash
pip install -r requirements-dev.txt
PYTHONPATH=src pytest
```

## CI/CD configuration

The workflow is `.github/workflows/01_CI.yaml`. Configure these GitHub Actions
secrets before using it:

- `DOCKER_USERNAME` and `DOCKER_TOKEN` — Docker Hub authentication for image
  publishing.
- `ARGOCD_ADMIN` and `ARGOCD_PASSWORD` — Argo CD CLI login from the self-hosted
  runner.

The runner must be able to reach the configured Argo CD server and the
Kubernetes cluster. The workflow also needs permission to push the updated
production manifest to `main`.

## Repository layout

```text
.
├── .github/workflows/       # CI build, image publish, manifest update, Argo CD sync
├── k8s/
│   ├── development/dev/     # Development Kubernetes resources
│   ├── production/prod/     # Production Kubernetes resources
│   └── testing/             # Testing environment directory
├── src/thinknyx_devops_project/  # Flask application and templates
├── tests/                   # Application, build-info, and cron-builder tests
├── Dockerfile               # Test and runtime image stages
└── GitOps.png               # Project overview diagram
```

## Topics

`#DevOps` `#GitOps` `#Kubernetes` `#ArgoCD` `#GitHubActions` `#AWS`
