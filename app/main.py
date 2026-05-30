from fastapi import FastAPI
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from fastapi.responses import Response
import random
import time
import logging
import sys
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    stream=sys.stdout
)
logger = logging.getLogger(__name__)

app = FastAPI(title="Payment API", version="1.0.0")

# Prometheus metrics
request_count = Counter(
    'payment_api_requests_total',
    'Total requests to payment API',
    ['method', 'endpoint', 'status']
)

request_duration = Histogram(
    'payment_api_request_duration_seconds',
    'Request duration in seconds',
    ['endpoint']
)

error_count = Counter(
    'payment_api_errors_total',
    'Total errors in payment API',
    ['endpoint', 'error_type']
)

active_requests = Gauge(
    'payment_api_active_requests',
    'Active requests to payment API'
)

@app.middleware("http")
async def metrics_middleware(request, call_next):
    active_requests.inc()
    start_time = time.time()
    
    try:
        response = await call_next(request)
        duration = time.time() - start_time
        
        request_duration.labels(endpoint=request.url.path).observe(duration)
        request_count.labels(
            method=request.method,
            endpoint=request.url.path,
            status=response.status_code
        ).inc()
        
        logger.info(f"{request.method} {request.url.path} - Status: {response.status_code} - Duration: {duration:.3f}s")
        return response
    except Exception as e:
        error_count.labels(endpoint=request.url.path, error_type=type(e).__name__).inc()
        logger.error(f"Error in {request.url.path}: {str(e)}")
        raise
    finally:
        active_requests.dec()

@app.get("/payment")
def payment():
    try:
        time.sleep(random.uniform(0.1, 0.3))
        logger.info("Payment processed successfully")
        return {"status": "success", "timestamp": datetime.utcnow().isoformat()}
    except Exception as e:
        logger.error(f"Payment failed: {str(e)}")
        raise

@app.get("/chaos")
def chaos():
    try:
        # Simulate a slow endpoint for testing
        delay = random.uniform(2, 5)
        logger.warning(f"Chaos endpoint: simulating {delay:.2f}s delay")
        time.sleep(delay)
        
        # Sometimes fail
        if random.random() > 0.7:
            logger.warning("Chaos endpoint: simulating failure")
            error_count.labels(endpoint="/chaos", error_type="simulated_error").inc()
            return {"status": "error", "message": "Simulated failure"}, 500
        
        logger.info("Chaos endpoint: completed successfully")
        return {"status": "slow but recovered", "timestamp": datetime.utcnow().isoformat()}
    except Exception as e:
        logger.error(f"Chaos endpoint failed: {str(e)}")
        raise

@app.get("/health")
def health():
    logger.debug("Health check requested")
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat()}

@app.get("/metrics")
def metrics():
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.get("/info")
def info():
    logger.info("Info endpoint called")
    return {
        "service": "payment-api",
        "version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat()
    }
