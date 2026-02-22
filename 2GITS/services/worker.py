"""
Фоновый воркер для обработки email рассылок
"""
import time
from datetime import datetime
import logging
from typing import Optional
from db import db, EmailSequence
from .emailer import EmailService

logger = logging.getLogger(__name__)

class EmailWorker:
    def __init__(self, smtp_config: dict, sleep_interval: int = 300):
        self.email_service = EmailService(smtp_config)
        self.sleep_interval = sleep_interval
        self.running = False
        
    def start(self):
        """Запускает воркер"""
        self.running = True
        logger.info("Email worker запущен")
        
        while self.running:
            try:
                # Получаем активные sequences
                sequences = db.get_active_sequences()
                
                for sequence in sequences:
                    # Получаем email получателя
                    lead = db.get_lead(sequence.lead_id)
                    if not lead:
                        continue
                        
                    contacts = db.get_lead_contacts(lead.id)
                    if not contacts or not contacts.emails:
                        continue
                        
                    # Отправляем следующее письмо в цепочке
                    self.email_service.process_sequence(sequence, contacts.emails[0])
                    
            except Exception as e:
                logger.error(f"Ошибка в email worker: {e}")
                
            time.sleep(self.sleep_interval)
            
    def stop(self):
        """Останавливает воркер"""
        self.running = False
        logger.info("Email worker остановлен")
