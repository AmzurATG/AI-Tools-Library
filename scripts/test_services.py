#!/usr/bin/env python3
"""
Test script to verify all observability services are running and accessible.
"""

import requests
import sys
from dotenv import load_dotenv
import os

load_dotenv()

def test_service(name, url, endpoint="/", auth=None):
    """Test if a service is accessible."""
    try:
        full_url = f"{url}{endpoint}"
        response = requests.get(full_url, auth=auth, timeout=5)
        if response.status_code in [200, 204]:
            print(f"[OK] {name}: Accessible at {url}")
            return True
        else:
            print(f"[WARN] {name}: Responded with status {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print(f"[ERROR] {name}: Not accessible at {url} (connection refused)")
        return False
    except Exception as e:
        print(f"[ERROR] {name}: Error - {str(e)}")
        return False

def test_docker():
    """Test Docker API."""
    docker_host = os.getenv("DOCKER_HOST", "tcp://localhost:2375")
    try:
        import docker
        if docker_host.startswith("tcp://"):
            client = docker.DockerClient(base_url=docker_host)
        else:
            client = docker.from_env()
        client.ping()
        print(f"[OK] Docker: Connected via {docker_host}")
        return True
    except Exception as e:
        print(f"[ERROR] Docker: Not connected - {str(e)}")
        return False

def main():
    """Run all tests."""
    print("Testing Observability Stack Services...\n")
    
    results = []
    
    # Test Docker
    results.append(("Docker", test_docker()))
    
    # Test Prometheus
    prometheus_url = os.getenv("PROMETHEUS_URL", "http://localhost:9090")
    results.append(("Prometheus", test_service("Prometheus", prometheus_url, "/api/v1/status/config")))
    
    # Test Grafana
    grafana_url = os.getenv("GRAFANA_URL", "http://localhost:3000")
    grafana_username = os.getenv("GRAFANA_USERNAME", "admin")
    grafana_password = os.getenv("GRAFANA_PASSWORD", "admin")
    grafana_auth = (grafana_username, grafana_password)
    results.append(("Grafana", test_service("Grafana", grafana_url, "/api/health", auth=grafana_auth)))
    
    # Test Loki
    loki_url = os.getenv("LOKI_URL", "http://localhost:3100")
    results.append(("Loki", test_service("Loki", loki_url, "/ready")))
    
    # Summary
    print("\n" + "="*50)
    print("Summary:")
    passed = sum(1 for _, result in results if result)
    total = len(results)
    print(f"[OK] Passed: {passed}/{total}")
    
    if passed == total:
        print("[SUCCESS] All services are running correctly!")
        return 0
    else:
        print("[WARN] Some services are not accessible. Please check the observability stack.")
        return 1

if __name__ == "__main__":
    sys.exit(main())

