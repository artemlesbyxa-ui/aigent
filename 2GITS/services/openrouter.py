"""
Клиент для работы с OpenRouter API
"""

import requests
from typing import Dict, Any, Optional
from config import OPENROUTER_API_KEY, OPENROUTER_BASE_URL
from logger import setup_logger

logger = setup_logger(__name__)

class OpenRouterClient:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or OPENROUTER_API_KEY
        self.base_url = OPENROUTER_BASE_URL
        
    def chat_completion(
        self,
        messages: list,
        model: str = "qwen2.5:14b",
        temperature: float = 0.7,
        max_tokens: int = 1000
    ) -> Dict[str, Any]:
        """
        Отправляет запрос к OpenRouter Chat API
        
        Args:
            messages: Список сообщений
            model: Модель для использования
            temperature: Температура генерации
            max_tokens: Максимальное количество токенов
            
        Returns:
            Dict с ответом от API
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "HTTP-Referer": "https://github.com/your-repo",  # Замените на ваш URL
            "Content-Type": "application/json"
        }
        
        data = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=data
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Ошибка OpenRouter API: {str(e)}")
            raise
