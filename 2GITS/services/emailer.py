"""
Сервис для отправки email сообщений
"""
import smtplib
from email.message import EmailMessage
from typing import Optional
from datetime import datetime, timedelta
import logging
from db import EmailSequence, db

logger = logging.getLogger(__name__)

class EmailService:
    def __init__(self, smtp_config: dict):
        self.smtp_config = smtp_config
        
    def send_email(self, to_email: str, subject: str, body: str) -> bool:
        """Отправляет одно email сообщение"""
        try:
            msg = EmailMessage()
            msg.set_content(body)
            msg['Subject'] = subject
            msg['From'] = f"{self.smtp_config.get('sender_name', 'AI Sales')} <{self.smtp_config['login']}>"
            msg['To'] = to_email

            if self.smtp_config['port'] == 465:
                smtp = smtplib.SMTP_SSL(self.smtp_config['server'], self.smtp_config['port'])
            else:
                smtp = smtplib.SMTP(self.smtp_config['server'], self.smtp_config['port'])
                smtp.starttls()
                
            smtp.login(self.smtp_config['login'], self.smtp_config['password'])
            smtp.send_message(msg)
            smtp.quit()
            
            logger.info(f"Email отправлен успешно на {to_email}")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка отправки email: {e}")
            return False
            
    def process_sequence(self, sequence: EmailSequence, to_email: str) -> bool:
        """Обрабатывает следующий шаг в email последовательности"""
        if sequence.opt_out:
            return False
            
        if not sequence.next_send_at or sequence.next_send_at > datetime.now():
            return False
            
        try:
            if sequence.sequence_step == 0:
                success = self.send_email(
                    to_email=to_email,
                    subject="Предложение сотрудничества",
                    body=sequence.initial_email
                )
                if success:
                    sequence.sequence_step = 1
                    sequence.next_send_at = datetime.now() + timedelta(days=3)
                    
            elif sequence.sequence_step == 1:
                success = self.send_email(
                    to_email=to_email,
                    subject="Re: Предложение сотрудничества",
                    body=sequence.follow_up_1
                )
                if success:
                    sequence.sequence_step = 2
                    sequence.next_send_at = datetime.now() + timedelta(days=4)
                    
            elif sequence.sequence_step == 2:
                success = self.send_email(
                    to_email=to_email,
                    subject="Re: Re: Предложение сотрудничества",
                    body=sequence.follow_up_2
                )
                if success:
                    sequence.sequence_step = 3
                    sequence.next_send_at = None
                    
            db.update_sequence(sequence)
            return success
            
        except Exception as e:
            logger.error(f"Ошибка обработки sequence: {e}")
            return False
