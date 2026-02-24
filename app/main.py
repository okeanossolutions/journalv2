from fastapi import FastAPI, Depends, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import os
import datetime
import pytz
import pandas as pd

from app.models.database import init_db, get_db
from app.models.trade import Trade
from app.services.schwab_service import SchwabService

app = FastAPI(title="Trader Data & Risk Engine")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize DB
init_db()

# Static files and templates
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")

# Initialize Schwab Service
try:
    schwab_service = SchwabService()
except Exception as e:
    print(f"Failed to initialize SchwabService: {e}")
    schwab_service = None

@app.get("/api/history/{symbol}")
async def get_history(symbol: str, start: str = None, end: str = None, freq_type: str = "minute", freq: int = 5):
    """API endpoint to fetch price history for a given symbol and time window."""
    if not schwab_service:
        raise HTTPException(status_code=400, detail="Schwab service not initialized")
    
    now = datetime.datetime.now(datetime.timezone.utc)
    try:
        if start:
            start_dt = datetime.datetime.fromisoformat(start.replace('Z', '+00:00'))
        else:
            start_dt = now - datetime.timedelta(days=2)
            
        if end:
            end_dt = datetime.datetime.fromisoformat(end.replace('Z', '+00:00'))
        else:
            end_dt = now
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid date format: {e}")

    # For minute data, we still add the buffer
    if freq_type == "minute" and start and end:
        start_dt -= datetime.timedelta(hours=1)
        end_dt += datetime.timedelta(hours=1)

    history = schwab_service.get_price_history(symbol, start_dt, end_dt, frequency_type=freq_type, frequency=freq)
    candles = history.get("candles", [])
    formatted_candles = []
    csv_data = []
    
    for c in candles:
        ts_sec = int(c["datetime"] / 1000)
        # Robust volume check: Schwab uses 'volume' or 'totalVolume'
        vol = c.get("volume") or c.get("totalVolume") or 0
        
        formatted_candles.append({
            "time": ts_sec, "open": c["open"], "high": c["high"], "low": c["low"], "close": c["close"], "volume": vol
        })
        
        # Capture data for CSV
        csv_data.append({
            "date": datetime.datetime.fromtimestamp(ts_sec, tz=datetime.timezone.utc).strftime('%Y-%m-%d %H:%M:%S'),
            "open": c["open"],
            "high": c["high"],
            "low": c["low"],
            "close": c["close"],
            "volume": vol
        })
    
    if csv_data:
        df = pd.DataFrame(csv_data)
        base_path = os.path.dirname(os.path.abspath(__file__))
        pdata_dir = os.path.join(base_path, "static", "PDATA")
        os.makedirs(pdata_dir, exist_ok=True)
        # Distinguish filename by frequency (e.g. SYMBOL_minute_123.csv vs SYMBOL_daily_123.csv)
        csv_filename = os.path.join(pdata_dir, f"{symbol}_{freq_type}_{int(start_dt.timestamp())}.csv")
        try:
            df.to_csv(csv_filename, index=True)
            print(f"!!! SUCCESS !!! {freq_type} CSV saved to: {csv_filename}")
        except Exception as e:
            print(f"!!! ERROR SAVING CSV !!!: {e}")
    
    return {"symbol": symbol, "candles": formatted_candles}

# Custom Jinja2 filter for formatting timestamps in ET
def format_datetime_et(value: datetime.datetime):
    if value is None:
        return ""
    et_tz = pytz.timezone("America/New_York")
    if value.tzinfo is None:
        value = pytz.utc.localize(value)
    et_dt = value.astimezone(et_tz)
    return et_dt.strftime("%Y-%m-%d %H:%M:%S")

templates.env.filters["format_datetime_et"] = format_datetime_et

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request, db: Session = Depends(get_db)):
    if not schwab_service:
        return templates.TemplateResponse("error.html", {"request": request, "message": "Schwab Authentication Required."})
    
    accounts = schwab_service.get_account_numbers()
    if not accounts:
         return templates.TemplateResponse("error.html", {"request": request, "message": "No Schwab accounts found."})
    
    account_hash = accounts[0]['hashValue']
    account_obj = schwab_service.get_account_details(account_hash)
    if not account_obj:
         return templates.TemplateResponse("error.html", {"request": request, "message": "Failed to fetch account details."})

    account_details = account_obj.raw_data
    balances = account_details.get("securitiesAccount", {}).get("currentBalances", {})
    equity = balances.get("equity", 0)
    positions = account_details.get("securitiesAccount", {}).get("positions", [])
    
    total_invested = 0
    processed_positions = []
    for pos in positions:
        symbol = pos.get("instrument", {}).get("symbol")
        qty = pos.get("longQuantity", 0) + pos.get("shortQuantity", 0)
        mkt_val = pos.get("marketValue", 0)
        avg_price = pos.get("averagePrice", 0)
        total_invested += mkt_val
        concentration = (mkt_val / equity * 100) if equity > 0 else 0
        processed_positions.append({
            "symbol": symbol, "quantity": qty, "market_value": mkt_val, "average_price": avg_price, 
            "concentration": concentration, "risk_warning": concentration > 15
        })

    invested_pct = (total_invested / equity * 100) if equity > 0 else 0
    return templates.TemplateResponse("dashboard.html", {
        "request": request, "balances": balances, "total_invested": total_invested, 
        "invested_pct": invested_pct, "positions": processed_positions, "account_hash": account_hash
    })

@app.get("/journal", response_class=HTMLResponse)
async def journal(request: Request, view: str = "individual", db: Session = Depends(get_db)):
    trades = db.query(Trade).order_by(Trade.timestamp.asc()).all()
    grouped_trades = []
    completed_trades = []

    if view == "grouped":
        et_tz = pytz.timezone("America/New_York")
        groups = {}
        for t in trades:
            dt_et = pytz.utc.localize(t.timestamp).astimezone(et_tz).date()
            key = (dt_et, t.symbol)
            if key not in groups:
                groups[key] = {"date": dt_et, "symbol": t.symbol, "total_qty": 0, "weighted_price": 0, "sides": set(), "fills_count": 0}
            g = groups[key]
            g["total_qty"] += t.quantity
            g["weighted_price"] += (t.price * t.quantity)
            g["sides"].add(t.side)
            g["fills_count"] += 1
        for g in groups.values():
            g["avg_price"] = g["weighted_price"] / g["total_qty"] if g["total_qty"] > 0 else 0
            g["side_display"] = "/".join(sorted(list(g["sides"])))
            grouped_trades.append(g)
        grouped_trades.sort(key=lambda x: (x["date"], x["symbol"]), reverse=True)

    elif view == "completed":
        inventory = {}
        for t in trades:
            if t.symbol not in inventory: inventory[t.symbol] = []
            inventory[t.symbol].append(t)
            current_fills = inventory[t.symbol]
            net_qty = sum(f.quantity if f.side == "OPENING" else -f.quantity for f in current_fills)
            if abs(net_qty) < 0.00001 and len(current_fills) > 1:
                entry_time = current_fills[0].timestamp
                exit_time = current_fills[-1].timestamp
                total_impact = sum(f.net_amount for f in current_fills)
                completed_trades.append({
                    "symbol": t.symbol, "entry_time": entry_time, "exit_time": exit_time,
                    "duration": str(exit_time - entry_time).split('.')[0],
                    "total_qty": sum(f.quantity for f in current_fills if f.side == "OPENING"),
                    "pnl": total_impact,
                    "pnl_percent": (total_impact / abs(sum(f.net_amount for f in current_fills if f.side == "OPENING")) * 100) if total_impact != 0 else 0,
                    "fills": len(current_fills)
                })
                inventory[t.symbol] = []
        completed_trades.reverse()

    individual_trades = sorted(trades, key=lambda x: x.timestamp, reverse=True)
    return templates.TemplateResponse("journal.html", {
        "request": request, "trades": individual_trades, "grouped_trades": grouped_trades, 
        "completed_trades": completed_trades, "view": view
    })

@app.post("/api/close-all")
async def close_all():
    if not schwab_service: raise HTTPException(status_code=400, detail="Schwab service not initialized")
    accounts = schwab_service.get_account_numbers()
    if accounts:
        account_hash = accounts[0]['hashValue']
        results = schwab_service.close_all_positions(account_hash)
        return {"status": "success", "results": results}
    return {"status": "error", "message": "No account found"}

@app.post("/api/close-position/{symbol}")
async def close_position(symbol: str):
    """Liquidate a specific position immediately."""
    print(f"!!! ACTION !!! REQUEST TO CLOSE POSITION: {symbol}")
    if not schwab_service: 
        print("ERROR: Schwab service NOT INITIALIZED")
        raise HTTPException(status_code=400, detail="Schwab service not initialized")
    
    accounts = schwab_service.get_account_numbers()
    if accounts:
        account_hash = accounts[0]['hashValue']
        print(f"DEBUG: Found account hash, proceeding to close {symbol}")
        result = schwab_service.close_single_position(account_hash, symbol)
        print(f"DEBUG: Close position result: {result}")
        return result
    print("ERROR: No Schwab account found")
    return {"status": "error", "message": "No account found"}

@app.post("/sync")
async def sync_data(days_back: int = None, db: Session = Depends(get_db)):
    accounts = schwab_service.get_account_numbers()
    if accounts:
        account_hash = accounts[0]['hashValue']
        count = schwab_service.sync_transactions(db, account_hash, days_back=days_back)
        return {"status": "success", "new_fills": count}
    return {"status": "error", "message": "No account found"}

@app.post("/journal/note/{trade_id}")
async def update_note(trade_id: int, notes: str = Form(...), db: Session = Depends(get_db)):
    trade = db.query(Trade).filter(Trade.id == trade_id).first()
    if trade:
        trade.notes = notes
        db.commit()
    return RedirectResponse(url="/journal", status_code=303)
