"""Launcher script for starting the Streamlit dashboard server."""

import sys
import subprocess
import os

def main():
    print("Launching Streamlit Dashboard...")
    app_path = os.path.join("streamlit_app", "app.py")
    
    if not os.path.exists(app_path):
        print(f"Error: app.py not found at {app_path}")
        sys.exit(1)
        
    try:
        # Launch streamlit run streamlit_app/app.py
        subprocess.run(["streamlit", "run", app_path], check=True)
    except KeyboardInterrupt:
        print("\nStopping Dashboard server.")
    except Exception as e:
        print(f"\nFailed to launch Streamlit dashboard: {e}")
        print("Please verify that Streamlit is installed (run: pip install streamlit)")
        sys.exit(1)

if __name__ == "__main__":
    main()
