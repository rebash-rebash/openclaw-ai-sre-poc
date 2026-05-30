# 🚀 OpenClaw AI SRE POC - Quick Start

Fastest way to get the POC running!

## Option 1: Kubernetes Setup (Recommended) ⭐

### Requirements
- Docker
- kind (Kubernetes in Docker)
- kubectl
- 5+ GB disk space
- 3+ minutes

### One-liner Setup

```bash
./scripts/setup.sh
```

That's it! The script will:
- Create a Kind cluster with 3 nodes
- Build Docker images
- Deploy all monitoring services
- Set up port forwarding

### Next Steps
Once setup is complete (you'll see the access info):

1. **Open Grafana**: http://localhost:3000
   - Login: admin/admin
   
2. **Open Prometheus**: http://localhost:9090

3. **Test the POC**:
   ```bash
   ./scripts/test.sh
   ```

4. **Run investigation**:
   ```bash
   curl http://localhost:8081/investigate | jq .
   ```

---

## Option 2: Local Docker Compose (Quick Testing) 🐳

### Requirements
- Docker
- docker-compose

### Start

```bash
./scripts/local-start.sh
```

Or use the Makefile:
```bash
make local-start
```

Access services:
- Grafana: http://localhost:3000
- Prometheus: http://localhost:9090
- Payment API: http://localhost:8080
- SRE Agent: http://localhost:8081

### Stop

```bash
docker-compose down
```

---

## Using Make Commands (All-in-One)

```bash
# View all available commands
make help

# Setup K8s environment
make setup

# Run tests
make test

# View logs
make logs

# Run investigation
make investigate

# Cleanup
make cleanup
```

---

## For Development 👨‍💻

### Local Python Development

```bash
# Install dependencies
pip install -r app/requirements.txt requests

# Run Payment API
cd app
python -m uvicorn main:app --reload

# In another terminal, run SRE Agent
python -m uvicorn sre_api:app --port 8081 --reload
```

### Build Images

```bash
make build
```

---

## Quick Tests

### Test Payment API
```bash
curl http://localhost:8080/payment
curl http://localhost:8080/health
curl http://localhost:8080/metrics
```

### Test SRE Agent
```bash
curl http://localhost:8081/health
curl http://localhost:8081/cluster/info
curl http://localhost:8081/investigate
```

### Generate Load
```bash
./scripts/test.sh load
```

---

## Troubleshooting

### Port Already in Use
```bash
# Kill existing processes
pkill -f "port-forward"
lsof -i :3000  # Check what's using port 3000
```

### Can't Connect to Services
```bash
# Check pod status
kubectl get pods -A

# Check logs
kubectl logs deployment/sre-agent -n payment-system
```

### Restart Everything
```bash
make cleanup
make setup
```

---

## Project Structure

```
.
├── app/                    # Application code
│   ├── main.py            # Payment API
│   ├── sre_agent.py       # SRE investigation engine
│   ├── sre_api.py         # SRE API
│   └── requirements.txt    # Dependencies
├── k8s/                    # Kubernetes manifests
│   ├── deployment.yaml     # Payment API
│   ├── 11-prometheus.yaml  # Prometheus
│   ├── 12-grafana.yaml     # Grafana
│   └── ...
├── scripts/
│   ├── setup.sh            # Complete setup
│   ├── cleanup.sh          # Cleanup
│   ├── test.sh             # Testing
│   └── local-start.sh      # Docker Compose
├── docker-compose.yml      # Local dev setup
├── Makefile                # Helper commands
└── README.md               # Full documentation
```

---

## Next Steps

1. ✅ Run setup.sh
2. 📊 Open Grafana at http://localhost:3000
3. 🧪 Run tests with `./scripts/test.sh`
4. 🔍 Trigger investigation with `curl http://localhost:8081/investigate`
5. 📖 Read README.md for detailed documentation

---

## Getting Help

- Check logs: `kubectl logs -f deployment/sre-agent -n payment-system`
- Read README: `cat README.md`
- View Prometheus targets: http://localhost:9090/targets
- Check Grafana: http://localhost:3000

---

**Happy investigating! 🎉**
