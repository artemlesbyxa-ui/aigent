"""
OpenRouter LLM клиент
"""
import os
import json
import requests
from typing import Dict, Any, List
from logger import setup_logger

logger = setup_logger(__name__)

class LLMClient:
    _instance = None
    
    def __init__(self):
        self.api_key = None
        self.model = "anthropic/claude-3.5-sonnet"
        self.api_url = "https://openrouter.ai/api/v1/chat/completions"
        
    @classmethod
    def get_instance(cls):
        if not cls._instance:
            cls._instance = LLMClient()
        return cls._instance
        
    def initialize(self, api_key: str):
        """Инициализация клиента с API ключом"""
        self.api_key = api_key

    def chat(self, prompt: str, system: str = None, temperature: float = 0.7) -> str:
        """
        Отправляет запрос к LLM и возвращает ответ
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "HTTP-Referer": "http://localhost:8501",
            "Content-Type": "application/json"
        }
        
        if not self.api_key:
            raise ValueError("LLM клиент не инициализирован. Установите OPENROUTER_API_KEY.")
            
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        
        data = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature
        }
        
        try:
            response = requests.post(
                self.api_url,
                headers=headers,
                json=data,
                timeout=30
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]
        except Exception as e:
            logger.error(f"Ошибка LLM запроса: {e}")
            raise

llm = LLMClient.get_instance()
