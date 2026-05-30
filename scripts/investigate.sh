#!/bin/bash

echo "=== PODS ==="
kubectl get pods

echo "=== TOP ==="
kubectl top pods

echo "=== LOGS ==="
kubectl logs deployment/payment-api --tail=100

echo "=== DEPLOYMENT ==="
kubectl describe deployment payment-api
