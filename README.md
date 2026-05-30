# OpenClaw AI SRE On-Call Engineer POC

A comprehensive Proof of Concept demonstrating an AI-powered SRE (Site Reliability Engineer) agent that investigates Kubernetes incidents in real-time.

## Overview

This POC showcases an intelligent SRE agent integrated with a monitoring stack to:
- **Investigate** Kubernetes cluster health automatically
- **Analyze** metrics and logs from multiple sources
- **Generate** incident reports with root cause analysis
- **Recommend** remediation steps

### Technology Stack

- **Kubernetes**: Kind (Kubernetes in Docker) for local cluster
- **Application**: FastAPI-based Payment API with Prometheus metrics
- **Monitoring**:
  - **Prometheus**: Metrics collection and storage
  - **Grafana**: Visualization dashboards
  - **Loki**: Centralized log aggregation
  - **Promtail**: Log shipper
- **AI/Investigation**: SRE Agent service with incident investigation capabilities

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Payment System                        │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │ Payment API  │  │  SRE Agent   │  │  Other Apps  │  │
│  │   (FastAPI)  │  │   (FastAPI)  │  │              │  │
│  └──────┬───────┘  └──────┬───────┘  └──────────────┘  │
│         │                 │        Metrics, Logs        │
└─────────┼─────────────────┼─────────────────────────────┘
          │                 │
          ▼                 ▼
┌─────────────────────────────────────────────────────────┐
│               Monitoring Stack                           │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │ Prometheus   │  │   Grafana    │  │    Loki      │  │
│  │  (Metrics)   │  │ (Dashboard)  │  │   (Logs)     │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
│                                                          │
│  ┌──────────────────────────────────────────────────┐   │
│  │           Promtail (Log Shipper)                 │   │
│  └──────────────────────────────────────────────────┘   │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites

- **Docker**: For building and running containers
- **kind**: Kubernetes in Docker (`brew install kind` or `go install sigs.k8s.io/kind@latest`)
- **kubectl**: Kubernetes CLI (`brew install kubectl`)
- **docker-compose**: For local development (optional)

### Installation & Setup

1. **Clone the repository**:
   ```bash
   cd /Users/shaik/Downloads/openclaw-ai-sre-poc
   ```

2. **Run the setup script**:
   ```bash
   ./scripts/setup.sh
   ```

   This will:
   - Create a Kind cluster with 3 nodes
   - Build Docker images for Payment API and SRE Agent
   - Deploy the complete monitoring stack
   - Set up port forwarding for easy access
   - Initialize namespaces and services

3. **Wait for deployment** (typically 2-3 minutes):
   ```bash
   kubectl get all -n payment-system
   kubectl get all -n monitoring
   ```

## Access Points

Once setup is complete, access your services:

| Service | URL | Credentials |
|---------|-----|-------------|
| **Grafana** | http://localhost:3000 | admin / admin |
| **Prometheus** | http://localhost:9090 | - |
| **Loki** | http://localhost:3100 | - |
| **Payment API** | http://localhost:8080 | - |
| **SRE Agent API** | http://localhost:8081 | - |

## Usage

### Testing the POC

Run the interactive test script:

```bash
./scripts/test.sh
```

#### Available tests:
- **1) Test Payment API** - Check payment service endpoints
- **2) Test SRE Agent** - Test investigation capabilities
- **3) Generate Load** - Send 100 requests to create metrics
- **4) Trigger Chaos** - Simulate slow/failing requests
- **5) Check Prometheus** - Query metrics directly
- **6) Show Service URLs** - Display all service URLs
- **7) Run All Tests** - Execute all tests sequentially
- **8) Exit** - Quit the test menu

### Command-line Testing

```bash
# Test specific components
./scripts/test.sh api          # Test Payment API
./scripts/test.sh agent        # Test SRE Agent
./scripts/test.sh load         # Generate load
./scripts/test.sh chaos        # Trigger chaos
./scripts/test.sh prometheus   # Check Prometheus
./scripts/test.sh all          # Run all tests
```

### API Endpoints

#### Payment API (Port 8080)

- `GET /health` - Health check
- `GET /payment` - Process payment (simulated)
- `GET /chaos` - Chaos endpoint (slow/failing requests)
- `GET /metrics` - Prometheus metrics
- `GET /info` - Service information

Example:
```bash
curl http://localhost:8080/payment | jq .
curl http://localhost:8080/metrics
```

#### SRE Agent API (Port 8081)

- `GET /health` - Health check
- `GET /investigate` - Run incident investigation
- `GET /metrics/summary` - Get metrics summary
- `GET /cluster/info` - Get cluster information

Example:
```bash
# Get cluster information
curl http://localhost:8081/cluster/info | jq .

# Run investigation
curl http://localhost:8081/investigate | jq .

# Get metrics summary
curl http://localhost:8081/metrics/summary | jq .
```

## Project Structure

```
openclaw-ai-sre-poc/
├── README.md                      # This file
├── openclaw-prompt.txt            # AI prompt/context
├── app/
│   ├── Dockerfile                 # Payment API container
│   ├── main.py                    # Payment API service
│   ├── sre_agent.py              # SRE investigation engine
│   ├── sre_api.py                # SRE API service
│   └── requirements.txt           # Python dependencies
├── k8s/
│   ├── 00-namespace.yaml         # K8s namespaces
│   ├── 10-prometheus-config.yaml # Prometheus config
│   ├── 11-prometheus.yaml        # Prometheus deployment
│   ├── 12-grafana.yaml           # Grafana deployment
│   ├── 13-loki-config.yaml       # Loki config
│   ├── 14-loki.yaml              # Loki deployment
│   ├── 15-promtail.yaml          # Promtail deployment
│   ├── deployment.yaml           # Payment API deployment
│   └── 20-sre-agent.yaml         # SRE Agent deployment
└── scripts/
    ├── setup.sh                  # Complete POC setup
    ├── cleanup.sh                # Clean up resources
    ├── test.sh                   # Testing utilities
    └── investigate.sh            # Manual investigation
```

## Key Features

### 1. **Automated Investigation**

The SRE Agent automatically investigates:
- Pod health and status
- Node availability
- Deployment replica status
- Resource utilization
- Application metrics
- Error rates and latency

### 2. **Intelligent Analysis**

Provides:
- Incident type classification
- Root cause analysis
- Impact assessment
- Severity determination
- Actionable recommendations

### 3. **Comprehensive Monitoring**

Collects metrics and logs from:
- Kubernetes API
- Application metrics (Prometheus)
- Container logs (Loki)
- System resources

### 4. **Incident Reports**

Generated reports include:
- Timestamp and cluster name
- Incident summary and type
- Root cause identification
- Impact and severity level
- Affected services
- Remediation recommendations
- Relevant metrics and logs

## Example Incident Investigation

1. **Trigger an incident**:
   ```bash
   # Scale down a deployment to create an issue
   kubectl scale deployment payment-api --replicas=0 -n payment-system
   ```

2. **Run investigation**:
   ```bash
   curl http://localhost:8081/investigate | jq .
   ```

3. **Review the report**:
   - Check cluster status
   - See root cause
   - Follow recommendations
   - Monitor in Grafana

4. **Resolve**:
   ```bash
   # Follow SRE recommendations or manually fix
   kubectl scale deployment payment-api --replicas=3 -n payment-system
   ```

## Monitoring Dashboards

### Grafana Setup

1. Open http://localhost:3000
2. Login with `admin` / `admin`
3. Add data sources:
   - **Prometheus**: http://prometheus:9090
   - **Loki**: http://loki:3100

### Create Custom Dashboards

Example queries:
- Payment API requests: `rate(payment_api_requests_total[5m])`
- Active requests: `payment_api_active_requests`
- Error rate: `rate(payment_api_errors_total[5m])`
- Request duration: `histogram_quantile(0.95, payment_api_request_duration_seconds)`

## Kubernetes Commands

### View Resources

```bash
# All resources in payment system
kubectl get all -n payment-system

# All resources in monitoring
kubectl get all -n monitoring

# View pod logs
kubectl logs -f deployment/payment-api -n payment-system
kubectl logs -f deployment/sre-agent -n payment-system

# Watch pod status
kubectl get pods -w -n payment-system
```

### Port Forwarding (Manual)

```bash
# If setup.sh port forwarding stopped
kubectl port-forward -n monitoring svc/grafana 3000:3000 &
kubectl port-forward -n monitoring svc/prometheus 9090:9090 &
kubectl port-forward -n payment-system svc/sre-agent 8081:8081 &
kubectl port-forward -n payment-system svc/payment-api 8080:80 &
```

### Debugging

```bash
# Describe pod for events/status
kubectl describe pod <pod-name> -n payment-system

# Get pod logs
kubectl logs <pod-name> -n payment-system

# Exec into pod
kubectl exec -it <pod-name> -n payment-system -- /bin/bash

# Check resource usage
kubectl top pods -n payment-system
kubectl top nodes
```

## Cleanup

To remove all resources and clean up:

```bash
./scripts/cleanup.sh
```

This will:
- Kill port forwarding processes
- Delete the Kind cluster
- Remove Docker images

## Development

### Build Images Locally

```bash
# Payment API
docker build -t payment-api:v1 app/

# SRE Agent
docker build -t sre-agent:v1 -f Dockerfile.sre-agent .
```

### Run Locally (without K8s)

```bash
# Terminal 1: Payment API
cd app
pip install -r requirements.txt
python -m uvicorn main:app --reload

# Terminal 2: SRE Agent
cd app
pip install -r requirements.txt requests
python -m uvicorn sre_api:app --port 8081 --reload
```

## Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `LOG_LEVEL` | INFO | Logging level (DEBUG, INFO, WARNING, ERROR) |
| `PROMETHEUS_URL` | http://prometheus:9090 | Prometheus endpoint |
| `LOKI_URL` | http://loki:3100 | Loki endpoint |

### Metrics Configuration

The Payment API exposes Prometheus metrics at `/metrics`:

- `payment_api_requests_total` - Total requests by method/endpoint/status
- `payment_api_request_duration_seconds` - Request duration histogram
- `payment_api_errors_total` - Total errors by endpoint/type
- `payment_api_active_requests` - Currently active requests

## Extending the POC

### Add Custom Metrics

Edit `app/main.py` and add new metrics:

```python
from prometheus_client import Counter, Histogram

my_metric = Counter('my_metric_name', 'Description')
my_metric.inc()
```

### Integrate with OpenClaw

The SRE Agent supports OpenClaw gateway integration using environment variables. Set the API key and endpoint like this:

```bash
export OPENCLAW_API_KEY="<your-gateway-api-key>"
export OPENCLAW_URL="https://api.openclaw.ai/v1/analyze"
```

The agent will use the OpenClaw SDK when available, or fall back to a generic `POST` request with `Authorization: Bearer <key>`.

If you have a Gemini key routed through the OpenClaw gateway, it should work via `OPENCLAW_URL=https://api.openclaw.ai/v1/analyze`, provided the gateway accepts bearer authentication.

### Add Custom Investigations

Extend the `SREAgent` class in `app/sre_agent.py` with custom investigation methods.

## Troubleshooting

### Port Already in Use

If ports are already in use:
```bash
# Kill existing port forwarding
pkill -f "port-forward"

# Manually forward to different ports
kubectl port-forward -n monitoring svc/grafana 3001:3000
```

### Cluster Not Starting

```bash
# Check Kind logs
kind get clusters
kind delete cluster --name openclaw-poc
./scripts/setup.sh
```

### Pods Not Ready

```bash
# Check pod status
kubectl describe pod <pod-name> -n payment-system

# Check events
kubectl get events -n payment-system

# View logs
kubectl logs <pod-name> -n payment-system
```

### Metrics Not Appearing

```bash
# Port-forward to Prometheus
kubectl port-forward -n monitoring svc/prometheus 9090:9090

# Check targets at http://localhost:9090/targets
```

## License

This is a proof of concept. License TBD.

## Support

For issues or questions, please refer to:
- Investigation logs: `kubectl logs deployment/sre-agent -n payment-system`
- Prometheus UI: http://localhost:9090
- Grafana dashboards: http://localhost:3000
