#!/usr/bin/env python3
"""Build the Simple DevOps Project submission document (docx).

Aim, app, architecture, CI/CD, Docker, Kubernetes, monitoring,
verification evidence with real measured outputs, demo steps,
limitations, viva Q and A. No em dashes anywhere.
"""
import os
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BASE = os.path.expanduser("~/workspace/simple-devops-project")
OUT = os.path.join(BASE, "docs", "Simple_DevOps_Project.docx")

doc = Document()
style = doc.styles["Normal"]
style.font.name = "Calibri"
style.font.size = Pt(11)
for section in doc.sections:
    section.left_margin = Inches(0.9)
    section.right_margin = Inches(0.9)
    section.top_margin = Inches(0.8)
    section.bottom_margin = Inches(0.8)


def shade(cell, color="F2F2F2"):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tcPr.append(shd)


def add_code(text, size=8):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table.cell(0, 0)
    shade(cell)
    cell.text = ""
    for i, line in enumerate(text.rstrip("\n").split("\n")):
        p = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        run = p.add_run(line if line else " ")
        run.font.name = "Consolas"
        run.font.size = Pt(size)
    doc.add_paragraph()


def h1(text):
    doc.add_heading(text, level=1)


def h2(text):
    doc.add_heading(text, level=2)


def body(text):
    p = doc.add_paragraph(text)
    p.paragraph_format.space_after = Pt(6)
    return p


def bullets(items):
    for item in items:
        doc.add_paragraph(item, style="List Bullet")


def table(headers, rows):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = h
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = v
    doc.add_paragraph()


title = doc.add_heading("Simple DevOps Project: End-to-End CI/CD, Kubernetes and Monitoring", level=0)
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
info = doc.add_paragraph()
info.alignment = WD_ALIGN_PARAGRAPH.CENTER
info.add_run("Amogh Venkat D, Reg No. 2547211, MCA B\nSubject: DevOps\nDate: 4 December 2026\nApplication: Counter, a visit-counter web app (built new for this project)").font.size = Pt(11)

h1("1. Aim")
body("Take one small, new application from a GitHub push all the way to a monitored Kubernetes deployment: automated tests, a container image, a registry, a Kubernetes rollout with scaling, and Prometheus plus Grafana watching it. The application is Counter, written from scratch for this project: one Python file, standard library only, no dependencies. It counts visits to its home page, shows which pod served each request, and exposes its own Prometheus metrics. Keeping the app tiny means the DevOps parts, not the app, are what is being demonstrated.")

h1("2. The application")
body("Counter is a single file, app/app.py, about 100 lines. Four endpoints: / shows an HTML page with the visit count, the pod name (from the HOSTNAME environment variable, which Kubernetes sets to the pod name) and the uptime; /health answers {\"status\": \"ok\"} and is what Kubernetes probes; /api/count returns the count as JSON; /metrics returns Prometheus text with visits_total, http_requests_total, app_uptime_seconds and app_up. The count is stored in a file (VISITS_FILE, /data/visits.txt in Kubernetes) so a process restart keeps it. Four unit tests in app/test_app.py start the real server on a free port and check counting, health, metrics and the 404 case.")
with open(os.path.join(BASE, "app/app.py")) as f:
    add_code(f.read(), size=7)

h1("3. Architecture")
body("A push to main starts the pipeline. GitHub Actions tests the app, builds the image, smoke tests it, pushes it to Docker Hub and deploys it to Kubernetes. Jenkins can run the same pipeline on an agent. In the cluster the app runs as 2 replicas; a Service exposes it on 8080; an HPA scales 2 to 5 replicas on CPU; an Ingress serves it at counter.local. Prometheus scrapes the app directly on /metrics every 15 seconds and fires alerts; Grafana shows the Counter overview dashboard.")
add_code("""GitHub push --> GitHub Actions --> Docker Hub --> Kubernetes --> Prometheus + Grafana
   (code)        (test, build,        (image)       (2 replicas,     (visits, uptime,
                  smoke, push,                    HPA, Ingress)      alerts, dashboard)
                  deploy)
Jenkinsfile runs the same stages on a Jenkins agent.""")

h1("4. Repository layout")
table(["Path", "What it is"], [
    ["app/app.py", "The whole app. One file, stdlib only."],
    ["app/test_app.py", "4 unit tests against the real running server."],
    ["Dockerfile", "Builds the image. No pip install step at all."],
    ["docker-compose.yml", "App + Prometheus + Grafana on one machine."],
    ["monitoring/prometheus.yml, alerts.yml", "Scrape config and 2 alert rules (CounterDown, CounterNoVisits)."],
    ["monitoring/grafana/", "Provisioned Prometheus datasource and Counter overview dashboard."],
    [".github/workflows/ci-cd.yml", "GitHub Actions: validate, test, build, push, deploy."],
    ["Jenkinsfile", "Same pipeline on Jenkins."],
    ["k8s/", "Namespace, ConfigMap, Deployment, Service, HPA, Ingress."],
    ["k8s/monitoring/", "Prometheus and Grafana Deployments, Services, ConfigMaps."],
    ["scripts/smoke-test.sh", "Checks /, /health, counting, app_up 1 and the Prometheus query."],
])

h1("5. CI/CD")
h2("5.1 GitHub Actions")
body("Five jobs, in order. Validate: kubectl dry run of every manifest. Test: run the unit tests. Build: build the image and smoke test the running container (health, home page shows Visits:, metrics has app_up 1). Push (main only): log in to Docker Hub and push the image tagged latest and with the commit SHA. Deploy (main only): rewrite the Deployment image to the pushed SHA, apply the manifests and wait for the rollout. Pull requests only run validate, test and build, so a PR can never ship or deploy. Secrets needed: DOCKERHUB_USERNAME, DOCKERHUB_TOKEN (an access token, not the password) and KUBECONFIG (base64 of a kubeconfig).")
h2("5.2 Jenkins")
body("Same five stages on a Jenkins agent with Docker: Build, Test (unit tests), Smoke (start the image, curl /health and /, stop it), Push to Docker Hub (credential ID dockerhub), Deploy (docker compose up and curl /health).")
with open(os.path.join(BASE, ".github/workflows/ci-cd.yml")) as f:
    add_code(f.read(), size=7)

h1("6. Docker and Kubernetes")
body("The image is python:3.12-slim plus app.py. There is no dependency install step, which keeps the build fast and removes a whole class of failures. The Kubernetes manifests apply with one command: kubectl apply -f k8s/. The Deployment runs 2 replicas with liveness and readiness probes on /health, resource requests and limits, and the visit-count file on an emptyDir volume at /data. The Service exposes port 8080. The HPA scales 2 to 5 replicas to hold average CPU under 70 percent (needs metrics-server). The Ingress serves the app at counter.local. Prometheus and Grafana run in the same namespace; Grafana is a NodePort on 30300.")
with open(os.path.join(BASE, "k8s/deployment.yaml")) as f:
    add_code(f.read(), size=7)

h1("7. Monitoring")
body("The app exposes its own /metrics, so no exporter sidecar is needed: Prometheus scrapes the app directly every 15 seconds. Two alert rules: CounterDown (app_up == 0 for 1 minute, critical) and CounterNoVisits (no new visits in 10 minutes for 30 minutes, warning). Grafana is provisioned automatically with Prometheus as its datasource and the Counter overview dashboard, which shows Counter up, total visits, visits per second and HTTP requests per second. Nothing has to be clicked in the UI.")

h1("8. Verification (measured, 4 December 2026)")
body("Everything below was actually run and measured. The one exception is a real Kubernetes cluster: this machine has no cluster, so the manifests were schema-validated instead of applied, and the GitHub Actions run needs the repo pushed first.")
table(["Check", "Result"], [
    ["Unit tests (python -m unittest)", "Ran 4 tests in 0.55s, OK"],
    ["YAML parse (all manifests, compose, workflow, dashboard JSON)", "All parse, no errors"],
    ["kubeconform schema validation (13 resources, 10 files)", "Valid: 13, Invalid: 0, Errors: 0"],
    ["GET / (home page)", "200, shows Visits: 1, then 3, 4, 5 across checks"],
    ["GET /health", "200, {\"status\": \"ok\"}"],
    ["GET /api/count", "200, count rises by 1 per home-page visit"],
    ["GET /metrics", "app_up 1, visits_total 3, http_requests_total 6"],
    ["Prometheus query app_up", '{"value": [..., "1"]}'],
    ["Prometheus query visits_total", '{"value": [..., "3"]}'],
    ["Alert rules loaded", "CounterDown, CounterNoVisits"],
    ["scripts/smoke-test.sh", "SMOKE TEST PASSED"],
])
body("How the stack was run here: this machine cannot start Docker containers (its sandbox blocks the setns call Docker's runtime needs), so the app ran directly in a plain Linux namespace instead: the python:3.12-slim rootfs from the pulled image, app.py copied in, the server started on port 8080, with real Prometheus 3.3.1 scraping it. Same image contents, same ports, same checks.")

h1("9. Running the demo")
add_code("""# Fastest demo: whole stack with compose
docker compose up -d --build
# App:        http://localhost:8080/
# Prometheus: http://localhost:9090   (query: visits_total, app_up)
# Grafana:    http://localhost:3000   (admin / admin, Counter overview)

# Kubernetes (minikube or any cluster)
kubectl apply -f k8s/
kubectl get pods -n simple-devops
# Grafana on NodePort 30300; app at http://counter.local/

# Smoke test
sh scripts/smoke-test.sh""")
body("To wire up CI: push the repo to GitHub, add the three Actions secrets (DOCKERHUB_USERNAME, DOCKERHUB_TOKEN, KUBECONFIG), replace your-dockerhub-user in k8s/deployment.yaml with your Docker Hub username, and push to main. For Jenkins, add a Docker Hub credential with ID dockerhub and run the Jenkinsfile.")

h1("10. Limitations")
bullets([
    "No real Kubernetes cluster was available on this machine, so the manifests are schema-validated (kubeconform, 13/13 valid) but not applied to a live cluster. The GitHub Actions workflow has not run yet; it runs on GitHub runners, where Docker works.",
    "Grafana ships with admin/admin. Change it before any real use.",
    "Prometheus data in Kubernetes uses emptyDir, so it does not survive a pod restart. Use a PersistentVolumeClaim for real use.",
    "The HPA needs metrics-server installed in the cluster.",
    "The visit count lives on an emptyDir volume, so a pod restart resets that pod's count. Fine for a demo, not for real data.",
])

h1("11. Viva questions and answers")
table(["Question", "Answer"], [
    ["Why is the app so small?", "So the DevOps parts are the project, not the app. One file, no dependencies, so the build cannot fail on installs and every pipeline stage is about the pipeline."],
    ["Why does the app expose /metrics itself instead of a sidecar?", "A sidecar makes sense when the app cannot be changed. This app was written for the project, so building the endpoint in is simpler: one container per pod, one port, nothing extra to run."],
    ["How does the pipeline stop a bad change from deploying?", "Pull requests only validate, test and build. Push and deploy run on main only, and deploy waits for the rollout to succeed. The smoke test also fails the build if /health or / does not answer."],
    ["What does the HPA scale on, and what does it need?", "Average CPU utilisation, target 70 percent, between 2 and 5 replicas. It needs metrics-server in the cluster."],
    ["What happens when the app stops answering?", "The liveness probe fails and Kubernetes restarts the container; the readiness probe drops it from the Service meanwhile; Prometheus fires the CounterDown alert after 1 minute."],
    ["How do you know the count works across the replicas?", "Each pod keeps its own count file on its own emptyDir volume, and the home page shows which pod served you, so you can watch the count rise on each pod. A shared count would need a database, which is out of scope for this demo."],
    ["Where do secrets live?", "Docker Hub credentials are Actions secrets or a Jenkins credential, and the kubeconfig is an Actions secret. The app itself needs no secrets at all."],
])

doc.save(OUT)
print("saved", OUT)
