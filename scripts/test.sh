#!/bin/bash

# Test script for the POC
# This script tests various endpoints and simulates incidents

PAYMENT_API="http://localhost:8080"
SRE_AGENT="http://localhost:8081"
PROMETHEUS="http://localhost:9090"
GRAFANA="http://localhost:3000"

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log_info() {
    echo -e "${GREEN}[TEST]${NC} $1"
}

log_section() {
    echo -e "\n${BLUE}=== $1 ===${NC}\n"
}

# Test Payment API
test_payment_api() {
    log_section "Testing Payment API"
    
    log_info "Testing /health endpoint..."
    curl -s "$PAYMENT_API/health" | jq .
    
    log_info "Testing /payment endpoint..."
    curl -s "$PAYMENT_API/payment" | jq .
    
    log_info "Testing /metrics endpoint..."
    curl -s "$PAYMENT_API/metrics" | head -20
    
    log_info "Testing /info endpoint..."
    curl -s "$PAYMENT_API/info" | jq .
}

# Test SRE Agent
test_sre_agent() {
    log_section "Testing SRE Agent API"
    
    log_info "Testing /health endpoint..."
    curl -s "$SRE_AGENT/health" | jq .
    
    log_info "Testing /cluster/info endpoint..."
    curl -s "$SRE_AGENT/cluster/info" | jq .
    
    log_info "Testing /metrics/summary endpoint..."
    curl -s "$SRE_AGENT/metrics/summary" | jq .
    
    log_info "Testing /investigate endpoint (this may take a moment)..."
    curl -s "$SRE_AGENT/investigate" | jq . | head -50
}

# Generate load on payment API
generate_load() {
    log_section "Generating Load on Payment API"
    
    log_info "Sending 100 requests to payment endpoint..."
    for i in {1..100}; do
        curl -s "$PAYMENT_API/payment" > /dev/null &
        if (( (i + 1) % 10 == 0 )); then
            log_info "Sent $((i + 1)) requests..."
            sleep 1
        fi
    done
    
    wait
    log_info "Load generation complete"
}

# Trigger chaos endpoint
trigger_chaos() {
    log_section "Triggering Chaos Endpoint"
    
    log_info "Calling /chaos endpoint (may be slow)..."
    curl -s --max-time 10 "$PAYMENT_API/chaos" | jq . || true
}

# Check Prometheus
check_prometheus() {
    log_section "Checking Prometheus"
    
    log_info "Query: payment_api_requests_total"
    curl -s "$PROMETHEUS/api/v1/query?query=payment_api_requests_total" | jq .
    
    log_info "Query: payment_api_active_requests"
    curl -s "$PROMETHEUS/api/v1/query?query=payment_api_active_requests" | jq .
}

# Display service URLs
show_urls() {
    log_section "Service URLs"
    
    echo "Payment API:      $PAYMENT_API"
    echo "SRE Agent:        $SRE_AGENT"
    echo "Prometheus:       $PROMETHEUS"
    echo "Grafana:          $GRAFANA"
    echo ""
    echo "Grafana Credentials: admin/admin"
}

# Main menu
show_menu() {
    log_section "POC Testing Menu"
    
    echo "1. Test Payment API"
    echo "2. Test SRE Agent"
    echo "3. Generate Load (100 requests)"
    echo "4. Trigger Chaos Endpoint"
    echo "5. Check Prometheus"
    echo "6. Show Service URLs"
    echo "7. Run All Tests"
    echo "8. Exit"
    echo ""
}

# Run all tests
run_all_tests() {
    log_section "Running All Tests"
    
    test_payment_api
    test_sre_agent
    show_urls
}

# Main execution
main() {
    show_urls
    
    if [ $# -eq 0 ]; then
        # Interactive mode
        while true; do
            show_menu
            read -p "Enter your choice (1-8): " choice
            
            case $choice in
                1) test_payment_api ;;
                2) test_sre_agent ;;
                3) generate_load ;;
                4) trigger_chaos ;;
                5) check_prometheus ;;
                6) show_urls ;;
                7) run_all_tests ;;
                8) log_info "Exiting..."; exit 0 ;;
                *) echo "Invalid choice" ;;
            esac
        done
    else
        # Command line mode
        case $1 in
            api) test_payment_api ;;
            agent) test_sre_agent ;;
            load) generate_load ;;
            chaos) trigger_chaos ;;
            prometheus) check_prometheus ;;
            urls) show_urls ;;
            all) run_all_tests ;;
            *) echo "Usage: $0 {api|agent|load|chaos|prometheus|urls|all}"; exit 1 ;;
        esac
    fi
}

main "$@"
