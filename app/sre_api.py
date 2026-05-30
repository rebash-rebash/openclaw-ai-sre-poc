"""
SRE Agent API Service - FastAPI wrapper for incident investigation
"""
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import json
import logging
from datetime import datetime
from sre_agent import create_sre_agent, IncidentReport

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="SRE Agent API", version="1.0.0")

# Initialize SRE agent
sre_agent = create_sre_agent()

# Response models
class HealthResponse(BaseModel):
    status: str
    timestamp: str

class IncidentReportResponse(BaseModel):
    status: str
    report: dict
    timestamp: str


@app.get("/health")
async def health():
    """Health check endpoint"""
    return HealthResponse(
        status="healthy",
        timestamp=datetime.utcnow().isoformat()
    )


@app.get("/investigate", response_class=JSONResponse)
async def investigate():
    """Investigate current cluster state for incidents"""
    try:
        logger.info("Received investigation request")
        report = sre_agent.investigate_incident()
        
        # Convert dataclass to dict, handling nested objects
        report_dict = _incident_report_to_dict(report)
        
        return JSONResponse({
            "status": "success",
            "data": report_dict,
            "timestamp": datetime.utcnow().isoformat()
        })
    except Exception as e:
        logger.error(f"Error during investigation: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Investigation failed: {str(e)}"
        )


@app.get("/metrics/summary", response_class=JSONResponse)
async def metrics_summary():
    """Get summary of key metrics"""
    try:
        logger.info("Metrics summary requested")
        
        # Get current status
        pod_status = sre_agent.k8s.get_pod_status()
        node_status = sre_agent.k8s.get_node_status()
        resource_usage = sre_agent.k8s.get_resource_usage()
        deployment_status = sre_agent.k8s.get_deployment_status()
        
        return JSONResponse({
            "status": "success",
            "metrics": {
                "pods": pod_status,
                "nodes": node_status,
                "resources": resource_usage,
                "deployments": deployment_status
            },
            "timestamp": datetime.utcnow().isoformat()
        })
    except Exception as e:
        logger.error(f"Error getting metrics summary: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get metrics: {str(e)}"
        )


@app.get("/cluster/info", response_class=JSONResponse)
async def cluster_info():
    """Get cluster information"""
    try:
        logger.info("Cluster info requested")
        
        return JSONResponse({
            "status": "success",
            "cluster": {
                "name": sre_agent._get_cluster_name(),
                "agent_version": "1.0.0",
                "supported_monitoring": [
                    "Prometheus",
                    "Loki",
                    "Grafana"
                ],
                "supported_integrations": [
                    "OpenClaw"
                ],
                "openclaw_enabled": sre_agent.openclaw.enabled,
                "investigation_capabilities": [
                    "pod_status",
                    "node_health",
                    "resource_utilization",
                    "deployment_status",
                    "service_latency",
                    "error_rates"
                ]
            },
            "timestamp": datetime.utcnow().isoformat()
        })
    except Exception as e:
        logger.error(f"Error getting cluster info: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get cluster info: {str(e)}"
        )


def _incident_report_to_dict(report: IncidentReport) -> dict:
    """Convert IncidentReport dataclass to dictionary"""
    return {
        "timestamp": report.timestamp,
        "cluster_name": report.cluster_name,
        "incident_type": report.incident_type,
        "severity": report.severity,
        "summary": report.summary,
        "root_cause": report.root_cause,
        "impact": report.impact,
        "affected_services": report.affected_services,
        "recommendations": report.recommendations,
        "metrics_snapshot": report.metrics_snapshot,
        "logs_snippet": report.logs_snippet
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8081)
