# Deployment Guide

This guide describes how to deploy the GameOps Analytics System, including the telemetry data processing pipeline and the Streamlit analytics dashboard, in local and cloud-hosted environments.

---

## 1. Local Machine Deployment (Development & Verification)

### Prerequisites
- Python `3.8` to `3.11` (specifically tested on `3.10.0`)
- Git

### Setup Steps
1. **Clone the Repository**:
   ```bash
   git clone <repository_url>
   cd Game_dev_assignment
   ```

2. **Create and Activate Virtual Environment**:
   ```bash
   # Windows
   python -m venv venv
   venv\Scripts\activate

   # macOS / Linux
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install Dependencies**:
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. **Initialize Database and Run Telemetry Pipeline**:
   ```bash
   python -m experiments.run_full_system
   ```
   This generates all production telemetry outputs in `outputs/` and initializes `gameops.db` locally.

5. **Start Streamlit Dashboard**:
   ```bash
   python run_dashboard.py
   ```
   The dashboard will open automatically in your browser at `http://localhost:8501`.

---

## 2. Streamlit Community Cloud

Streamlit Community Cloud is a free platform for deploying and sharing Streamlit applications directly from a GitHub repository.

### Setup Steps
1. **Push Code to GitHub**:
   Ensure your code, including `requirements.txt` and the `streamlit_app/` folder, is pushed to a public GitHub repository.

2. **Log into Streamlit Community Cloud**:
   Go to [share.streamlit.io](https://share.streamlit.io/) and log in with your GitHub account.

3. **Deploy App**:
   - Click **New App**.
   - Select your Repository, Branch (e.g., `main`), and Main File Path.
   - Set the Main File Path to:
     ```text
     streamlit_app/app.py
     ```

4. **Add Environment Variables (Secrets)**:
   In the deployment window, click **Advanced settings**:
   - Add your database connection string under **Secrets**:
     ```toml
     DATABASE_URL = "sqlite:///gameops.db"  # Or your live postgresql:// URL
     ```
   - Click **Save** and **Deploy**.

---

## 3. Render Deployment

Render can run Python applications in containers or Web Services. We deploy the Streamlit dashboard as a Web Service.

### Setup Steps
1. **Log in to Render**:
   Go to [render.com](https://render.com/) and connect your GitHub account.

2. **Create a Web Service**:
   - Click **New +** -> **Web Service**.
   - Select your GitHub repository.

3. **Service Configuration**:
   - **Name**: `gameops-dashboard`
   - **Environment**: `Python 3` (or Docker if preferred)
   - **Build Command**:
     ```bash
     pip install -r requirements.txt
     ```
   - **Start Command**:
     ```bash
     streamlit run streamlit_app/app.py --server.port $PORT --server.address 0.0.0.0 --server.headless true
     ```

4. **Environment Variables**:
   In the service settings, click **Environment** and add:
   - `DATABASE_URL`: Your production database URL.
   - `PYTHONPATH`: `.`

5. **Deploy**:
   Click **Create Web Service**. Render will build the environment and bind the Streamlit server to the public port.

---

## 4. Railway Deployment

Railway is a developer-friendly cloud platform that supports fast deployments from GitHub and provides built-in PostgreSQL databases.

### Setup Steps
1. **Connect to Railway**:
   Go to [railway.app](https://railway.app/) and authenticate with GitHub.

2. **Provision PostgreSQL Database (Optional)**:
   - Click **New Project** -> **Provision PostgreSQL**.
   - Railway will create a database and automatically expose the connection string in the `DATABASE_URL` environment variable.

3. **Deploy the Streamlit App**:
   - Click **New** -> **GitHub Repo** -> Select your repository.
   - Railway will auto-detect the Python project.

4. **Configure Start Command & Variables**:
   - Go to the **Variables** tab of the Streamlit service:
     - If you provisioned a database in the same project, link the database connection: `DATABASE_URL` will be automatically populated.
     - Add `PYTHONPATH`: `.`
   - Go to the **Settings** tab -> **Deploy** -> **Start Command**:
     ```bash
     streamlit run streamlit_app/app.py --server.port $PORT --server.address 0.0.0.0 --server.headless true
     ```

5. **Generate Domain**:
   - In **Settings** -> **Public Networking**, click **Generate Domain** to get a public URL for your dashboard.

---

## 5. Environment Variables Reference

| Variable Name | Purpose | Example / Recommended Value |
| :--- | :--- | :--- |
| `DATABASE_URL` | SQL database connection string. | `postgresql://u:p@db-host:5432/gameops` (prod) or `sqlite:///gameops.db` (local/dev) |
| `PYTHONPATH` | Python import resolution path. | `.` (Resolves project modules like `src` correctly) |
| `PORT` | Bind port for Streamlit web server. | Automatically provided by Render/Railway (typically `8080`, `10000`, etc.) |
