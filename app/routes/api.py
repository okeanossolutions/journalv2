@app.get("/api/history/{symbol}")
async def get_history(symbol: str, start: str = None, end: str = None):
    """API endpoint to fetch price history for a given symbol and time window."""
    print(f"!!! HIT !!! FETCH REQUEST: {symbol} | RAW START: {start} | RAW END: {end}")
    if not schwab_service:
        print("ERROR: Schwab service NOT INITIALIZED")
        raise HTTPException(status_code=400, detail="Schwab service not initialized")
    
    # If no start/end provided, default to last 2 days
    now = datetime.datetime.now(datetime.timezone.utc)
    try:
        if start:
            # Expected format: ISO string from JS
            start_dt = datetime.datetime.fromisoformat(start.replace('Z', '+00:00'))
        else:
            start_dt = now - datetime.timedelta(days=2)
            
        if end:
            end_dt = datetime.datetime.fromisoformat(end.replace('Z', '+00:00'))
        else:
            end_dt = now

        print(f"DEBUG: Processed DTs: {start_dt} to {end_dt}")
    except Exception as e:
        print(f"ERROR Parsing Dates: {e}")
        raise HTTPException(status_code=400, detail=f"Invalid date format: {e}")

    # Add buffer for context around the trade if specific times provided
    if start and end:
        start_dt -= datetime.timedelta(hours=1)
        end_dt += datetime.timedelta(hours=1)

    history = schwab_service.get_price_history(symbol, start_dt, end_dt)
    
    # Extract candles for the frontend
    candles = history.get("candles", [])
    formatted_candles = []
    csv_data = []
    
    for c in candles:
        ts_sec = int(c["datetime"] / 1000)
        vol = c.get("volume", 0)
        
        candle_obj = {
            "time": ts_sec,
            "open": c["open"],
            "high": c["high"],
            "low": c["low"],
            "close": c["close"],
            "volume": vol
        }
        formatted_candles.append(candle_obj)
        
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
        csv_filename = os.path.join(pdata_dir, f"{symbol}_{int(start_dt.timestamp())}_{int(end_dt.timestamp())}.csv")
        
        try:
            df.to_csv(csv_filename, index=True)
            print(f"!!! SUCCESS !!! CSV saved to: {csv_filename}")
        except Exception as e:
            print(f"!!! ERROR SAVING CSV !!!: {e}")
    else:
        print(f"No candles returned for {symbol} in this window.")

    return {"symbol": symbol, "candles": formatted_candles}
