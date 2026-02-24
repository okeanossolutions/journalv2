from sqlalchemy import Column, String, Float, DateTime, Text, Integer
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class Trade(Base):
    __tablename__ = 'trades'

    id = Column(Integer, primary_key=True, autoincrement=True)
    activity_id = Column(String, nullable=False, index=True)  # Schwab's transaction ID
    symbol = Column(String, nullable=False, index=True)
    side = Column(String, nullable=False)  # OPENING, CLOSING
    instruction = Column(String)  # BUY, SELL
    price = Column(Float, nullable=False)
    quantity = Column(Float, nullable=False)
    net_amount = Column(Float)  # Total cost/proceeds
    timestamp = Column(DateTime, nullable=False)  # Stored in UTC
    order_id = Column(String)
    notes = Column(Text)

    def __repr__(self):
        return f"<Trade(symbol='{self.symbol}', side='{self.side}', quantity={self.quantity}, price={self.price})>"
