.PHONY: help setup cleanup build test logs portforward start stop local-start local-stop investigate info

help:
	@echo "OpenClaw AI SRE POC - Available commands:"
	@echo ""
	@echo "Setup & Cleanup:"
	@echo "  make setup           - Complete K8s POC setup"
	@echo "  make cleanup         - Clean up all resources"
	@echo "  make local-start     - Start with docker-compose (local dev)"
	@echo "  make local-stop      - Stop docker-compose services"
	@echo ""
	@echo "Build & Deploy:"
	@echo "  make build           - Build Docker images"
	@echo "  make logs            - View logs from all pods"
	@echo ""
	@echo "Testing & Monitoring:"
	@echo "  make test            - Run interactive tests"
	@echo "  make portforward     - Setup port forwarding"
	@echo "  make investigate     - Run incident investigation"
	@echo "  make info            - Show service information"
	@echo ""
	@echo "Status:"
	@echo "  make status          - Show cluster status"
	@echo "  make ps              - Show running services (docker-compose)"

setup:
	@./scripts/setup.sh

cleanup:
	@./scripts/cleanup.sh

build:
	@docker build -t payment-api:v1 app/
	@docker build -t sre-agent:v1 -f app/Dockerfile.sre-agent .

test:
	@./scripts/test.sh

logs:
	@echo "Payment API logs:"
	@kubectl logs -f deployment/payment-api -n payment-system

logs-agent:
	@echo "SRE Agent logs:"
	@kubectl logs -f deployment/sre-agent -n payment-system

logs-all:
	@echo "=== Payment System ==="
	@kubectl logs -f deployment/payment-api -n payment-system --all-containers=true &
	@echo "=== SRE Agent ==="
	@kubectl logs -f deployment/sre-agent -n payment-system --all-containers=true &

portforward:
	@echo "Setting up port forwarding..."
	@kubectl port-forward -n monitoring svc/grafana 3000:3000 &
	@kubectl port-forward -n monitoring svc/prometheus 9090:9090 &
	@kubectl port-forward -n payment-system svc/sre-agent 8081:8081 &
	@kubectl port-forward -n payment-system svc/payment-api 8080:80 &
	@echo "Port forwarding ready!"
	@echo "  Grafana:      http://localhost:3000"
	@echo "  Prometheus:   http://localhost:9090"
	@echo "  SRE Agent:    http://localhost:8081"
	@echo "  Payment API:  http://localhost:8080"

investigate:
	@echo "Running incident investigation..."
	@curl -s http://localhost:8081/investigate | jq .

info:
	@echo "Getting cluster info..."
	@curl -s http://localhost:8081/cluster/info | jq .
	@echo ""
	@echo "Metrics Summary:"
	@curl -s http://localhost:8081/metrics/summary | jq .

status:
	@echo "=== Payment System Status ==="
	@kubectl get all -n payment-system
	@echo ""
	@echo "=== Monitoring Stack Status ==="
	@kubectl get all -n monitoring

local-start:
	@./scripts/local-start.sh

local-stop:
	@echo "Stopping docker-compose services..."
	@docker-compose down

ps:
	@docker-compose ps

.DEFAULT_GOAL := help
