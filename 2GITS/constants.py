"""
Константы проекта
"""
from enum import Enum

class LeadStatus(Enum):
    NEW = "new"
    CONTACTED = "contacted"
    REPLIED = "replied"
    MEETING = "meeting"
    DEAL = "deal"
    LOST = "lost"

class CampaignStatus(Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    ARCHIVED = "archived"

class NotificationType(Enum):
    NEW_LEAD = "new_lead"
    REPLY_RECEIVED = "reply_received"
    MEETING_SCHEDULED = "meeting_scheduled"
    DEAL_CLOSED = "deal_closed"
    ERROR = "error"

# Лимиты и настройки
MAX_LEADS_PER_DAY = 100
MAX_EMAILS_PER_DAY = 500
MIN_DELAY_BETWEEN_EMAILS = 60  # секунды

# Шаблоны писем
EMAIL_TEMPLATES = {
    "follow_up_1": """
    Добрый день!
    
    Написал вам на прошлой неделе по поводу {topic}.
    Хотел уточнить, успели ли вы ознакомиться с предложением?
    
    С уважением,
    {sender_name}
    """,
    
    "follow_up_2": """
    Добрый день!
    
    Закрываю цепочку писем. Если тема станет актуальной - буду рад пообщаться.
    
    Успехов в работе!
    {sender_name}
    """
}

# Промпты для LLM
PROMPTS = {
    "personalization": """
    Проанализируй информацию о компании и создай 2-3 пункта персонализации:
    
    Компания: {company_name}
    Информация: {company_info}
    
    Найди:
    1. Недавние достижения
    2. Проблемы или вызовы
    3. Планы развития
    """,
    
    "email_generation": """
    Напиши холодное письмо, используя технику AIDA:
    
    Внимание: {hook}
    Интерес: {pain_point}
    Желание: {value_prop}
    Действие: {cta}
    
    Правила:
    - Максимум 3 абзаца
    - Без спама и агрессии
    - Одно конкретное предложение
    """
}

# Интеграции
SUPPORTED_CRMS = [
    "amoCRM",
    "Bitrix24",
    "HubSpot",
    "Pipedrive"
]

# API эндпоинты
API_ENDPOINTS = {
    "leads": "/api/v1/leads",
    "campaigns": "/api/v1/campaigns",
    "analytics": "/api/v1/analytics",
    "webhooks": "/api/v1/webhooks"
}
