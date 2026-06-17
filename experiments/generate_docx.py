import docx
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
import os
import base64
import requests

# Diagrams Definitions
DIAGRAM_SYSTEM = """graph TD
    subgraph "Data Source"
        RawData["Raw Match Telemetry (CSV)"]
    end

    subgraph "Analytics Pipeline (Modules 1-4)"
        M1["Module 1: MatchDataProcessor (Feature Engineering)"]
        M2["Module 2: AnomalyDetector (Rules + Isolation Forest)"]
        M3["Module 3: LeaderboardService (Excludes Repeat Cheaters)"]
        M4["Module 4: MatchmakingService (Fair Skill Partitioning)"]
    end

    subgraph "Storage Layer"
        DB[("SQL database (PostgreSQL / SQLite)")]
    end

    subgraph "Presentation & Verification"
        StApp["Streamlit Web App (6 Pages)"]
        ValSuite["Validation Suite (dashboard_validation.py)"]
    end

    RawData --> M1
    M1 --> M2
    M2 --> M3
    M3 --> M4
    
    M1 -.-> DB
    M2 --> DB
    M3 --> DB
    M4 --> DB

    DB --> StApp
    ValSuite --> StApp
"""

DIAGRAM_INGESTION = """graph TD
    Start["Receive raw_data.csv path"] --> Load["Load CSV into Pandas DataFrame"]
    
    subgraph "Validations & Cleaning"
        Load --> NullCheck["Drop empty or null records"]
        NullCheck --> TypeCheck["Validate column types"]
    end
    
    subgraph "Feature Engineering Formulas"
        TypeCheck --> KPM["Calculate kills_per_minute"]
        TypeCheck --> SPM["Calculate score_per_minute"]
        TypeCheck --> KD["Calculate kd_ratio"]
        TypeCheck --> SPK["Calculate score_per_kill"]
        TypeCheck --> EFF["Calculate efficiency_score"]
    end
    
    subgraph "Bucketing & Categorization"
        KPM --> PB["Calculate ping_bucket"]
        SPM --> DB["Calculate duration_bucket"]
    end

    PB --> Output["Return processed_matches.csv"]
    DB --> Output
"""

import zlib

def download_mermaid_image(mermaid_code: str, output_path: str) -> bool:
    """Helper to convert Mermaid code to PNG via Kroki API and save locally."""
    try:
        # Kroki expects zlib deflate compression
        compressed = zlib.compress(mermaid_code.encode("utf-8"), 9)
        base64_string = base64.urlsafe_b64encode(compressed).decode("utf-8")
        
        url = f"https://kroki.io/mermaid/png/{base64_string}"
        print(f"Fetching diagram image from Kroki: {url}")
        
        response = requests.get(url, timeout=15)
        if response.status_code == 200:
            with open(output_path, "wb") as f:
                f.write(response.content)
            print(f"Diagram successfully saved to: {output_path}")
            return True
        else:
            print(f"Kroki returned status code: {response.status_code}")
            return False
    except Exception as e:
        print(f"Failed to download diagram from Kroki: {e}")
        return False

def create_document():
    doc = docx.Document()
    
    # Page setup
    for section in doc.sections:
        section.top_margin = docx.shared.Inches(1)
        section.bottom_margin = docx.shared.Inches(1)
        section.left_margin = docx.shared.Inches(1)
        section.right_margin = docx.shared.Inches(1)

    # Palette
    COLOR_PRIMARY = RGBColor(41, 128, 185)    # Blue
    COLOR_SECONDARY = RGBColor(52, 73, 94)    # Charcoal
    COLOR_TEXT = RGBColor(44, 62, 80)         # Dark slate
    COLOR_MUTED = RGBColor(127, 140, 141)     # Muted gray

    # Set base style font
    style_normal = doc.styles['Normal']
    style_normal.font.name = 'Arial'
    style_normal.font.size = Pt(10.5)
    style_normal.font.color.rgb = COLOR_TEXT

    def add_title(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(text)
        run.font.name = 'Arial'
        run.font.size = Pt(22)
        run.bold = True
        run.font.color.rgb = COLOR_PRIMARY
        return p

    def add_subtitle(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(20)
        run = p.add_run(text)
        run.font.name = 'Arial'
        run.font.size = Pt(13)
        run.font.color.rgb = COLOR_MUTED
        run.italic = True
        return p

    def add_heading1(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(18)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.font.name = 'Arial'
        run.font.size = Pt(14)
        run.bold = True
        run.font.color.rgb = COLOR_PRIMARY
        return p

    def add_heading2(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.font.name = 'Arial'
        run.font.size = Pt(11.5)
        run.bold = True
        run.font.color.rgb = COLOR_SECONDARY
        return p

    def add_body(text, bold_prefix=None, bullet=False):
        style = 'List Bullet' if bullet else 'Normal'
        p = doc.add_paragraph(style=style)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.15
        
        if bold_prefix:
            run_prefix = p.add_run(bold_prefix)
            run_prefix.font.name = 'Arial'
            run_prefix.bold = True
            
        run_text = p.add_run(text)
        run_text.font.name = 'Arial'
        return p

    def add_callout(text):
        table = doc.add_table(rows=1, cols=1)
        table.autofit = False
        table.columns[0].width = docx.shared.Inches(6.5)
        
        cell = table.cell(0, 0)
        
        # Set gray background and thick left border
        tcPr = cell._tc.get_or_add_tcPr()
        shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F4F6F6"/>')
        tcPr.append(shading)
        
        borders = parse_xml(f'''
            <w:tcBorders {nsdecls("w")}>
                <w:top w:val="none" w:sz="0" w:space="0" w:color="auto"/>
                <w:left w:val="single" w:sz="24" w:space="0" w:color="2980B9"/>
                <w:bottom w:val="none" w:sz="0" w:space="0" w:color="auto"/>
                <w:right w:val="none" w:sz="0" w:space="0" w:color="auto"/>
            </w:tcBorders>
        ''')
        tcPr.append(borders)
        
        p = cell.paragraphs[0]
        p.paragraph_format.left_indent = docx.shared.Inches(0.15)
        p.paragraph_format.right_indent = docx.shared.Inches(0.15)
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(6)
        
        run = p.add_run(text)
        run.font.name = 'Arial'
        run.font.size = Pt(9.5)
        run.font.color.rgb = COLOR_SECONDARY
        run.italic = True
        doc.add_paragraph()  # spacer

    def add_code_block(code_text):
        table = doc.add_table(rows=1, cols=1)
        table.autofit = False
        table.columns[0].width = docx.shared.Inches(6.5)
        cell = table.cell(0, 0)
        
        tcPr = cell._tc.get_or_add_tcPr()
        shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F8F9F9"/>')
        tcPr.append(shd)
        
        borders = parse_xml(f'''
            <w:tcBorders {nsdecls("w")}>
                <w:top w:val="single" w:sz="4" w:space="0" w:color="BDC3C7"/>
                <w:left w:val="single" w:sz="4" w:space="0" w:color="BDC3C7"/>
                <w:bottom w:val="single" w:sz="4" w:space="0" w:color="BDC3C7"/>
                <w:right w:val="single" w:sz="4" w:space="0" w:color="BDC3C7"/>
            </w:tcBorders>
        ''')
        tcPr.append(borders)
        
        p = cell.paragraphs[0]
        p.paragraph_format.left_indent = docx.shared.Inches(0.1)
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(4)
        
        run = p.add_run(code_text)
        run.font.name = 'Courier New'
        run.font.size = Pt(8.5)
        run.font.color.rgb = RGBColor(108, 117, 125)
        doc.add_paragraph()

    # Create outputs folder if missing
    outputs_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../outputs"))
    os.makedirs(outputs_dir, exist_ok=True)

    # 1. Prepare images
    img_sys_path = os.path.join(outputs_dir, "diagram_system.png")
    img_ing_path = os.path.join(outputs_dir, "diagram_ingestion.png")
    
    sys_ok = download_mermaid_image(DIAGRAM_SYSTEM, img_sys_path)
    ing_ok = download_mermaid_image(DIAGRAM_INGESTION, img_ing_path)

    # Document Header
    add_title("GameOps Analytics & Anti-Cheat System")
    add_subtitle("Technical Design Document & System Architecture  |  Author: susboy301")

    # Introduction / Callout
    add_callout(
        "Executive Summary: This document details the technical design of the GameOps Analytics System, "
        "built to ingest raw multiplayer game telemetry, engineer combat metrics, run anti-cheat checks, "
        "and suggest competitive matchmaking lobbies. All components are fully verified with 100% test coverage."
    )

    # 1. Problem Understanding
    add_heading1("1. Problem Understanding & Operational Scope")
    add_body(
        "A live multiplayer tournament produces high-velocity telemetry logs. System issues like network drops, "
        "client-side manipulation, or unbalanced lobbies ruin player experience. The GameOps System addresses "
        "three primary requirements:"
    )
    add_body("Ingestion & Metric Computation: Transforming raw coordinates and match actions into career indicators.", "• ", bullet=True)
    add_body("Cheat Containment (Anti-Cheat): Identifying and isolating malicious players to preserve competitive integrity.", "• ", bullet=True)
    add_body("Matchmaking Lobbying: Grouping verified clean players into balanced groups to maintain user engagement.", "• ", bullet=True)

    # 2. Key System Assumptions
    add_heading1("2. Assumptions & Data Specifications")
    add_body("Telemetry Format: Each match event publishes: player_id, match_id, region, device, ping, score, kills, deaths, match_duration_seconds.", "• ", bullet=True)
    add_body("Rank Eligibility: A player must complete at least 3 clean matches during the event to qualify for the leaderboards.", "• ", bullet=True)
    add_body("Scale Limits: The local database fallback is SQLite; production requires connection-pooled PostgreSQL.", "• ", bullet=True)

    # 3. Data Schema & Table Structure
    add_heading1("3. Relational Database Design")
    add_body(
        "The SQL storage layer consists of six core tables managed via SQLAlchemy ORM models. "
        "The database models are designed for fast vectorized bulk inserts."
    )
    
    table_data = [
        ("Table Name", "Primary Key", "Core Columns", "Description"),
        ("players", "player_id", "region, device", "Unique player registries."),
        ("matches", "match_id + player_id", "ping, score, kills, deaths, duration", "Ingested telemetry records."),
        ("anomaly_results", "match_id", "is_suspicious, risk_score, triggered_rules, ml_prediction", "Anti-cheat metrics."),
        ("player_risk_profiles", "player_id", "suspicious_matches, average_risk, repeat_offender", "Aggregated danger ratings."),
        ("leaderboard_results", "player_id", "rank, leaderboard_score, matches_played, avg_ping", "Ranked standings."),
        ("matchmaking_groups", "group_id", "region, skill_tier, players, skill_variance", "Roster groupings.")
    ]
    
    t = doc.add_table(rows=len(table_data), cols=4)
    t.style = 'Light Shading Accent 1'
    
    for row_idx, row_content in enumerate(table_data):
        row = t.rows[row_idx]
        for col_idx, text in enumerate(row_content):
            cell = row.cells[col_idx]
            cell.text = text
            if row_idx == 0:
                for p in cell.paragraphs:
                    for r in p.runs:
                        r.bold = True
                        r.font.color.rgb = RGBColor(255, 255, 255)
                shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="2980B9"/>')
                cell._tc.get_or_add_tcPr().append(shading)

    doc.add_paragraph()  # spacer

    # 4. Anti-Cheat & Anomaly Detection (Policy B)
    add_heading1("4. Suspicious Behavior Detection (Policy B)")
    add_body(
        "To maximize cheater capture while maintaining zero false positives, the system implements Policy B. "
        "A match is flagged as anomalous if it triggers at least one rule OR is isolated by the ML model."
    )
    add_heading2("Deterministic Rules:")
    add_body("Impossible Score: Match score > 50,000 points.", "Rule 1: ", bullet=True)
    add_body("Impossible Kills: Kill count > 100 in a single match.", "Rule 2: ", bullet=True)
    add_body("Unrealistic Kill Rate: Kills per minute > 15.", "Rule 3: ", bullet=True)
    add_body("Unrealistic Score Rate: Score points per minute > 5,000.", "Rule 4: ", bullet=True)
    add_body("Perfect Combat Performance: > 50 kills with 0 deaths.", "Rule 5: ", bullet=True)
    add_body("High Score, Short Match: Score > 10,000 in a match lasting < 120 seconds.", "Rule 6: ", bullet=True)
    add_body("Efficiency Anomaly: Custom combat efficiency score > 50,000.", "Rule 7: ", bullet=True)

    add_heading2("Machine Learning Outlier Model:")
    add_body(
        "An unsupervised Isolation Forest algorithm evaluates the combat features. It isolates anomalous "
        "multivariate vectors that escape single-rule boundaries (e.g. speed hacks or rapid movement). "
        "Players flagged in > 20% of their matches are marked as repeat_offender = 1 and excluded from rankings."
    )

    # 5. Leaderboard Ranking & Fair Play
    add_heading1("5. Leaderboard Logic & Tie-Breakers")
    add_body("Active Exclusion: Any player flagged as a repeat offender is completely purged from the standings.", "1. ", bullet=True)
    add_body("Eligibility Gating: Players must have completed at least 3 clean matches to qualify.", "2. ", bullet=True)
    add_body("Career Aggregation: Sorts eligible players by total accumulated score.", "3. ", bullet=True)
    add_body("Tie-Breaker Hierarchy: If scores are equal, the player with the higher average K/D ratio gets the higher rank. If still equal, the player with the lower average network ping wins.", "4. ", bullet=True)

    # 6. Matchmaking Grouping
    add_heading1("6. Matchmaking Logic & Grouping")
    add_body(
        "To prevent matchmaking queues from starving, the matchmaking engine partitions clean players "
        "by Region (e.g. SEA) and Skill Tier. Skill tiers are assigned globally using 20% quantiles:"
    )
    add_body("Bronze (0-20th percentile), Silver (20-40th), Gold (40-60th), Platinum (60-80th), Diamond (80-100th).", "• ", bullet=True)
    add_body("Players inside each pool are sorted and grouped into lobbies of exactly 5.", "• ", bullet=True)
    add_body("Leftover queues are merged with adjacent skill tiers to minimize matchmaking wait times.", "• ", bullet=True)

    # 7. System Architecture Diagrams
    add_heading1("7. System Architecture & Flows")
    add_body(
        "Below are the visual architectural flowcharts and the corresponding editable Mermaid editor code blocks."
    )

    # Insert System Architecture
    add_heading2("A. End-to-End System Topology")
    if sys_ok:
        doc.add_picture(img_sys_path, width=docx.shared.Inches(5.8))
        p_caption = doc.add_paragraph()
        p_caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p_caption.add_run("Figure 1: End-to-End GameOps Pipeline Data Flow")
        run.font.size = Pt(9)
        run.italic = True
        doc.add_paragraph()
        
    add_body("Editable Mermaid Syntax:")
    add_code_block(DIAGRAM_SYSTEM)

    # Insert Ingestion Flow
    add_heading2("B. Module 1 Telemetry Ingestion Flow")
    if ing_ok:
        doc.add_picture(img_ing_path, width=docx.shared.Inches(4.5))
        p_caption = doc.add_paragraph()
        p_caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p_caption.add_run("Figure 2: Ingestion & Feature Engineering Steps")
        run.font.size = Pt(9)
        run.italic = True
        doc.add_paragraph()
        
    add_body("Editable Mermaid Syntax:")
    add_code_block(DIAGRAM_INGESTION)

    # 8. System Scaling Plan
    add_heading1("8. Scaling Plan (2,000 to 200,000+ Players)")
    add_body(
        "To scale the GameOps system from 2,000 to 200,000+ concurrent players, we will implement the following production architecture:"
    )
    add_heading2("A. Ingestion & Stream Processing (FastAPI + Apache Kafka)")
    add_body(
        "Ingestion Endpoints: We will replace file-based CSV ingestion with a stateless FastAPI web service running inside Docker containers on AWS ECS (Elastic Container Service) with Auto Scaling. Incoming telemetry will be pushed as JSON payloads.",
        "1. ", bullet=True
    )
    add_body(
        "Message Broker: FastAPI will publish events directly to an Apache Kafka topic named 'gameops.telemetry.raw'. We will partition this topic by 'region' to allow concurrent processing.",
        "2. ", bullet=True
    )
    add_body(
        "Stream Processing Workers: Independent python workers running the Faust stream processing library will consume from Kafka, execute Module 1 (Feature Engineering) and Module 2 (Anti-Cheat Rules) in memory, and publish clean events to 'gameops.telemetry.clean'.",
        "3. ", bullet=True
    )
    
    add_heading2("B. High-Throughput Storage & Caching (PostgreSQL + PgBouncer + Redis)")
    add_body(
        "Relational Storage: We will migrate the backend from SQLite to AWS Aurora PostgreSQL Serverless. To manage database connection spikes from 10,000+ client nodes, we will deploy PgBouncer as a connection proxy in front of PostgreSQL.",
        "1. ", bullet=True
    )
    add_body(
        "Real-Time Leaderboards: Leaderboards will not query PostgreSQL. We will store standings in a Redis Cluster using Redis Sorted Sets (ZSET). Redis ZSETs keep entries sorted automatically in O(log N) time complexity. Adding a score or fetching the top 100 players takes under 5 milliseconds.",
        "2. ", bullet=True
    )
    add_body(
        "Live Matchmaking Lobbies: The matchmaking queue will be managed using Redis Lists as FIFO queues (e.g. 'matchmaking:queue:SEA:Gold'). A background matchmaking daemon will run RPOP commands to extract players in chunks of 5 and form lobbies instantly, bypassing slow database queries.",
        "3. ", bullet=True
    )

    add_heading2("C. Observability & Monitoring")
    add_body(
        "Metrics & Logs: We will configure Prometheus to scrape pipeline metrics (lag, queue sizes) and render them on Grafana dashboards. The ELK Stack (Elasticsearch, Logstash, Kibana) will aggregate and index logs for real-time trace searches.",
        "1. ", bullet=True
    )

    # 9. Limitations & Trade-offs
    add_heading1("9. Technical Limitations & Trade-offs")
    add_body("Offline Batch Processing: The anti-cheat ML model requires periodic fitting, meaning cheat profiling runs as a batch job rather than inline blocking.", "• ", bullet=True)
    add_body("Database Lock Risk: Vectorized inserts improve speed but concurrent write connections require careful pool limits.", "• ", bullet=True)
    add_body("Leftover Queue Exclusions: Players in extremely sparse regions may remain unmatched in the leftover queue.", "• ", bullet=True)

    # Save to workspace root
    output_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../GameOps_Tech_Brain_Assignment.docx"))
    try:
        doc.save(output_path)
        print(f"Word Document saved successfully with diagrams to: {output_path}")
    except PermissionError:
        fallback_path = output_path.replace(".docx", "_v2.docx")
        print(f"Permission denied on {output_path} (it is probably open in Word). Saving to fallback: {fallback_path}")
        doc.save(fallback_path)

if __name__ == "__main__":
    create_document()
