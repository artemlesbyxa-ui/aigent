"""
Сервис аналитики для отслеживания метрик
"""
from typing import Dict, Any, List
from datetime import datetime, timedelta
import sqlite3
from db import DB_PATH
from logger import setup_logger

logger = setup_logger(__name__)

class AnalyticsService:
    def get_campaign_stats(self, campaign_id: int) -> Dict[str, Any]:
        """Получает статистику по кампании"""
        with sqlite3.connect(DB_PATH) as conn:
            # Общие метрики
            total_leads = conn.execute(
                "SELECT COUNT(*) FROM leads WHERE campaign_id = ?",
                (campaign_id,)
            ).fetchone()[0]
            
            # Конверсии
            conversions = conn.execute("""
                SELECT 
                    SUM(CASE WHEN email_opened THEN 1 ELSE 0 END) as opens,
                    SUM(CASE WHEN email_replied THEN 1 ELSE 0 END) as replies,
                    SUM(CASE WHEN meeting_scheduled THEN 1 ELSE 0 END) as meetings,
                    SUM(CASE WHEN deal_closed THEN 1 ELSE 0 END) as deals,
                    SUM(conversion_value) as total_value
                FROM conversions c
                JOIN leads l ON c.lead_id = l.id
                WHERE l.campaign_id = ?
            """, (campaign_id,)).fetchone()
            
            # Считаем проценты
            opens = conversions[0] or 0
            replies = conversions[1] or 0
            meetings = conversions[2] or 0
            deals = conversions[3] or 0
            total_value = conversions[4] or 0
            
            if total_leads > 0:
                open_rate = (opens / total_leads) * 100
                reply_rate = (replies / total_leads) * 100
                meeting_rate = (meetings / total_leads) * 100
                deal_rate = (deals / total_leads) * 100
            else:
                open_rate = reply_rate = meeting_rate = deal_rate = 0
                
            return {
                "total_leads": total_leads,
                "metrics": {
                    "open_rate": round(open_rate, 1),
                    "reply_rate": round(reply_rate, 1),
                    "meeting_rate": round(meeting_rate, 1),
                    "deal_rate": round(deal_rate, 1)
                },
                "conversions": {
                    "opens": opens,
                    "replies": replies,
                    "meetings": meetings,
                    "deals": deals
                },
                "revenue": {
                    "total": total_value,
                    "average_deal": total_value / deals if deals > 0 else 0
                }
            }
            
    def get_daily_stats(self, days: int = 30) -> List[Dict[str, Any]]:
        """Получает ежедневную статистику за период"""
        with sqlite3.connect(DB_PATH) as conn:
            start_date = datetime.now() - timedelta(days=days)
            
            rows = conn.execute("""
                SELECT 
                    date(c.updated_at) as date,
                    COUNT(DISTINCT l.id) as new_leads,
                    SUM(CASE WHEN c.email_opened THEN 1 ELSE 0 END) as opens,
                    SUM(CASE WHEN c.email_replied THEN 1 ELSE 0 END) as replies,
                    SUM(CASE WHEN c.meeting_scheduled THEN 1 ELSE 0 END) as meetings,
                    SUM(CASE WHEN c.deal_closed THEN 1 ELSE 0 END) as deals,
                    SUM(c.conversion_value) as daily_value
                FROM conversions c
                JOIN leads l ON c.lead_id = l.id
                WHERE c.updated_at >= ?
                GROUP BY date(c.updated_at)
                ORDER BY date(c.updated_at)
            """, (start_date,)).fetchall()
            
            return [{
                "date": row[0],
                "new_leads": row[1],
                "opens": row[2],
                "replies": row[3],
                "meetings": row[4],
                "deals": row[5],
                "revenue": row[6]
            } for row in rows]
            
    def get_top_campaigns(self, limit: int = 5) -> List[Dict[str, Any]]:
        """Получает топ успешных кампаний"""
        with sqlite3.connect(DB_PATH) as conn:
            rows = conn.execute("""
                SELECT 
                    c.id,
                    c.name,
                    c.niche,
                    COUNT(DISTINCT l.id) as total_leads,
                    SUM(CASE WHEN cv.deal_closed THEN 1 ELSE 0 END) as deals,
                    SUM(cv.conversion_value) as total_value
                FROM campaigns c
                LEFT JOIN leads l ON c.id = l.campaign_id
                LEFT JOIN conversions cv ON l.id = cv.lead_id
                GROUP BY c.id
                ORDER BY total_value DESC
                LIMIT ?
            """, (limit,)).fetchall()
            
            return [{
                "id": row[0],
                "name": row[1],
                "niche": row[2],
                "total_leads": row[3],
                "deals": row[4],
                "revenue": row[5]
            } for row in rows]

analytics_service = AnalyticsService()
