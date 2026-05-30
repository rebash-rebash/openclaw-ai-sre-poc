# API & Architecture Documentation

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      Payment System Namespace                    │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────────────┐      ┌──────────────────────┐        │
│  │   Payment API        │      │    SRE Agent API     │        │
│  │  (FastAPI Service)   │      │  (Investigation)     │        │
│  │                      │      │                      │        │
│  │  Endpoints:          │      │  Endpoints:          │        │
│  │  - /payment          │      │  - /investigate      │        │
│  │  - /chaos            │      │  - /cluster/info     │        │
│  │  - /health           │      │  - /metrics/summary  │        │
│  │  - /metrics          │      │  - /health           │        │
│  └────────┬─────────────┘      └──────────┬───────────┘        │
│           │                               │                    │
│           │ Prometheus Protocol           │                    │
│           └─────────────────────┬─────────┘                    │
│                                 │                               │
└─────────────────────────────────┼───────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Monitoring Stack Namespace                    │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────────────┐  ┌──────────────────────┐            │
│  │    Prometheus        │  │      Grafana         │            │
│  │  (Time Series DB)    │  │    (Dashboards)      │            │
│  │                      │  │                      │            │
│  │  - Metrics Storage   │  │  - Visualizations    │            │
│  │  - Queries           │  │  - Datasources:      │            │
│  │  - Scraping          │  │    * Prometheus      │            │
│  └──────────────────────┘  │    * Loki            │            │
│                             └──────────────────────┘            │
│                                                                  │
│  ┌──────────────────────┐  ┌──────────────────────┐            │
│  │       Loki           │  │     Promtail         │            │
│  │   (Log Aggregator)   │  │   (Log Shipper)      │            │
│  │                      │  │                      │            │
│  │  - Log Storage       │  │  - Scrapes Logs      │            │
│  │  - Query API         │  │  - Forwards to Loki  │            │
│  │  - IndexDB           │  │  - DaemonSet         │            │
│  └──────────────────────┘  └──────────────────────┘            │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘

                              ▲
                              │ Kubernetes API
                              │ Logs, Events, Resources
                              │
┌─────────────────────────────────────────────────────────────────┐
│                    Kubernetes Cluster (Kind)                     │
│                                                                  │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  Control Plane                                          │   │
│  │  - API Server                                           │   │
│  │  - Etcd                                                 │   │
│  │  - Scheduler                                            │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                  │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────┐  │
│  │   Worker Node 1  │  │   Worker Node 2  │  │ Worker Node 3│  │
│  │                  │  │                  │  │              │  │
│  │  - Pods          │  │  - Pods          │  │  - Pods      │  │
│  │  - Kubelet       │  │  - Kubelet       │  │  - Kubelet   │  │
│  │  - Container     │  │  - Container     │  │  - Container │  │
│  └──────────────────┘  └──────────────────┘  └──────────────┘  │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

## Data Flow

```
1. METRICS COLLECTION
   ┌─────────────────────────┐
   │   Payment API Pod       │
   │   (Exports Metrics)     │
   └────────────┬────────────┘
                │ HTTP /metrics
                ▼
   ┌─────────────────────────┐
   │  Prometheus Scraper     │
   │  (Every 15 seconds)     │
   └────────────┬────────────┘
                │
                ▼
   ┌─────────────────────────┐
   │  Prometheus Time DB     │
   │  (Stores Metrics)       │
   └─────────────────────────┘

2. LOG COLLECTION
   ┌─────────────────────────┐
   │  Container Logs         │
   │  (/var/log/pods/...)    │
   └────────────┬────────────┘
                │
                ▼
   ┌─────────────────────────┐
   │  Promtail DaemonSet     │
   │  (Watches Logs)         │
   └────────────┬────────────┘
                │ HTTP POST
                ▼
   ┌─────────────────────────┐
   │  Loki API               │
   │  (/loki/api/v1/push)    │
   └────────────┬────────────┘
                │
                ▼
   ┌─────────────────────────┐
   │  Loki Storage           │
   │  (Stores Logs)          │
   └─────────────────────────┘

3. INVESTIGATION FLOW
   ┌─────────────────────────┐
   │  SRE Agent API          │
   │  /investigate endpoint  │
   └────────────┬────────────┘
                │
                ├─────────────────────────┬──────────────────────────┐
                ▼                         ▼                          ▼
   ┌──────────────────────┐  ┌──────────────────────┐  ┌─────────────────┐
   │ Kubernetes API       │  │ Prometheus API       │  │ Loki API        │
   │ - Pod Status         │  │ - Metrics Query      │  │ - Log Query     │
   │ - Node Status        │  │ - Error Rates        │  │ - Error Logs    │
   │ - Events             │  │ - Latency            │  │ - App Logs      │
   └──────────┬───────────┘  └──────────┬───────────┘  └────────┬────────┘
              │                         │                        │
              └─────────────────────────┼────────────────────────┘
                                        │
                                        ▼
                        ┌──────────────────────────────┐
                        │  Analysis Engine             │
                        │  - Correlate Data            │
                        │  - Identify Root Cause       │
                        │  - Assess Impact             │
                        │  - Generate Recommendations  │
                        └──────────────┬───────────────┘
                                       │
                                       ▼
                        ┌──────────────────────────────┐
                        │  Incident Report             │
                        │  - Summary                   │
                        │  - Root Cause                │
                        │  - Impact                    │
                        │  - Recommendations           │
                        └──────────────────────────────┘
```

## API Documentation

### Payment API

**Base URL**: `http://localhost:8080`

#### 1. Health Check
```
GET /health

Response:
{
  "status": "ok",
  "timestamp": "2024-01-01T12:00:00.000Z"
}
```

#### 2. Process Payment
```
GET /payment

Response:
{
  "status": "success",
  "timestamp": "2024-01-01T12:00:00.000Z"
}
```

#### 3. Chaos Endpoint
Simulates slow/failing requests for testing.
```
GET /chaos

Response:
{
  "status": "slow but recovered",
  "timestamp": "2024-01-01T12:00:00.000Z"
}
```

#### 4. Metrics
Prometheus format metrics.
```
GET /metrics

Response:
# HELP payment_api_requests_total Total requests to payment API
# TYPE payment_api_requests_total counter
payment_api_requests_total{method="GET",endpoint="/payment",status="200"} 1234.0
...
```

#### 5. Service Info
```
GET /info

Response:
{
  "service": "payment-api",
  "version": "1.0.0",
  "timestamp": "2024-01-01T12:00:00.000Z"
}
```

---

### SRE Agent API

**Base URL**: `http://localhost:8081`

#### 1. Health Check
```
GET /health

Response:
{
  "status": "healthy",
  "timestamp": "2024-01-01T12:00:00.000Z"
}
```

#### 2. Investigate Current Cluster
Returns comprehensive incident investigation results.
```
GET /investigate

Response:
{
  "status": "success",
  "data": {
    "timestamp": "2024-01-01T12:00:00.000Z",
    "cluster_name": "kind-openclaw-poc",
    "incident_type": "application|infrastructure|resource_exhaustion|unknown",
    "severity": "low|medium|high|critical",
    "summary": "Incident detected: Failed pods detected: 2",
    "root_cause": "Pod failures detected - check pod logs for details",
    "impact": "MEDIUM: Multiple services may be affected",
    "affected_services": [
      "payment-system/payment-api"
    ],
    "recommendations": [
      "1. Inspect failed pods: 'kubectl logs <pod-name>'",
      "2. Check pod events: 'kubectl describe pod <pod-name>'",
      "3. Review deployment configuration for issues"
    ],
    "metrics_snapshot": {
      "pod_status": {
        "total": 3,
        "running": 1,
        "pending": 0,
        "failed": 2,
        "unknown": 0,
        "failed_pods": [
          {
            "name": "payment-api-xxx",
            "namespace": "payment-system",
            "reason": "CrashLoopBackOff"
          }
        ]
      },
      "node_status": {...},
      "resource_usage": {...},
      "deployment_status": {...}
    },
    "logs_snippet": "..."
  },
  "timestamp": "2024-01-01T12:00:00.000Z"
}
```

#### 3. Get Metrics Summary
```
GET /metrics/summary

Response:
{
  "status": "success",
  "metrics": {
    "pods": {
      "total": 9,
      "running": 9,
      "pending": 0,
      "failed": 0,
      "unknown": 0
    },
    "nodes": {
      "total": 3,
      "ready": 3,
      "not_ready": 0,
      "nodes": [...]
    },
    "resources": {
      "total_cpu_m": 450,
      "total_memory_mi": 1024,
      "pod_count": 9,
      "high_usage_pods": []
    },
    "deployments": {
      "total": 3,
      "healthy": 3,
      "unhealthy": []
    }
  },
  "timestamp": "2024-01-01T12:00:00.000Z"
}
```

#### 4. Get Cluster Information
```
GET /cluster/info

Response:
{
  "status": "success",
  "cluster": {
    "name": "kind-openclaw-poc",
    "agent_version": "1.0.0",
    "supported_monitoring": [
      "Prometheus",
      "Loki",
      "Grafana"
    ],
    "investigation_capabilities": [
      "pod_status",
      "node_health",
      "resource_utilization",
      "deployment_status",
      "service_latency",
      "error_rates"
    ]
  },
  "timestamp": "2024-01-01T12:00:00.000Z"
}
```

---

## Prometheus Metrics Reference

### Payment API Metrics

| Metric | Type | Labels | Description |
|--------|------|--------|-------------|
| `payment_api_requests_total` | Counter | `method`, `endpoint`, `status` | Total requests |
| `payment_api_request_duration_seconds` | Histogram | `endpoint` | Request duration |
| `payment_api_errors_total` | Counter | `endpoint`, `error_type` | Total errors |
| `payment_api_active_requests` | Gauge | - | Currently active requests |

### Example Queries

```prometheus
# Request rate (5-minute window)
rate(payment_api_requests_total[5m])

# Error rate
rate(payment_api_errors_total[5m])

# 95th percentile latency
histogram_quantile(0.95, payment_api_request_duration_seconds)

# Active requests
payment_api_active_requests

# Success rate
rate(payment_api_requests_total{status="200"}[5m])

# Requests by endpoint
rate(payment_api_requests_total[5m]) by (endpoint)
```

---

## Investigation Process

The SRE Agent follows this investigation workflow:

```
1. DATA COLLECTION (in parallel)
   ├─ Pod Status (kubectl get pods)
   ├─ Node Status (kubectl get nodes)
   ├─ Resource Usage (kubectl top)
   ├─ Deployment Status (kubectl get deployments)
   ├─ Prometheus Metrics (latency, error rate)
   └─ Application Logs (kubernetes logs)

2. ANALYSIS
   ├─ Identify Issues
   │  ├─ Failed pods?
   │  ├─ Not ready nodes?
   │  ├─ Unhealthy deployments?
   │  ├─ High resource usage?
   │  └─ Elevated error rate?
   │
   ├─ Determine Incident Type
   │  ├─ Infrastructure (node issues)
   │  ├─ Application (pod/deployment issues)
   │  ├─ Resource Exhaustion (CPU/memory)
   │  └─ Unknown
   │
   └─ Assess Severity
      ├─ Critical (nodes down)
      ├─ High (multiple failed pods)
      ├─ Medium (some services affected)
      └─ Low (minor issues, self-healing)

3. ROOT CAUSE ANALYSIS
   ├─ Correlate metrics with logs
   ├─ Identify patterns
   ├─ Trace failure chains
   └─ Determine primary cause

4. IMPACT ASSESSMENT
   ├─ Service availability
   ├─ User impact
   ├─ Data consistency
   └─ Revenue impact (if applicable)

5. RECOMMENDATION GENERATION
   ├─ Immediate actions
   ├─ Investigation steps
   ├─ Long-term fixes
   └─ Prevention measures

6. REPORT GENERATION
   └─ Structured incident report
```

---

## Integration Points

### Kubernetes API
- Monitors pod/node status
- Tracks deployment replicas
- Observes events
- Gathers resource constraints

### Prometheus
- Queries application metrics
- Calculates error rates
- Measures latency
- Tracks resource usage

### Loki
- Retrieves container logs
- Searches for errors
- Analyzes failure messages
- Traces request flows

---

## Performance Characteristics

| Operation | Typical Duration |
|-----------|------------------|
| Pod status check | < 1s |
| Node status check | < 1s |
| Resource usage query | 2-3s |
| Deployment status | < 1s |
| Prometheus query | 1-5s |
| Full investigation | 10-30s |

---

## Security Considerations

1. **RBAC**: SRE Agent uses ServiceAccount with minimal required permissions
2. **Network**: Services communicate via internal cluster network
3. **Credentials**: Kubernetes API credentials managed by ServiceAccount
4. **Logs**: May contain sensitive information - use RBAC to restrict access
5. **Metrics**: Prometheus and Loki are not exposed outside cluster by default

---

## Troubleshooting

### Investigation Fails
- Check SRE Agent logs: `kubectl logs deployment/sre-agent -n payment-system`
- Verify Prometheus connectivity: `curl http://prometheus:9090/api/v1/query?query=up`
- Check RBAC permissions: `kubectl describe sa sre-agent -n payment-system`

### Missing Metrics
- Verify Payment API is running and exporting metrics
- Check Prometheus scrape targets: http://localhost:9090/targets
- Verify annotations on pods for scraping

### Slow Investigations
- Monitor Prometheus query performance
- Check Kubernetes API responsiveness
- Scale monitoring components if needed

