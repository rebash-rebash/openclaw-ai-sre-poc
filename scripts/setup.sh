#!/bin/bash

# OpenClaw AI SRE POC Setup Script
# This script sets up the complete POC environment

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
CLUSTER_NAME="openclaw-poc"
REGISTRY_PORT=5001

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check prerequisites
check_prerequisites() {
    log_info "Checking prerequisites..."
    
    local missing_tools=()
    
    for tool in kind kubectl docker docker-compose; do
        if ! command -v "$tool" &> /dev/null; then
            missing_tools+=("$tool")
        fi
    done
    
    if [ ${#missing_tools[@]} -ne 0 ]; then
        log_error "Missing required tools: ${missing_tools[*]}"
        log_info "Please install the missing tools and try again"
        exit 1
    fi
    
    log_info "All prerequisites met"
}

# Create Kind cluster
create_kind_cluster() {
    log_info "Creating Kind cluster: $CLUSTER_NAME"
    
    if kind get clusters | grep -q "^$CLUSTER_NAME$"; then
        log_warn "Cluster $CLUSTER_NAME already exists"
        return 0
    fi
    
    # Create Kind cluster with port mappings
    kind create cluster \
        --name "$CLUSTER_NAME" \
        --config - <<EOF
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
nodes:
  - role: control-plane
    extraPortMappings:
      - containerPort: 80
        hostPort: 80
        protocol: TCP
      - containerPort: 443
        hostPort: 443
        protocol: TCP
      - containerPort: 30300
        hostPort: 30300
        protocol: TCP
  - role: worker
  - role: worker
EOF
    
    log_info "Kind cluster created successfully"
    
    # Set kubectl context
    kubectl cluster-info --context "kind-$CLUSTER_NAME"
    log_info "kubectl context set to kind-$CLUSTER_NAME"
}

# Build Docker images
build_images() {
    log_info "Building Docker images..."
    
    # Build payment-api image
    log_info "Building payment-api image..."
    docker build -t payment-api:v1 "$PROJECT_ROOT/app" -f "$PROJECT_ROOT/app/Dockerfile"
    
    # Build sre-agent image
    log_info "Building sre-agent image..."
    docker build -t sre-agent:v1 "$PROJECT_ROOT/app" -f "$PROJECT_ROOT/app/Dockerfile.sre-agent"
    
    log_info "Images built successfully"
}

# Load images into Kind cluster
load_images_to_kind() {
    log_info "Loading images into Kind cluster..."
    
    kind load docker-image payment-api:v1 --name "$CLUSTER_NAME"
    kind load docker-image sre-agent:v1 --name "$CLUSTER_NAME"
    
    log_info "Images loaded successfully"
}

# Deploy applications
deploy_applications() {
    log_info "Deploying applications..."
    
    # Create namespaces
    kubectl apply -f "$PROJECT_ROOT/k8s/00-namespace.yaml"
    
    # Deploy monitoring stack
    log_info "Deploying monitoring stack..."
    kubectl apply -f "$PROJECT_ROOT/k8s/10-prometheus-config.yaml"
    kubectl apply -f "$PROJECT_ROOT/k8s/11-prometheus.yaml"
    kubectl apply -f "$PROJECT_ROOT/k8s/12-grafana.yaml"
    kubectl apply -f "$PROJECT_ROOT/k8s/13-loki-config.yaml"
    kubectl apply -f "$PROJECT_ROOT/k8s/14-loki.yaml"
    kubectl apply -f "$PROJECT_ROOT/k8s/15-promtail.yaml"
    
    log_info "Waiting for monitoring stack to be ready..."
    kubectl wait --for=condition=available --timeout=300s deployment/prometheus -n monitoring || true
    kubectl wait --for=condition=available --timeout=300s deployment/grafana -n monitoring || true
    kubectl wait --for=condition=available --timeout=300s deployment/loki -n monitoring || true
    
    # Deploy payment API
    log_info "Deploying payment API..."
    kubectl apply -f "$PROJECT_ROOT/k8s/deployment.yaml"
    
    log_info "Waiting for payment API to be ready..."
    kubectl wait --for=condition=available --timeout=300s deployment/payment-api -n payment-system || true
    
    # Deploy SRE agent
    log_info "Deploying SRE agent..."
    kubectl apply -f "$PROJECT_ROOT/k8s/20-sre-agent.yaml"
    
    log_info "Waiting for SRE agent to be ready..."
    kubectl wait --for=condition=available --timeout=300s deployment/sre-agent -n payment-system || true
    
    log_info "All applications deployed successfully"
}

# Port forward services
setup_port_forwarding() {
    log_info "Setting up port forwarding (in background)..."
    
    # Grafana
    kubectl port-forward -n monitoring svc/grafana 3000:3000 &
    local grafana_pid=$!
    echo $grafana_pid > /tmp/grafana-pf.pid
    
    # Prometheus
    kubectl port-forward -n monitoring svc/prometheus 9090:9090 &
    local prometheus_pid=$!
    echo $prometheus_pid > /tmp/prometheus-pf.pid
    
    # Loki
    kubectl port-forward -n monitoring svc/loki 3100:3100 &
    local loki_pid=$!
    echo $loki_pid > /tmp/loki-pf.pid
    
    # SRE Agent
    kubectl port-forward -n payment-system svc/sre-agent 8081:8081 &
    local sre_pid=$!
    echo $sre_pid > /tmp/sre-agent-pf.pid
    
    # Payment API
    kubectl port-forward -n payment-system svc/payment-api 8080:80 &
    local api_pid=$!
    echo $api_pid > /tmp/payment-api-pf.pid
    
    sleep 2
    log_info "Port forwarding set up"
}

# Display access information
show_access_info() {
    log_info "========================================"
    log_info "POC Setup Complete!"
    log_info "========================================"
    log_info ""
    log_info "Access your services:"
    log_info "  Grafana (dashboards):     http://localhost:3000"
    log_info "    - Username: admin"
    log_info "    - Password: admin"
    log_info ""
    log_info "  Prometheus (metrics):     http://localhost:9090"
    log_info "  Loki (logs):              http://localhost:3100"
    log_info "  SRE Agent API:            http://localhost:8081"
    log_info "  Payment API:              http://localhost:8080"
    log_info ""
    log_info "Useful kubectl commands:"
    log_info "  kubectl get all -n payment-system"
    log_info "  kubectl get all -n monitoring"
    log_info "  kubectl logs -f deployment/payment-api -n payment-system"
    log_info "  kubectl logs -f deployment/sre-agent -n payment-system"
    log_info ""
    log_info "Manual port forwarding (if needed):"
    log_info "  kubectl port-forward -n monitoring svc/grafana 3000:3000"
    log_info "  kubectl port-forward -n monitoring svc/prometheus 9090:9090"
    log_info "  kubectl port-forward -n payment-system svc/sre-agent 8081:8081"
    log_info "  kubectl port-forward -n payment-system svc/payment-api 8080:80"
    log_info ""
    log_info "Cleanup:"
    log_info "  Run: $SCRIPT_DIR/cleanup.sh"
    log_info "========================================"
}

# Main execution
main() {
    log_info "Starting OpenClaw AI SRE POC setup..."
    
    check_prerequisites
    create_kind_cluster
    build_images
    load_images_to_kind
    deploy_applications
    setup_port_forwarding
    show_access_info
    
    log_info "Setup completed successfully!"
}

main "$@"
