"""
CivicLens AI — Daily AI Discovery Model
Stores Gemini/AI-generated daily scheme opportunities per user.
"""

from datetime import datetime, date

from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, Date
from sqlalchemy.orm import relationship

from app.core.database import Base


class AIDailyDiscovery(Base):
    __tablename__ = "ai_daily_discoveries"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    scheme_id = Column(Integer, nullable=True, index=True)
    title = Column(String(500), nullable=False)
    insight = Column(Text, default="")
    priority = Column(String(20), default="normal")  # normal, high, urgent
    score = Column(Integer, default=60)
    discovery_date = Column(Date, default=date.today, index=True)
    source_model = Column(String(80), default="heuristic")
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", backref="daily_discoveries")
