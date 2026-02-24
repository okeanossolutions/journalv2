# Trader Data & Risk Engine (Journal V2)

A high-performance trading dashboard and automated journal built with FastAPI, SQLite, and the Schwab API. This application provides real-time portfolio monitoring, risk management, and multi-timeframe trade analysis.

## 🚀 Key Features

### 1. Real-Time Dashboard
*   **Balance Tracking:** Live view of Total Equity, Cash, Margin, and Buying Power.
*   **Exposure Metrics:** Automatically calculates "Total Cash Invested" and "Percentage Invested" to monitor portfolio heat.
*   **Smart Positions Table:** 
    *   Dynamic sorting by Symbol, Qty, Market Value, or Exposure.
    *   Risk Warnings: Highlights positions exceeding a 15% concentration threshold.
    *   Single-Click Liquidation: Targeted "Close" buttons for individual tickers.

### 2. Automated Trade Journal
*   **Granular Fill Tracking:** Captures every discrete execution (Price, Qty, Net Amount, Instruction).
*   **Round-Trip Trade Analysis:** Automatically pairs entries and exits to calculate realized P&L ($ and %) and trade duration.
*   **Persistent Notes:** Add context to individual fills that stay in your database forever.
*   **Schwab Sync:** One-click synchronization to pull historical data (defaulting to all of 2026).

### 3. Multi-Timeframe Charting
*   **Interactive Split-View:** View trade executions on a 5-minute chart alongside a 3-month daily context chart.
*   **Volume Histograms:** Color-coded volume panes on both timeframes using dedicated price scales for clarity.
*   **Execution Markers:** Automated "Entry" and "Exit" arrows painted at the exact time of your fills.
*   **Data Audit (PDATA):** Every chart view automatically exports the raw data to `.csv` files in `app/static/PDATA/` for troubleshooting and external analysis.

## 🛠 Tech Stack
*   **Backend:** FastAPI (Python 3.10+)
*   **Database:** SQLite with SQLAlchemy ORM
*   **API Integration:** `schwab-py` (with manual overrides for high-reliability price history)
*   **Frontend:** Jinja2 Templates, Vanilla CSS (Dark Mode), and TradingView Lightweight Charts (JS).

## 📋 How to Use

### 1. Schwab Developer API Setup
To use this application, you must have an active Schwab Developer account:
1.  **Create Account:** Go to [Schwab Developer Portal](https://developer.schwab.com/) and register.
2.  **Create App:** Navigate to "Dashboard" -> "Create New App".
3.  **Callback URL:** Set your Redirect URI to `https://127.0.0.1:8182` (or your preferred port).
4.  **Wait for Approval:** It may take 24-48 hours for your "App Status" to show as **Ready for Use**.
5.  **Get Keys:** Copy your **App Key** (Client ID) and **App Secret**.

### 2. Configuration
Create a `.env` file in the project root with the following:
```env
SCHWAB_CLIENT_ID=your_app_key_here
SCHWAB_CLIENT_SECRET=your_app_secret_here
SCHWAB_REDIRECT_URI=https://127.0.0.1:8182
```

### 3. Initialization
1.  **Authentication:** Run the manual authenticator. It will provide a URL; log in, authorize, and paste the final redirect URL back into the terminal.
    ```powershell
    python manual_auth.py
    ```
2.  **Start the Server:**
    ```powershell
    python -m uvicorn app.main:app --host 0.0.0.0 --port 8002 --reload
    ```

### Workflow
*   **Syncing:** Click "Sync Fills" in the navigation bar to pull your latest trades from Schwab.
*   **Journaling:** Go to the "Journal" tab and select "Completed Trades" to see your P&L performance. Click the 📈 icon to analyze the setup.
*   **Risk Management:** Use the Dashboard to monitor position sizing. If a position gets too large, use the "Close" button to flatten it immediately.

## 📂 Project Structure
*   `/app/main.py`: Central logic, API routes, and UI controllers.
*   `/app/models/`: Database schema for trades and transactions.
*   `/app/services/`: Schwab API interaction layer.
*   `/app/static/PDATA/`: Auto-generated CSV exports of market data.
*   `/app/templates/`: UI layouts for the Dashboard and Journal.

---
*Status: V2.0 Operational - Individual Fill Engine & Multi-Timeframe Charts Active.*
