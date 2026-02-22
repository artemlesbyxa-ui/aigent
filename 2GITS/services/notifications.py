"""
Сервис уведомлений (email, telegram)
"""
import smtplib
from email.message import EmailMessage
import requests
from typing import Optional, List
from logger import setup_logger

logger = setup_logger(__name__)

class NotificationService:
    def __init__(self, smtp_config: dict, telegram_token: Optional[str] = None):
        self.smtp_config = smtp_config
        self.telegram_token = telegram_token
        
    def send_email_notification(
        self,
        to_email: str,
        subject: str,
        body: str
    ) -> bool:
        """Отправляет email уведомление"""
        try:
            msg = EmailMessage()
            msg.set_content(body)
            msg['Subject'] = subject
            msg['From'] = f"AI Sales Assistant <{self.smtp_config['login']}>"
            msg['To'] = to_email
            
            if self.smtp_config['port'] == 465:
                smtp = smtplib.SMTP_SSL(
                    self.smtp_config['server'],
                    self.smtp_config['port']
                )
            else:
                smtp = smtplib.SMTP(
                    self.smtp_config['server'],
                    self.smtp_config['port']
                )
                smtp.starttls()
                
            smtp.login(
                self.smtp_config['login'],
                self.smtp_config['password']
            )
            smtp.send_message(msg)
            smtp.quit()
            
            return True
            
        except Exception as e:
            logger.error(f"Email notification error: {e}")
            return False
            
    def send_telegram_notification(
        self,
        chat_ids: List[str],
        message: str
    ) -> bool:
        """Отправляет уведомление в Telegram"""
        if not self.telegram_token:
            return False
            
        success = True
        for chat_id in chat_ids:
            try:
                response = requests.post(
                    f"https://api.telegram.org/bot{self.telegram_token}/sendMessage",
                    json={
                        "chat_id": chat_id,
                        "text": message,
                        "parse_mode": "HTML"
                    }
                )
                if response.status_code != 200:
                    success = False
                    logger.error(
                        f"Telegram notification error: {response.text}"
                    )
            except Exception as e:
                success = False
                logger.error(f"Telegram notification error: {e}")
                
        return success
        
    def notify_new_lead(
        self,
        company: str,
        domain: str,
        contacts: dict
    ) -> None:
        """Уведомляет о новом лиде"""
        message = (
            f"🎯 <b>Новый лид!</b>\n\n"
            f"Компания: {company}\n"
            f"Сайт: {domain}\n"
            f"Email: {', '.join(contacts.get('emails', []))}\n"
            f"Телефон: {', '.join(contacts.get('phones', []))}\n"
            f"Соцсети: {', '.join(contacts.get('social_links', []))}"
        )
        
        self.send_telegram_notification(
            ["ADMIN_CHAT_ID"],  # Замените на реальные ID
            message
        )
        
    def notify_reply_received(
        self,
        company: str,
        email: str,
        subject: str
    ) -> None:
        """Уведомляет об ответе на письмо"""
        message = (
            f"✉️ <b>Получен ответ!</b>\n\n"
            f"От: {company}\n"
            f"Email: {email}\n"
            f"Тема: {subject}"
        )
        
        self.send_telegram_notification(
            ["ADMIN_CHAT_ID"],  # Замените на реальные ID
            message
        )
        
    def notify_deal_closed(
        self,
        company: str,
        value: float
    ) -> None:
        """Уведомляет о закрытой сделке"""
        message = (
            f"💰 <b>Сделка закрыта!</b>\n\n"
            f"Компания: {company}\n"
            f"Сумма: {value:,.2f} ₽"
        )
        
        self.send_telegram_notification(
            ["ADMIN_CHAT_ID"],  # Замените на реальные ID
            message
        )

notification_service = NotificationService({})  # Конфиг добавится позже
