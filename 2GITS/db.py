"""
База данных SQLite
"""
from datetime import datetime
import sqlite3
from dataclasses import dataclass
from typing import List, Optional, Dict
import json
from pathlib import Path

DB_PATH = Path("data/agency.db")
DB_PATH.parent.mkdir(exist_ok=True)

@dataclass
class Campaign:
    id: Optional[int]
    name: str
    niche: str
    target_role: str
    offer: str
    created_at: datetime
    status: str
    
@dataclass
class Lead:
    id: Optional[int]
    campaign_id: int
    company_name: str
    domain: str
    company_info: str
    created_at: datetime
    
@dataclass
class Contact:
    id: Optional[int]
    lead_id: int
    emails: List[str]
    phones: List[str]
    social_links: List[str]
    
@dataclass
class EmailSequence:
    id: Optional[int]
    lead_id: int
    initial_email: str
    follow_up_1: str
    follow_up_2: str
    next_send_at: Optional[datetime]
    sequence_step: int
    opt_out: bool

class Database:
    def __init__(self):
        self._init_db()
        
    def _init_db(self):
        """Инициализация базы данных"""
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS campaigns (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    niche TEXT NOT NULL,
                    target_role TEXT NOT NULL,
                    offer TEXT NOT NULL,
                    created_at TIMESTAMP NOT NULL,
                    status TEXT NOT NULL
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS leads (
                    id INTEGER PRIMARY KEY,
                    campaign_id INTEGER NOT NULL,
                    company_name TEXT NOT NULL,
                    domain TEXT NOT NULL,
                    company_info TEXT NOT NULL,
                    created_at TIMESTAMP NOT NULL,
                    FOREIGN KEY (campaign_id) REFERENCES campaigns (id)
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS contacts (
                    id INTEGER PRIMARY KEY,
                    lead_id INTEGER NOT NULL,
                    emails TEXT NOT NULL,
                    phones TEXT NOT NULL,
                    social_links TEXT NOT NULL,
                    FOREIGN KEY (lead_id) REFERENCES leads (id)
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS conversions (
                    id INTEGER PRIMARY KEY,
                    lead_id INTEGER NOT NULL,
                    email_opened BOOLEAN DEFAULT FALSE,
                    email_replied BOOLEAN DEFAULT FALSE,
                    meeting_scheduled BOOLEAN DEFAULT FALSE,
                    deal_closed BOOLEAN DEFAULT FALSE,
                    conversion_value DECIMAL(10,2),
                    updated_at TIMESTAMP NOT NULL,
                    FOREIGN KEY (lead_id) REFERENCES leads (id)
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS settings (
                    id INTEGER PRIMARY KEY,
                    key TEXT UNIQUE NOT NULL,
                    value TEXT NOT NULL,
                    updated_at TIMESTAMP NOT NULL
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS api_keys (
                    id INTEGER PRIMARY KEY,
                    service TEXT NOT NULL,
                    key TEXT NOT NULL,
                    is_active BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP NOT NULL,
                    expires_at TIMESTAMP
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS webhooks (
                    id INTEGER PRIMARY KEY,
                    url TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    is_active BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP NOT NULL,
                    last_called_at TIMESTAMP
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS email_sequences (
                    id INTEGER PRIMARY KEY,
                    lead_id INTEGER NOT NULL,
                    initial_email TEXT NOT NULL,
                    follow_up_1 TEXT NOT NULL,
                    follow_up_2 TEXT NOT NULL,
                    next_send_at TIMESTAMP,
                    sequence_step INTEGER NOT NULL DEFAULT 0,
                    opt_out BOOLEAN NOT NULL DEFAULT 0,
                    FOREIGN KEY (lead_id) REFERENCES leads (id)
                )
            """)
    
    def create_campaign(self, campaign: Campaign) -> int:
        """Создает новую кампанию"""
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.execute(
                """
                INSERT INTO campaigns (name, niche, target_role, offer, created_at, status)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (campaign.name, campaign.niche, campaign.target_role, 
                 campaign.offer, campaign.created_at, campaign.status)
            )
            return cursor.lastrowid
            
    def create_lead(self, lead: Lead) -> int:
        """Создает новый лид"""
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.execute(
                """
                INSERT INTO leads (campaign_id, company_name, domain, company_info, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (lead.campaign_id, lead.company_name, lead.domain,
                 lead.company_info, lead.created_at)
            )
            return cursor.lastrowid
            
    def save_contacts(self, contact: Contact):
        """Сохраняет контакты лида"""
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                """
                INSERT INTO contacts (lead_id, emails, phones, social_links)
                VALUES (?, ?, ?, ?)
                """,
                (contact.lead_id,
                 json.dumps(contact.emails),
                 json.dumps(contact.phones),
                 json.dumps(contact.social_links))
            )
            
    def save_sequence(self, sequence: EmailSequence):
        """Сохраняет email последовательность"""
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                """
                INSERT INTO email_sequences 
                (lead_id, initial_email, follow_up_1, follow_up_2, 
                next_send_at, sequence_step, opt_out)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (sequence.lead_id, sequence.initial_email,
                 sequence.follow_up_1, sequence.follow_up_2,
                 sequence.next_send_at, sequence.sequence_step,
                 sequence.opt_out)
            )
    
    def get_campaign(self, campaign_id: int) -> Optional[Campaign]:
        """Получает кампанию по ID"""
        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                "SELECT * FROM campaigns WHERE id = ?",
                (campaign_id,)
            ).fetchone()
            
            if row:
                return Campaign(**row)
            return None
            
    def get_campaign_leads(self, campaign_id: int) -> List[Lead]:
        """Получает все лиды кампании"""
        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT * FROM leads WHERE campaign_id = ?",
                (campaign_id,)
            ).fetchall()
            
            return [Lead(**row) for row in rows]
            
    def get_lead_contacts(self, lead_id: int) -> Optional[Contact]:
        """Получает контакты лида"""
        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                "SELECT * FROM contacts WHERE lead_id = ?",
                (lead_id,)
            ).fetchone()
            
            if row:
                return Contact(
                    id=row["id"],
                    lead_id=row["lead_id"],
                    emails=json.loads(row["emails"]),
                    phones=json.loads(row["phones"]),
                    social_links=json.loads(row["social_links"])
                )
            return None
            
    def get_lead(self, lead_id: int) -> Optional[Lead]:
        """Получает лид по ID"""
        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                "SELECT * FROM leads WHERE id = ?",
                (lead_id,)
            ).fetchone()
            
            if row:
                return Lead(**row)
            return None
                
    def get_active_sequences(self) -> List[EmailSequence]:
        """Получает активные email последовательности"""
        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("""
                SELECT * FROM email_sequences 
                WHERE opt_out = 0 
                AND sequence_step < 3
                AND (next_send_at IS NULL OR next_send_at <= datetime('now'))
            """).fetchall()
            
            return [EmailSequence(**row) for row in rows]
            
    def update_sequence(self, sequence: EmailSequence):
        """Обновляет статус email последовательности"""
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("""
                UPDATE email_sequences 
                SET sequence_step = ?,
                    next_send_at = ?,
                    opt_out = ?
                WHERE id = ?
            """, (
                sequence.sequence_step,
                sequence.next_send_at,
                sequence.opt_out,
                sequence.id
            ))

db = Database()
