"""
Конфигурационный файл с настройками проекта
"""

import os
import logging
from typing import Dict, Any
from pathlib import Path

# Настройки логирования
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
LOG_LEVEL = logging.INFO
LOG_FILE = Path('logs/app.log')
LOG_FILE.parent.mkdir(exist_ok=True)

# Настройки моделей
MODEL_CONFIG: Dict[str, Any] = {
    'qwen2.5:14b': {
        'temperature': 0.7,
        'top_p': 0.9,
        'max_tokens': 1000,
    }
}

# OpenRouter настройки
OPENROUTER_API_KEY = os.getenv('OPENROUTER_API_KEY', '')
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

# HTTP настройки
HTTP_TIMEOUT = 5
HTTP_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'ru,en-US;q=0.7,en;q=0.3',
    'Connection': 'keep-alive',
}

# Настройки кэширования
CACHE_TTL = 3600  # 1 час
CACHE_SIZE = 100

# Регулярные выражения
EMAIL_PATTERN = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
PHONE_PATTERN = r'''(?x)
    (?:
        (?:\+7|8)[- ]?\(?\d{3}\)?[- ]?\d{3}[- ]?\d{2}[- ]?\d{2} |  # RU формат
        \+\d{1,3}[- ]?\d{3}[- ]?\d{3}[- ]?\d{4} |                  # Международный
        \(\d{3}\)[- ]?\d{3}[- ]?\d{4}                              # US формат
    )
'''
LINKEDIN_PATTERN = r'linkedin\.com/(?:company/|in/)[a-zA-Z0-9_-]+'
TELEGRAM_PATTERN = r't\.me/[a-zA-Z0-9_]+'
TWITTER_PATTERN = r'twitter\.com/[a-zA-Z0-9_]+'

# Настройки агентов
HUNTER_MAX_RETRIES = 3
SCOUT_TIMEOUT = 10
DETECTIVE_MAX_URLS = 5
NEGOTIATOR_MAX_LENGTH = 2000

# Настройки SMTP
SMTP_TIMEOUT = 30
