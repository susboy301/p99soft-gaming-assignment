"""Streamlit page rendering verification test using AppTest."""

import json
import os
import sys
from typing import Dict, Any

# Ensure project root and streamlit_app are in path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "streamlit_app")))
os.environ["PYTHONPATH"] = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "streamlit_app")) + os.pathsep + os.environ.get("PYTHONPATH", "")

from streamlit.testing.v1 import AppTest

def run_render_test(folder: str = "outputs") -> Dict[str, Any]:
    print("=" * 60)
    print("RUNNING DASHBOARD PAGE RENDER UAT")
    print("=" * 60)
    
    os.makedirs(folder, exist_ok=True)
    
    pages_to_test = {
        "Dashboard": "streamlit_app/pages/1_Dashboard.py",
        "Anomaly": "streamlit_app/pages/2_Anomaly_Detection.py",
        "Leaderboards": "streamlit_app/pages/3_Leaderboards.py",
        "Matchmaking": "streamlit_app/pages/4_Matchmaking.py",
        "System_Health": "streamlit_app/pages/5_System_Health.py",
        "Reports": "streamlit_app/pages/6_Reports.py"
    }
    
    render_results = {}
    exceptions_log = []
    
    for name, filepath in pages_to_test.items():
        print(f"Simulating rendering for page '{name}' ({filepath})...")
        try:
            # Load the page in AppTest
            at = AppTest.from_file(filepath)
            
            # Setup session state folder location so services retrieve active data
            at.session_state["selected_folder"] = folder
            
            # Execute/Render the page
            at.run(timeout=10)
            
            # Inspect for exceptions
            if at.exception:
                # Get the exception details
                exc_details = []
                for ex in at.exception:
                    exc_details.append(str(ex))
                err_msg = "; ".join(exc_details)
                print(f"  * Page '{name}' failed with exception: {err_msg}")
                render_results[name] = "FAIL"
                exceptions_log.append(f"Page {name} render exception: {err_msg}")
            else:
                print(f"  * Page '{name}' rendered successfully.")
                render_results[name] = "PASS"
                
        except Exception as e:
            print(f"  * Page '{name}' crashed during setup: {e}")
            render_results[name] = "FAIL"
            exceptions_log.append(f"Page {name} setup crash: {e}")
            
    # Save the render report
    report = {
        "overall_status": "PASS" if all(v == "PASS" for v in render_results.values()) else "FAIL",
        "pages_tested": len(pages_to_test),
        "page_render_status": render_results,
        "render_exceptions": exceptions_log
    }
    
    report_path = os.path.join(folder, "dashboard_render_test_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=4)
        
    print(f"Render UAT report saved to {report_path}")
    print("=" * 60)
    return report

if __name__ == "__main__":
    run_render_test()
