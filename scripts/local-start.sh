#!/bin/bash

# Local development setup using docker-compose
# This is an alternative to the K8s setup for quick local testing

set -e

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_section() {
    echo -e "\n${BLUE}=== $1 ===${NC}\n"
}

# Main execution
main() {
    log_section "Starting OpenClaw AI SRE POC (Docker Compose)"
    
    # Check if docker-compose is installed
    if ! command -v docker-compose &> /dev/null; then
        log_info "docker-compose not found. Trying 'docker compose'..."
        DOCKER_COMPOSE="docker compose"
    else
        DOCKER_COMPOSE="docker-compose"
    fi
    
    log_info "Building images..."
    $DOCKER_COMPOSE build
    
    log_info "Starting services..."
    $DOCKER_COMPOSE up -d
    
    log_info "Waiting for services to be ready..."
    sleep 10
    
    log_section "Services Started Successfully"
    
    echo "Access your services:"
    echo ""
    echo "  Grafana:      http://localhost:3000 (admin/admin)"
    echo "  Prometheus:   http://localhost:9090"
    echo "  Loki:         http://localhost:3100"
    echo "  Payment API:  http://localhost:8080"
    echo "  SRE Agent:    http://localhost:8081"
    echo ""
    echo "Useful commands:"
    echo "  View logs:    $DOCKER_COMPOSE logs -f"
    echo "  Stop:         $DOCKER_COMPOSE down"
    echo "  Down+volumes: $DOCKER_COMPOSE down -v"
    echo ""
}

main "$@"
