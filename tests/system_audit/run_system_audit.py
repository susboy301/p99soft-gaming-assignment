"""Master audit script to run all correctness and consistency validations."""

import json
import os
import sys

# Ensure the root of the project is in the python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from tests.system_audit.test_module1_accuracy import run_audit as run_m1
from tests.system_audit.test_module2_accuracy import run_audit as run_m2
from tests.system_audit.test_module3_accuracy import run_audit as run_m3
from tests.system_audit.test_module4_accuracy import run_audit as run_m4
from tests.system_audit.test_database_consistency import run_audit as run_db
from tests.system_audit.test_dashboard_consistency import run_audit as run_dash


def run_system_audit(output_dir: str = "outputs") -> dict:
    """Runs all audit sub-modules and generates a master validation report.

    Args:
        output_dir: Directory where reports will be saved.

    Returns:
        The master audit report dictionary.
    """
    print("=" * 60)
    print("STARTING GAMEOP ANALYTICS SYSTEM AUDIT & VERIFICATION")
    print("=" * 60)
    
    os.makedirs(output_dir, exist_ok=True)

    # Dictionary to keep audit run results
    audit_runs = {}

    # 1. Run Module 1 Ingestion Accuracy
    print("Running Module 1 (Feature Engineering) Audit...")
    try:
        audit_runs["module1"] = run_m1()
    except Exception as e:
        audit_runs["module1"] = {
            "status": "FAIL",
            "total_checks": 1,
            "passed_checks": 0,
            "failed_checks": 1,
            "failures": [f"Module 1 audit crashed: {e}"]
        }

    # 2. Run Module 2 Anti-Cheat Logic Accuracy
    print("Running Module 2 (Anti-Cheat Diagnostics) Audit...")
    try:
        audit_runs["module2"] = run_m2(output_dir=output_dir)
    except Exception as e:
        audit_runs["module2"] = {
            "status": "FAIL",
            "total_checks": 1,
            "passed_checks": 0,
            "failed_checks": 1,
            "failures": [f"Module 2 audit crashed: {e}"]
        }

    # 3. Run Module 3 Leaderboards Accuracy
    print("Running Module 3 (Leaderboards Standings) Audit...")
    try:
        audit_runs["module3"] = run_m3(output_dir=output_dir)
    except Exception as e:
        audit_runs["module3"] = {
            "status": "FAIL",
            "total_checks": 1,
            "passed_checks": 0,
            "failed_checks": 1,
            "failures": [f"Module 3 audit crashed: {e}"]
        }

    # 4. Run Module 4 Matchmaking Accuracy
    print("Running Module 4 (Matchmaking & Groups) Audit...")
    try:
        audit_runs["module4"] = run_m4(output_dir=output_dir)
    except Exception as e:
        audit_runs["module4"] = {
            "status": "FAIL",
            "total_checks": 1,
            "passed_checks": 0,
            "failed_checks": 1,
            "failures": [f"Module 4 audit crashed: {e}"]
        }

    # 5. Run Database Consistency Audit
    print("Running Database Consistency Audit...")
    try:
        audit_runs["database"] = run_db(output_dir=output_dir)
    except Exception as e:
        audit_runs["database"] = {
            "status": "FAIL",
            "total_checks": 1,
            "passed_checks": 0,
            "failed_checks": 1,
            "failures": [f"Database audit crashed: {e}"]
        }

    # 6. Run Dashboard Consistency Audit
    print("Running Dashboard Consistency Audit...")
    try:
        audit_runs["dashboard"] = run_dash(output_dir=output_dir)
    except Exception as e:
        audit_runs["dashboard"] = {
            "status": "FAIL",
            "total_checks": 1,
            "passed_checks": 0,
            "failed_checks": 1,
            "failures": [f"Dashboard audit crashed: {e}"]
        }

    # Compile the results
    total_checks = 0
    passed_checks = 0
    failed_checks = 0
    failure_details = []

    for name, res in audit_runs.items():
        total_checks += res.get("total_checks", 0)
        passed_checks += res.get("passed_checks", 0)
        failed_checks += res.get("failed_checks", 0)
        
        # Format failures nicely for the master report
        for fail in res.get("failures", []):
            failure_details.append(f"[{name.upper()}] {fail}")

    master_report = {
        "module1_status": audit_runs["module1"]["status"],
        "module2_status": audit_runs["module2"]["status"],
        "module3_status": audit_runs["module3"]["status"],
        "module4_status": audit_runs["module4"]["status"],
        "database_status": audit_runs["database"]["status"],
        "dashboard_status": audit_runs["dashboard"]["status"],
        "total_checks": total_checks,
        "passed_checks": passed_checks,
        "failed_checks": failed_checks,
        "failure_details": failure_details
    }

    # Save to outputs/system_audit_report.json
    report_path = os.path.join(output_dir, "system_audit_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(master_report, f, indent=4)

    print("=" * 60)
    print("SYSTEM AUDIT COMPLETED")
    print(f"Report saved to: {report_path}")
    print(f"Total Checks: {total_checks}")
    print(f"Passed: {passed_checks}")
    print(f"Failed: {failed_checks}")
    
    # Calculate confidence score
    confidence_score = 0.0
    if total_checks > 0:
        confidence_score = (passed_checks / total_checks) * 100.0
    print(f"Audit Status: {'PASS' if failed_checks == 0 else 'FAIL'}")
    print(f"Production Readiness Confidence Score: {confidence_score:.2f}%")
    print("=" * 60)
    if failure_details:
        print("\nFAILURE DETAILS:")
        for detail in failure_details:
            print(f"  * {detail}")
        print("=" * 60)

    return master_report


if __name__ == "__main__":
    run_system_audit()
