"""Dashboard startup smoke test and page import verification."""

import json
import os
import subprocess
import sys
import time
import socket
import importlib
from typing import Dict, Any, List

def check_port_open(port: int) -> bool:
    """Checks if a local TCP port is open."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(2.0)
        try:
            s.connect(("127.0.0.1", port))
            return True
        except Exception:
            return False

def run_smoke_test(folder: str = "outputs") -> Dict[str, Any]:
    print("=" * 60)
    print("RUNNING DASHBOARD STARTUP SMOKE TEST")
    print("=" * 60)
    
    os.makedirs(folder, exist_ok=True)
    
    streamlit_startup = "FAIL"
    port_check = "FAIL"
    startup_exceptions = []
    
    # 1. Start Streamlit in headless mode in a subprocess
    cmd = [
        "streamlit", "run", "streamlit_app/app.py",
        "--server.port", "8501",
        "--server.headless", "true"
    ]
    
    print(f"Launching command: {' '.join(cmd)}")
    
    # We use subprocess.Popen
    proc = None
    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        # Wait 15 seconds as required
        print("Waiting 15 seconds for dashboard startup...")
        time.sleep(15)
        
        # Check if process is still alive
        ret = proc.poll()
        if ret is None:
            print("Streamlit process is alive.")
            streamlit_startup = "PASS"
        else:
            print(f"Streamlit process terminated with exit code: {ret}")
            streamlit_startup = "FAIL"
            startup_exceptions.append(f"Process exited early with code {ret}")
            
        # Check if port 8501 is open
        if check_port_open(8501):
            print("Port 8501 is OPEN and accepting connections.")
            port_check = "PASS"
        else:
            print("Port 8501 is CLOSED.")
            port_check = "FAIL"
            startup_exceptions.append("Port 8501 connection timed out or was refused.")
            
        # Terminate the process cleanly
        print("Stopping Streamlit subprocess...")
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            
    except Exception as e:
        print(f"Subprocess launch failed: {e}")
        streamlit_startup = "FAIL"
        startup_exceptions.append(str(e))
        if proc:
            proc.kill()

    # 2. Verify all pages import successfully
    print("Verifying Page Imports...")
    page_imports = {}
    
    # Add streamlit_app to sys.path so we can import pages
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "streamlit_app")))
    
    pages_to_verify = {
        "Dashboard": "pages.1_Dashboard",
        "Anomaly": "pages.2_Anomaly_Detection",
        "Leaderboards": "pages.3_Leaderboards",
        "Matchmaking": "pages.4_Matchmaking",
        "System_Health": "pages.5_System_Health",
        "Reports": "pages.6_Reports"
    }
    
    for name, module_path in pages_to_verify.items():
        try:
            # Dynamically import using importlib
            importlib.import_module(module_path)
            print(f"  * Page '{name}' imported successfully.")
            page_imports[name] = "PASS"
        except Exception as e:
            print(f"  * Page '{name}' FAILED to import: {e}")
            page_imports[name] = "FAIL"
            startup_exceptions.append(f"Failed to import page {name}: {e}")
            
    report = {
        "streamlit_startup": streamlit_startup,
        "port_check": port_check,
        "startup_exceptions": startup_exceptions,
        "page_imports": page_imports
    }
    
    # Save report
    report_path = os.path.join(folder, "dashboard_smoke_test_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=4)
        
    print(f"Smoke test report saved to {report_path}")
    print("=" * 60)
    return report

if __name__ == "__main__":
    run_smoke_test()
