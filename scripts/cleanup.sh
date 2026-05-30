#!/bin/bash

# OpenClaw AI SRE POC Cleanup Script
# This script cleans up the POC environment

set -e

CLUSTER_NAME="openclaw-poc"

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

# Kill port forwarding processes
kill_port_forwarding() {
    log_info "Killing port forwarding processes..."
    
    for pid_file in /tmp/*-pf.pid; do
        if [ -f "$pid_file" ]; then
            pid=$(cat "$pid_file")
            if kill -0 "$pid" 2>/dev/null; then
                kill "$pid" || true
                log_info "Killed process $pid"
            fi
            rm "$pid_file"
        fi
    done
}

# Delete Kind cluster
delete_kind_cluster() {
    log_info "Deleting Kind cluster: $CLUSTER_NAME"
    
    if kind get clusters | grep -q "^$CLUSTER_NAME$"; then
        kind delete cluster --name "$CLUSTER_NAME"
        log_info "Kind cluster deleted"
    else
        log_warn "Cluster $CLUSTER_NAME not found"
    fi
}

# Delete Docker images
delete_docker_images() {
    log_info "Deleting Docker images..."
    
    docker rmi payment-api:v1 || true
    docker rmi sre-agent:v1 || true
    
    log_info "Docker images deleted"
}

# Main execution
main() {
    log_info "Starting cleanup..."
    
    read -p "Are you sure you want to delete the cluster and images? (y/N) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        log_warn "Cleanup cancelled"
        exit 0
    fi
    
    kill_port_forwarding
    delete_kind_cluster
    delete_docker_images
    
    log_info "Cleanup completed!"
}

main "$@"
