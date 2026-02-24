import os
import datetime
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from schwab_auth import get_schwab_client
from app.models.trade import Trade

class SchwabService:
    def __init__(self):
        self.client = get_schwab_client()

    def get_account_numbers(self) -> List[Dict[str, str]]:
        """Fetches account numbers and hashValue for linked accounts."""
        try:
            return self.client.accounts.get_account_numbers()
        except Exception as e:
            print(f"Error fetching account numbers: {e}")
            return []

    def get_account_details(self, account_hash: str) -> Dict[str, Any]:
        """Fetches balances and positions for a specific account."""
        try:
            return self.client.accounts.get_account(account_hash, fields="positions")
        except Exception as e:
            print(f"Error fetching account details: {e}")
            return {}

    def sync_transactions(self, db: Session, account_hash: str, days_back: int = None) -> int:
        """Fetches transactions and saves new individual fills to the database."""
        try:
            now = datetime.datetime.now(datetime.timezone.utc)
            if days_back:
                start_date = now - datetime.timedelta(days=days_back)
            else:
                start_date = datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone.utc)
            
            start_str = start_date.strftime("%Y-%m-%dT%H:%M:%S.000Z")
            end_str = now.strftime("%Y-%m-%dT%H:%M:%S.000Z")
            
            transactions = self.client.accounts.get_transactions(
                account_number=account_hash, 
                start_date=start_str, 
                end_date=end_str,
                types="TRADE"
            )
            
            if not transactions:
                return 0

            new_fills_count = 0

            for tx in transactions:
                if tx.get("type") == "TRADE":
                    activity_id = tx.get("activityId")
                    raw_time = tx.get("transactionDate") or tx.get("time") or tx.get("settlementDate")
                    
                    if not raw_time:
                        continue

                    clean_time = str(raw_time).replace('Z', '+00:00')
                    try:
                        dt = datetime.datetime.fromisoformat(clean_time)
                    except ValueError:
                        dt = datetime.datetime.strptime(clean_time.split('T')[0], "%Y-%m-%d")
                        dt = dt.replace(tzinfo=datetime.timezone.utc)

                    transfer_items = tx.get("transferItems", [])
                    for item in transfer_items:
                        symbol = item.get("instrument", {}).get("symbol")
                        side = item.get("positionEffect") # OPENING/CLOSING
                        instruction = tx.get("instruction") # BUY/SELL
                        quantity = abs(item.get("amount", 0))
                        price = item.get("price", 0)
                        net_amount = tx.get("netAmount", 0)
                        
                        if not side or symbol == "CURRENCY_USD" or quantity == 0:
                            continue
                        
                        exists = db.query(Trade).filter(
                            Trade.activity_id == activity_id,
                            Trade.symbol == symbol,
                            Trade.side == side,
                            Trade.price == price,
                            Trade.quantity == quantity,
                            Trade.timestamp == dt
                        ).first()

                        if not exists:
                            new_trade = Trade(
                                activity_id=activity_id,
                                symbol=symbol,
                                side=side,
                                instruction=instruction,
                                price=price,
                                quantity=quantity,
                                net_amount=net_amount,
                                timestamp=dt,
                                order_id=tx.get("orderId"),
                                notes=""
                            )
                            db.add(new_trade)
                            new_fills_count += 1
            
            db.commit()
            return new_fills_count
        except Exception as e:
            print(f"Error syncing transactions: {e}")
            return 0

    def get_price_history(self, symbol: str, start_dt: datetime.datetime, end_dt: datetime.datetime, frequency_type: str = "minute", frequency: int = 5):
        """Fetches candles for a specific window."""
        try:
            start_ms = int(start_dt.timestamp() * 1000)
            end_ms = int(end_dt.timestamp() * 1000)
            
            endpoint = "/marketdata/v1/pricehistory"
            
            # PeriodType depends on frequencyType
            period_type = "day" if frequency_type == "minute" else "month"
            
            params = {
                "symbol": symbol,
                "periodType": period_type,
                "frequencyType": frequency_type,
                "frequency": frequency,
                "startDate": start_ms,
                "endDate": end_ms,
                "needExtendedHoursData": "true"
            }
            
            return self.client.get(endpoint, params=params)
        except Exception as e:
            print(f"Error in schwab_service.get_price_history: {e}")
            return {"candles": []}

    def place_order(self, account_hash: str, order_payload: Dict[str, Any]):
        """Places an order through Schwab API."""
        try:
            return self.client.orders.place_order(account_hash, order_payload)
        except Exception as e:
            print(f"Error placing order: {e}")
            return None
