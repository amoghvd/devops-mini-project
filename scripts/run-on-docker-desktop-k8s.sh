#!/bin/sh
# Run the Counter stack on a live cluster in Docker Desktop Kubernetes.
# First, on the laptop: Docker Desktop -> Settings -> Kubernetes ->
# tick "Enable Kubernetes" -> Apply & Restart, and wait for it to say
# "Kubernetes is running". Then run this script from the project root:
#   sh scripts/run-on-docker-desktop-k8s.sh
set -e
cd "$(dirname "$0")/.."

echo "== Using the Docker Desktop cluster =="
kubectl config use-context docker-desktop
kubectl cluster-info

echo "== Applying the manifests =="
kubectl apply -f k8s/

echo "== Waiting for the rollouts =="
kubectl rollout status deployment/counter -n simple-devops --timeout=180s
kubectl rollout status deployment/prometheus -n simple-devops --timeout=180s
kubectl rollout status deployment/grafana -n simple-devops --timeout=180s

echo "== Pods =="
kubectl get pods -n simple-devops -o wide

echo "== HPA (needs metrics-server; if it shows <unknown>, install it first) =="
kubectl get hpa -n simple-devops || true

echo "== Live checks against the running app =="
kubectl port-forward svc/counter 8080:8080 -n simple-devops >/tmp/counter-pf.log 2>&1 &
PF_PID=$!
sleep 4
curl -s http://127.0.0.1:8080/ | grep -o 'Visits: [0-9]*'
curl -s http://127.0.0.1:8080/health
curl -s http://127.0.0.1:8080/metrics | grep -E '^(visits_total|app_up)'
kill $PF_PID 2>/dev/null || true

echo "== Prometheus (port-forward 9090) =="
kubectl port-forward svc/prometheus 9090:9090 -n simple-devops >/tmp/prom-pf.log 2>&1 &
PF_PID=$!
sleep 4
curl -s 'http://127.0.0.1:9090/api/v1/query?query=app_up'
echo
kill $PF_PID 2>/dev/null || true

echo "== Done =="
echo "App:        http://counter.local/  (add '127.0.0.1 counter.local' to /etc/hosts first)"
echo "Grafana:    http://localhost:30300  (admin / admin, Counter overview)"
echo "Prometheus: http://localhost:9090  (via: kubectl port-forward svc/prometheus 9090:9090 -n simple-devops)"
echo "To tear it down: kubectl delete -f k8s/"
