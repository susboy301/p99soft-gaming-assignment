"""Dependency audit utility to verify completeness of requirements and package installations."""

import json
import os
import re
import sys
import importlib.util
from typing import List, Set, Dict

# Standard library modules (common ones used in our system)
STD_LIBS = {
    "os", "sys", "json", "time", "logging", "typing", "math", "random",
    "subprocess", "socket", "importlib", "abc", "inspect", "collections",
    "datetime", "shutil", "tempfile", "hashlib", "unittest", "pkg_resources",
    "urllib", "traceback", "re", "fnmatch", "pathlib", "threading", "queue",
    "dataclasses"
}

# Local directories/modules that are part of the codebase
LOCAL_MODULES = {"src", "experiments", "tests", "streamlit_app", "services"}

def scan_imports_in_file(filepath: str) -> Set[str]:
    """Scans a file for imported packages."""
    imports = set()
    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()

    # Match: "import package_name" or "import package_name.sub"
    # Match: "from package_name import module" or "from package_name.sub import module"
    pattern_import = re.compile(r"^\s*import\s+([a-zA-Z0-9_]+)", re.MULTILINE)
    pattern_from = re.compile(r"^\s*from\s+([a-zA-Z0-9_]+)", re.MULTILINE)

    for m in pattern_import.finditer(content):
        imports.add(m.group(1))
    for m in pattern_from.finditer(content):
        imports.add(m.group(1))

    return imports

def scan_codebase_imports(root_dir: str) -> Set[str]:
    """Scans the entire codebase for imported third-party packages."""
    all_imports = set()
    
    # Folders to scan
    scan_dirs = ["src", "streamlit_app", "experiments", "tests"]
    
    for folder in scan_dirs:
        dir_path = os.path.join(root_dir, folder)
        if not os.path.exists(dir_path):
            continue
        for root, _, files in os.walk(dir_path):
            for file in files:
                if file.endswith(".py"):
                    all_imports.update(scan_imports_in_file(os.path.join(root, file)))
                    
    # Scan root files run_*.py
    for file in os.listdir(root_dir):
        if file.startswith("run_") and file.endswith(".py"):
            all_imports.update(scan_imports_in_file(os.path.join(root_dir, file)))

    # Filter out standard libraries and local packages
    third_party_imports = {
        pkg for pkg in all_imports
        if pkg not in STD_LIBS and pkg not in LOCAL_MODULES and not pkg.startswith(".")
    }
    
    return third_party_imports

def load_requirements(req_path: str) -> Set[str]:
    """Loads required packages from requirements.txt."""
    reqs = set()
    if not os.path.exists(req_path):
        return reqs
        
    with open(req_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            # Match package name (e.g. pandas>=1.3.0 or pandas==1.0 -> pandas)
            match = re.match(r"^([a-zA-Z0-9_\-]+)", line)
            if match:
                # Map library name to import name (e.g. scikit-learn -> sklearn)
                pkg_name = match.group(1).lower().replace("-", "_")
                if pkg_name == "scikit_learn":
                    reqs.add("sklearn")
                elif pkg_name == "psycopg2_binary":
                    reqs.add("psycopg2")
                else:
                    reqs.add(pkg_name)
    return reqs

def check_package_installed(import_name: str) -> bool:
    """Verifies if a package is installed in the active environment."""
    # Special map for known package variations
    lookup = import_name
    if import_name == "scikit_learn":
        lookup = "sklearn"
    elif import_name == "psycopg2_binary":
        lookup = "psycopg2"
        
    try:
        spec = importlib.util.find_spec(lookup)
        return spec is not None
    except Exception:
        try:
            importlib.import_module(lookup)
            return True
        except ImportError:
            return False

def main() -> None:
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    req_path = os.path.join(root_dir, "requirements.txt")
    output_path = os.path.join(root_dir, "outputs", "dependency_audit.json")
    
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # 1. Scan codebase imports
    third_party_imports = scan_codebase_imports(root_dir)
    
    # 2. Load requirements
    requirements = load_requirements(req_path)
    
    # Map requirements to import names for direct matching
    req_import_names = set()
    for req in requirements:
        if req == "scikit_learn":
            req_import_names.add("sklearn")
        elif req == "psycopg2_binary":
            req_import_names.add("psycopg2")
        else:
            req_import_names.add(req)
            
    # 3. Find missing requirements (imported but not in requirements.txt)
    # Mapping back standard imports to check requirements.txt completeness
    missing_requirements = []
    for imp in third_party_imports:
        if imp not in req_import_names:
            missing_requirements.append(imp)
            
    # 4. Check installation status
    installation_status = {}
    stale_or_missing_packages = []
    
    for imp in third_party_imports.union(req_import_names):
        is_installed = check_package_installed(imp)
        installation_status[imp] = "INSTALLED" if is_installed else "MISSING"
        if not is_installed:
            stale_or_missing_packages.append(imp)
            
    # 5. Specific check for streamlit
    streamlit_status = "AVAILABLE" if check_package_installed("streamlit") else "UNAVAILABLE"
    
    # Determine audit status
    overall_status = "PASS"
    if missing_requirements or stale_or_missing_packages or streamlit_status == "UNAVAILABLE":
        overall_status = "FAIL"
        
    audit_report = {
        "overall_status": overall_status,
        "scanned_third_party_imports": sorted(list(third_party_imports)),
        "requirements_file_declared": sorted(list(requirements)),
        "missing_declarations_in_requirements": sorted(missing_requirements),
        "package_installation_verification": installation_status,
        "uninstalled_packages_in_env": sorted(stale_or_missing_packages),
        "streamlit_available": streamlit_status
    }
    
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(audit_report, f, indent=4)
        
    print(f"Dependency audit completed with status: {overall_status}")
    print(f"Report saved to: {output_path}")

if __name__ == "__main__":
    main()
