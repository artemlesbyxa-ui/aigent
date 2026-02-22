"""
Вспомогательные функции для проекта
"""

import time
from typing import Any, Callable, TypeVar, Dict, List, Optional
import json
import re
from functools import wraps

T = TypeVar('T')
JSON = Dict[str, Any]

def safe_json_extract(text: str) -> Optional[JSON]:
    """
    Безопасно извлекает JSON из текста
    """
    try:
        # Ищем JSON-блок в квадратных скобках или фигурных
        json_match = re.search(r'(\{.*\}|\[.*\])', text, re.DOTALL)
        if json_match:
            return json.loads(json_match.group(0))
        return None
    except Exception:
        return None

def normalize_contacts(emails: List[str], phones: List[str], socials: List[str]) -> Dict[str, List[str]]:
    """
    Нормализует контактные данные
    """
    return {
        "emails": sorted(list(set([e.lower().strip() for e in emails if e]))),
        "phones": sorted(list(set([p.strip() for p in phones if p]))),
        "social_links": sorted(list(set([s.strip() for s in socials if s])))
    }

def retry_with_backoff(
    retries: int = 3,
    backoff_in_seconds: int = 1
) -> Callable:
    """
    Декоратор для повторных попыток выполнения функции с экспоненциальной задержкой
    
    Args:
        retries: Количество попыток
        backoff_in_seconds: Начальная задержка в секундах
        
    Returns:
        Callable: Декорированная функция
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> T:
            retry_backoff = backoff_in_seconds
            last_exception = None
            
            for retry in range(retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if retry == retries - 1:
                        raise
                    time.sleep(retry_backoff)
                    retry_backoff *= 2
            
            raise last_exception
        return wrapper
    return decorator
