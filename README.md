# Simple DevOps Project — Counter app, end to end

A brand-new, simple app taken all the way from a GitHub push to a
monitored Kubernetes deployment. The app is **Counter**: one Python
file, standard library only, no dependencies. It counts visits to its
home page, shows which pod served you, and exposes its own
Prometheus metrics. Nothing is reused from any earlier project.

```
GitHub push ──> GitHub Actions ──> Docker Hub ──> Kubernetes ──> Prometheus + Grafana
   (code)        (test, build,        (image)       (2 replicas,     (visits, uptime,
                  smoke, push,                    HPA, Ingress)      alerts, dashboard)
                  deploy)
Jenkinsfile does the same pipeline on a Jenkins agent.
```

## What is in this repo

| Path | What it is |
|---|---|
| `app/app.py` | The whole app: `/` (visit count), `/health`, `/api/count`, `/metrics`. Stdlib only. |
| `app/test_app.py` | 4 unit tests that start the real server and hit it over HTTP. |
| `Dockerfile` | One file in, one image out. No `pip install` step at all. |
| `docker-compose.yml` | App + Prometheus + Grafana on one machine. |
| `monitoring/prometheus.yml`, `monitoring/alerts.yml` | Scrape config + 2 alert rules (CounterDown, CounterNoVisits). |
| `monitoring/grafana/` | Provisioned Prometheus datasource + "Counter overview" dashboard. |
| `.github/workflows/ci-cd.yml` | GitHub Actions: validate → test → build + smoke → push to Docker Hub → deploy to Kubernetes. |
| `Jenkinsfile` | Same pipeline on Jenkins: Build → Test → Smoke → Push → Deploy. |
| `k8s/` | Namespace, ConfigMap, Deployment, Service, HPA, Ingress. |
| `k8s/monitoring/` | Prometheus + Grafana Deployments, Services, ConfigMaps. |
| `scripts/smoke-test.sh` | Checks `/`, `/health`, visit counting, `app_up 1` and the Prometheus query. |
| `docs/` | Submission write-up (Word + PDF). |

## Run it (laptop, Docker Desktop / minikube)

```sh
# 1. Whole stack with compose (fastest demo)
docker compose up -d --build
# App:        http://localhost:8080/
# Prometheus: http://localhost:9090   (query: visits_total, app_up)
# Grafana:    http://localhost:3000   (admin / admin, "Counter overview")

# 2. Kubernetes (minikube or any cluster)
kubectl apply -f k8s/
kubectl get pods -n simple-devops
# Grafana is a NodePort on 30300; the app is at http://counter.local/

# 3. Smoke test
sh scripts/smoke-test.sh

# 4. Live Kubernetes run (Docker Desktop, on a laptop)
# Docker Desktop -> Settings -> Kubernetes -> Enable Kubernetes,
# then from the project root:
sh scripts/run-on-docker-desktop-k8s.sh
# It applies the manifests, waits for the rollouts, checks the pods,
# curls the live app and Prometheus, and prints the URLs.
```

## Wire up CI/CD

1. Push this repo to GitHub.
2. Add Actions secrets: `DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`
   (an access token, not your password) and `KUBECONFIG` (base64 of
   a kubeconfig that can apply to the cluster).
3. In `k8s/deployment.yaml`, replace `your-dockerhub-user` with your
   Docker Hub username (CI rewrites the image line to the pushed SHA
   automatically on deploy).
4. For Jenkins, add a Docker Hub credential with ID `dockerhub` and
   run the `Jenkinsfile`. Push and deploy only run on `main`; pull
   requests only validate, test and build.

## How it was verified

- All 4 unit tests pass (0.55s). Every YAML file parses; all 13
  Kubernetes resources pass `kubeconform` schema validation.
- The stack was run end to end here (this machine cannot run Docker
  containers, so the app ran in a plain Linux namespace instead —
  same image contents, same ports): `/` counts visits (3, then 4,
  then 5 across checks), `/health` answers ok, `/metrics` reports
  `app_up 1`, and real Prometheus 3.3.1 scraped it (`app_up` and
  `visits_total` both returned through its API). `scripts/smoke-test.sh`
  passes. See `docs/` for the evidence.
- Not verified here: a real Kubernetes cluster (no cluster on this
  machine) and the GitHub Actions run (needs the repo pushed first).

## Limits, stated plainly

- Grafana ships with admin/admin — change it before any real use.
- Prometheus data in Kubernetes uses `emptyDir`, so it does not
  survive a pod restart. Use a PersistentVolumeClaim for real use.
- The HPA needs metrics-server installed in the cluster.
- The visit count lives on an `emptyDir` volume, so a pod restart
  resets that pod's count. That is fine for a demo, not for real data.
