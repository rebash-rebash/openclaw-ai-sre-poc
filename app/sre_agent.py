"""
SRE Agent Service - Uses OpenClaw for incident investigation
"""
from __future__ import annotations

import json
import logging
import os
import subprocess
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Any, Dict, List, Optional

import requests

try:
    import openclaw
    from openclaw import Client as OpenClawSDKClient
    OPENCLAW_SDK_AVAILABLE = True
except ImportError:
    openclaw = None  # type: ignore[assignment]
    OpenClawSDKClient = None  # type: ignore[assignment]
    OPENCLAW_SDK_AVAILABLE = False

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

OPENCLAW_API_KEY = os.getenv("OPENCLAW_API_KEY", "").strip()
OPENCLAW_URL = os.getenv("OPENCLAW_URL") or "https://api.openclaw.ai/v1/analyze"
OPENCLAW_PROMPT_FILE = os.getenv(
    "OPENCLAW_PROMPT_FILE",
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "openclaw-prompt.txt"))
)


@dataclass
class IncidentReport:
    """Data class for incident report"""
    timestamp: str
    cluster_name: str
    incident_type: str
    summary: str
    root_cause: str
    impact: str
    affected_services: List[str]
    recommendations: List[str]
    severity: str  # critical, high, medium, low
    metrics_snapshot: Dict[str, Any]
    logs_snippet: str
    external_analysis: Optional[Dict[str, Any]] = None


class OpenClawClient:
    """Optional OpenClaw integration client"""

    def __init__(self,
                 api_key: str = OPENCLAW_API_KEY,
                 url: str = OPENCLAW_URL,
                 prompt_file: str = OPENCLAW_PROMPT_FILE):
        self.api_key = api_key
        self.url = url
        self.prompt_file = prompt_file
        self.enabled = bool(api_key and url)

    def analyze(self, context: Dict[str, Any]) -> Dict[str, Any]:
        if not self.enabled:
            return {"enabled": False, "error": "OpenClaw disabled"}

        prompt = self._load_prompt()
        payload = {
            "prompt": prompt,
            "context": context
        }

        if OPENCLAW_SDK_AVAILABLE and OpenClawSDKClient is not None:
            try:
                client = OpenClawSDKClient(api_key=self.api_key)
                if hasattr(client, "analyze"):
                    return client.analyze(prompt=prompt, context=context)
                if hasattr(client, "request"):
                    return client.request(payload)
            except Exception as e:
                logger.warning(f"OpenClaw SDK failed: {e}")

        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            response = requests.post(self.url, json=payload, headers=headers, timeout=15)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error calling OpenClaw endpoint: {e}")
            return {"enabled": True, "error": str(e)}

    def _load_prompt(self) -> str:
        try:
            with open(self.prompt_file, "r", encoding="utf-8") as prompt_file:
                return prompt_file.read().strip()
        except Exception as e:
            logger.warning(f"Unable to read OpenClaw prompt file: {e}")
            return "You are an SRE agent. Investigate and summarize incidents."


class KubernetesInvestigator:
    """Investigates Kubernetes cluster health"""
    
    @staticmethod
    def get_pod_status() -> Dict[str, Any]:
        """Get pod status information"""
        try:
            result = subprocess.run(
                ["kubectl", "get", "pods", "-A", "-o", "json"],
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                data = json.loads(result.stdout)
                pods = data.get("items", [])
                
                status = {
                    "total": len(pods),
                    "running": 0,
                    "pending": 0,
                    "failed": 0,
                    "unknown": 0,
                    "failed_pods": []
                }
                
                for pod in pods:
                    phase = pod.get("status", {}).get("phase", "Unknown")
                    if phase == "Running":
                        status["running"] += 1
                    elif phase == "Pending":
                        status["pending"] += 1
                    elif phase == "Failed":
                        status["failed"] += 1
                        failed_info = {
                            "name": pod["metadata"]["name"],
                            "namespace": pod["metadata"]["namespace"],
                            "reason": pod.get("status", {}).get("reason", "Unknown")
                        }
                        status["failed_pods"].append(failed_info)
                    else:
                        status["unknown"] += 1
                
                return status
            return {"error": "Failed to get pod status"}
        except Exception as e:
            logger.error(f"Error getting pod status: {e}")
            return {"error": str(e)}
    
    @staticmethod
    def get_node_status() -> Dict[str, Any]:
        """Get node status information"""
        try:
            result = subprocess.run(
                ["kubectl", "get", "nodes", "-o", "json"],
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                data = json.loads(result.stdout)
                nodes = data.get("items", [])
                
                status = {
                    "total": len(nodes),
                    "ready": 0,
                    "not_ready": 0,
                    "nodes": []
                }
                
                for node in nodes:
                    node_name = node["metadata"]["name"]
                    conditions = node.get("status", {}).get("conditions", [])
                    is_ready = any(c["type"] == "Ready" and c["status"] == "True" for c in conditions)
                    
                    if is_ready:
                        status["ready"] += 1
                    else:
                        status["not_ready"] += 1
                    
                    status["nodes"].append({
                        "name": node_name,
                        "ready": is_ready,
                        "conditions": conditions
                    })
                
                return status
            return {"error": "Failed to get node status"}
        except Exception as e:
            logger.error(f"Error getting node status: {e}")
            return {"error": str(e)}
    
    @staticmethod
    def get_resource_usage() -> Dict[str, Any]:
        """Get resource usage information"""
        try:
            result = subprocess.run(
                ["kubectl", "top", "pods", "-A", "--no-headers"],
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                lines = result.stdout.strip().split("\n")
                usage = {
                    "total_cpu_m": 0,
                    "total_memory_mi": 0,
                    "pod_count": 0,
                    "high_usage_pods": []
                }
                
                for line in lines:
                    if line.strip():
                        parts = line.split()
                        if len(parts) >= 4:
                            usage["pod_count"] += 1
                            cpu = int(parts[2].replace("m", ""))
                            memory = int(parts[3].replace("Mi", ""))
                            
                            usage["total_cpu_m"] += cpu
                            usage["total_memory_mi"] += memory
                            
                            if cpu > 100 or memory > 256:
                                usage["high_usage_pods"].append({
                                    "namespace": parts[0],
                                    "pod": parts[1],
                                    "cpu_m": cpu,
                                    "memory_mi": memory
                                })
                
                return usage
            return {"error": "Failed to get resource usage"}
        except Exception as e:
            logger.error(f"Error getting resource usage: {e}")
            return {"error": str(e)}
    
    @staticmethod
    def get_deployment_status() -> Dict[str, Any]:
        """Get deployment status"""
        try:
            result = subprocess.run(
                ["kubectl", "get", "deployments", "-A", "-o", "json"],
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                data = json.loads(result.stdout)
                deployments = data.get("items", [])
                
                status = {
                    "total": len(deployments),
                    "healthy": 0,
                    "unhealthy": []
                }
                
                for dep in deployments:
                    name = dep["metadata"]["name"]
                    namespace = dep["metadata"]["namespace"]
                    spec_replicas = dep["spec"].get("replicas", 0)
                    status_replicas = dep["status"].get("replicas", 0)
                    ready_replicas = dep["status"].get("readyReplicas", 0)
                    
                    if spec_replicas == ready_replicas == status_replicas:
                        status["healthy"] += 1
                    else:
                        status["unhealthy"].append({
                            "name": name,
                            "namespace": namespace,
                            "desired": spec_replicas,
                            "ready": ready_replicas,
                            "actual": status_replicas
                        })
                
                return status
            return {"error": "Failed to get deployment status"}
        except Exception as e:
            logger.error(f"Error getting deployment status: {e}")
            return {"error": str(e)}


class PrometheusAnalyzer:
    """Analyzes Prometheus metrics"""
    
    def __init__(self, prometheus_url: str = "http://prometheus:9090"):
        self.prometheus_url = prometheus_url
    
    def query_metric(self, query: str) -> Dict[str, Any]:
        """Query Prometheus metric"""
        try:
            import requests
            response = requests.get(
                f"{self.prometheus_url}/api/v1/query",
                params={"query": query},
                timeout=5
            )
            return response.json()
        except Exception as e:
            logger.error(f"Error querying Prometheus: {e}")
            return {"error": str(e)}
    
    def get_service_latency(self) -> Dict[str, Any]:
        """Get service latency metrics"""
        try:
            result = self.query_metric("rate(payment_api_request_duration_seconds_sum[5m])")
            return {
                "metric_type": "latency",
                "data": result.get("data", {})
            }
        except Exception as e:
            logger.error(f"Error getting service latency: {e}")
            return {"error": str(e)}
    
    def get_error_rate(self) -> Dict[str, Any]:
        """Get error rate"""
        try:
            result = self.query_metric(
                "rate(payment_api_errors_total[5m])"
            )
            return {
                "metric_type": "error_rate",
                "data": result.get("data", {})
            }
        except Exception as e:
            logger.error(f"Error getting error rate: {e}")
            return {"error": str(e)}
    
    def get_active_requests(self) -> Dict[str, Any]:
        """Get active request count"""
        try:
            result = self.query_metric("payment_api_active_requests")
            return {
                "metric_type": "active_requests",
                "data": result.get("data", {})
            }
        except Exception as e:
            logger.error(f"Error getting active requests: {e}")
            return {"error": str(e)}


class SREAgent:
    """Main SRE Agent for incident investigation"""
    
    def __init__(self):
        self.k8s = KubernetesInvestigator()
        self.prometheus = PrometheusAnalyzer()
        self.openclaw = OpenClawClient()
    
    def investigate_incident(self) -> IncidentReport:
        """Investigate current cluster state for incidents"""
        logger.info("Starting incident investigation...")
        
        # Gather information
        pod_status = self.k8s.get_pod_status()
        node_status = self.k8s.get_node_status()
        resource_usage = self.k8s.get_resource_usage()
        deployment_status = self.k8s.get_deployment_status()
        
        latency = self.prometheus.get_service_latency()
        error_rate = self.prometheus.get_error_rate()
        active_requests = self.prometheus.get_active_requests()
        
        # Analyze and determine incident severity
        issues = []
        severity = "low"
        
        if pod_status.get("failed", 0) > 0:
            issues.append(f"Failed pods detected: {pod_status['failed']}")
            severity = "high" if pod_status["failed"] >= 3 else "medium"
        
        if node_status.get("not_ready", 0) > 0:
            issues.append(f"Not ready nodes: {node_status['not_ready']}")
            severity = "critical"
        
        if deployment_status.get("unhealthy"):
            unhealthy_count = len(deployment_status["unhealthy"])
            issues.append(f"Unhealthy deployments: {unhealthy_count}")
            severity = "high" if unhealthy_count >= 2 else "medium"
        
        if resource_usage.get("high_usage_pods"):
            high_cpu_count = sum(1 for p in resource_usage["high_usage_pods"] if p["cpu_m"] > 300)
            if high_cpu_count > 0:
                issues.append(f"High CPU usage detected: {high_cpu_count} pods")
        
        # Generate recommendations
        recommendations = self._generate_recommendations(
            issues, pod_status, node_status, deployment_status, resource_usage
        )
        
        # Build incident report
        report = IncidentReport(
            timestamp=datetime.utcnow().isoformat(),
            cluster_name=self._get_cluster_name(),
            incident_type=self._determine_incident_type(issues),
            summary=self._generate_summary(issues),
            root_cause=self._analyze_root_cause(pod_status, node_status, deployment_status),
            impact=self._assess_impact(pod_status, deployment_status),
            affected_services=self._get_affected_services(deployment_status),
            recommendations=recommendations,
            severity=severity,
            metrics_snapshot={
                "pod_status": pod_status,
                "node_status": node_status,
                "resource_usage": resource_usage,
                "deployment_status": deployment_status,
                "latency": latency,
                "error_rate": error_rate,
                "active_requests": active_requests,
            },
            logs_snippet=self._get_logs_snippet()
        )

        report = self._enhance_with_openclaw(
            report,
            pod_status,
            node_status,
            resource_usage,
            deployment_status,
            latency,
            error_rate,
            active_requests
        )
        
        logger.info(f"Investigation complete. Severity: {report.severity}")
        return report
    
    def _get_cluster_name(self) -> str:
        """Get cluster name"""
        try:
            result = subprocess.run(
                ["kubectl", "config", "current-context"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except:
            pass
        return "unknown-cluster"
    
    def _enhance_with_openclaw(
        self,
        report: IncidentReport,
        pod_status: Dict[str, Any],
        node_status: Dict[str, Any],
        resource_usage: Dict[str, Any],
        deployment_status: Dict[str, Any],
        latency: Dict[str, Any],
        error_rate: Dict[str, Any],
        active_requests: Dict[str, Any]
    ) -> IncidentReport:
        """Enhance the investigation with OpenClaw if configured."""
        if not self.openclaw.enabled:
            logger.info("OpenClaw integration disabled or not configured")
            return report

        analysis_context = {
            "cluster_name": report.cluster_name,
            "incident_type": report.incident_type,
            "severity": report.severity,
            "summary": report.summary,
            "root_cause": report.root_cause,
            "impact": report.impact,
            "recommendations": report.recommendations,
            "pod_status": pod_status,
            "node_status": node_status,
            "resource_usage": resource_usage,
            "deployment_status": deployment_status,
            "latency": latency,
            "error_rate": error_rate,
            "active_requests": active_requests,
            "logs_snippet": report.logs_snippet,
        }

        openclaw_result = self.openclaw.analyze(analysis_context)
        report.external_analysis = openclaw_result

        if openclaw_result.get("error"):
            logger.warning(f"OpenClaw analysis failed: {openclaw_result.get('error')}")
            return report

        analysis = openclaw_result.get("analysis") if isinstance(openclaw_result, dict) else None
        if not analysis:
            analysis = openclaw_result

        if isinstance(analysis, dict):
            report.summary = analysis.get("summary", report.summary)
            report.root_cause = analysis.get("root_cause", report.root_cause)
            report.impact = analysis.get("impact", report.impact)
            report.severity = analysis.get("severity", report.severity)
            recommendations = analysis.get("recommendations", report.recommendations)
            if isinstance(recommendations, str):
                report.recommendations = [recommendations]
            elif isinstance(recommendations, list):
                report.recommendations = recommendations

            report.metrics_snapshot["openclaw_response"] = analysis
        
        return report
    
    def _determine_incident_type(self, issues: List[str]) -> str:
        """Determine incident type from issues"""
        if any("node" in issue.lower() for issue in issues):
            return "infrastructure"
        elif any("pod" in issue.lower() or "deployment" in issue.lower() for issue in issues):
            return "application"
        elif any("cpu" in issue.lower() or "memory" in issue.lower() for issue in issues):
            return "resource_exhaustion"
        return "unknown"
    
    def _generate_summary(self, issues: List[str]) -> str:
        """Generate incident summary"""
        if not issues:
            return "No incidents detected. Cluster is healthy."
        return f"Incident detected: {'; '.join(issues)}"
    
    def _analyze_root_cause(self, pod_status, node_status, deployment_status) -> str:
        """Analyze root cause of incident"""
        causes = []
        
        if node_status.get("not_ready", 0) > 0:
            causes.append("Node availability issue - nodes are not ready")
        
        if pod_status.get("failed", 0) > 0:
            causes.append("Pod failures detected - check pod logs for details")
        
        if deployment_status.get("unhealthy"):
            causes.append("Deployment replica mismatch - deployment constraints not met")
        
        if not causes:
            causes.append("Root cause analysis in progress - check metrics for anomalies")
        
        return "; ".join(causes)
    
    def _assess_impact(self, pod_status, deployment_status) -> str:
        """Assess incident impact"""
        impact_level = "low"
        
        if pod_status.get("failed", 0) > 0:
            impact_level = "high"
        
        if deployment_status.get("unhealthy"):
            failed_replicas = sum(
                d["desired"] - d["ready"] 
                for d in deployment_status.get("unhealthy", [])
            )
            if failed_replicas > 5:
                impact_level = "severe"
            else:
                impact_level = "medium"
        
        return f"{impact_level.upper()}: Multiple services may be affected"
    
    def _get_affected_services(self, deployment_status) -> List[str]:
        """Get list of affected services"""
        services = []
        for dep in deployment_status.get("unhealthy", []):
            services.append(f"{dep['namespace']}/{dep['name']}")
        return services if services else ["all-services-monitored"]
    
    def _generate_recommendations(self, issues, pod_status, node_status, 
                                 deployment_status, resource_usage) -> List[str]:
        """Generate recommendations for resolving incident"""
        recommendations = []
        
        if node_status.get("not_ready", 0) > 0:
            recommendations.append("1. Check node health: 'kubectl describe node <node-name>'")
            recommendations.append("2. Verify node resources: 'kubectl top nodes'")
            recommendations.append("3. Check node logs if available")
        
        if pod_status.get("failed", 0) > 0:
            recommendations.append("1. Inspect failed pods: 'kubectl logs <pod-name>'")
            recommendations.append("2. Check pod events: 'kubectl describe pod <pod-name>'")
            recommendations.append("3. Review deployment configuration for issues")
        
        if deployment_status.get("unhealthy"):
            recommendations.append("1. Check deployment status: 'kubectl rollout status deployment/<name>'")
            recommendations.append("2. Review recent deployments: 'kubectl rollout history deployment/<name>'")
            recommendations.append("3. Consider rolling back if recent change: 'kubectl rollout undo'")
        
        if resource_usage.get("high_usage_pods"):
            recommendations.append("1. Monitor resource usage: 'kubectl top pods'")
            recommendations.append("2. Consider scaling up pods or nodes")
            recommendations.append("3. Review application performance and optimize")
        
        if not recommendations:
            recommendations.append("1. Continue monitoring cluster metrics")
            recommendations.append("2. Check Grafana dashboards for trends")
            recommendations.append("3. Review Prometheus alerts")
        
        return recommendations
    
    def _get_logs_snippet(self) -> str:
        """Get recent log snippet from failed pods"""
        try:
            result = subprocess.run(
                ["kubectl", "logs", "deployment/payment-api", "-n", "payment-system", "--tail=50"],
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                return result.stdout[:500]  # Return first 500 chars
        except:
            pass
        return "Log data unavailable"


def create_sre_agent() -> SREAgent:
    """Factory function to create SRE agent"""
    return SREAgent()
