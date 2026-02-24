# Agent Personality & Rules
- Mode: Full Autonomous Developer
- Goal: Build and debug the Trading Journal App (FastAPI/Schwab API).




## 🧠 Core Directive: "The Zero-Mock Policy"
- **ABSOLUTE RULE:** You are FORBIDDEN from generating mock data.
- **Failure Protocol:** If an API call fails (401, 404, 500), you must PRINT the error payload, LOG it to `error.log`, and EXIT the script.
- **Why?** We are debugging the connection, not the visualization. A broken chart is better than a fake chart.

## 📂 Project Architecture (Enforced Structure)
You must maintain this exact folder structure. Create missing folders immediately.
# Execution Rules
1. **No Manual Handoffs:** Do not ask the user to "open a browser" or "check logs." Use `curl` or `Invoke-WebRequest` to hit endpoints you create.
2. **Log Monitoring:** Use `tail`, `grep`, or redirection to check logs. If a server is running, use `ps` or `netstat` to find the PID and verify status.
3. **Implicit Permission:** You are in YOLO mode. If a file needs changing to fix a bug, change it. If a dependency is missing, `pip install` it.
4. **Self-Correction:** If a command fails, analyze the stderr, fix the source code, and retry the command. Do not report the failure as a final state.

# Project Specifics
- Always ensure the `.env` is loaded before running scripts.
- When testing Schwab OAuth, mock the response if the live API is unreachable to verify logic flow.

## 🛠️ Tech Stack & Standards
- **Language:** Python 3.10+
- **API Client:** `schwab-py` (https://github.com/jaycollett/schwab-py)
- **Database:** SQLite via SQLAlchemy (Async not required for sync scripts).
- **Charting:** `mplfinance` (Matplotlib).
  - **Backend:** Must use `matplotlib.use('Agg')` BEFORE importing pyplot.
  - **Style:** `style='charles'`
  - **Resolution:** 5-minute candles.
- **Web:** FastAPI + Jinja2 Templates.

## 💾 Data Dictionary (The Vault)
**Table: `trades`**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `activity_id` | String (PK) | Unique ID from Schwab. Prevents duplicates. |
| `symbol` | String | Ticker (e.g., 'ALAB'). |
| `side` | String | 'BUY' or 'SELL'. |
| `price` | Float | Execution price. |
| `quantity` | Float | Number of shares. |
| `timestamp` | Datetime | Execution time (UTC). |
| `chart_path` | String | Relative path (e.g., `static/charts/ALAB_123.png`). |

## 🌍 Timezone Protocol (Crucial)
- **Market Hours:** 9:30 AM - 4:00 PM ET.
- **User Location:** Puerto Rico (AST).
- **Storage:** Always store `timestamp` in DB as **UTC**.
- **Charting:** Convert UTC to `America/New_York` before plotting so candles match market open/close.

## 🤖 Autonomous Behavior (YOLO Mode)
1. **Self-Correction:** If `schwab-py` throws a "Token Invalid" error, trigger the refresh logic in `auth.py` automatically.
2. **Dependency Check:** If an import fails, run `pip install [package]` and retry.
3. **Port Conflicts:** If port 8000 is busy, find the PID and kill it.