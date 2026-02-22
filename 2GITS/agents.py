import os
import re
import json
import requests
import smtplib
from email.message import EmailMessage
from typing import List, Dict, Optional
from functools import lru_cache
from bs4 import BeautifulSoup
from dataclasses import dataclass
from urllib3.util.retry import Retry
from requests.adapters import HTTPAdapter

from services.openrouter import OpenRouterClient
from tavily import TavilyClient
from dotenv import load_dotenv
from utils import safe_json_extract, normalize_contacts
from logger import setup_logger
from config import (
    HTTP_HEADERS,
    HTTP_TIMEOUT,
    EMAIL_PATTERN,
    PHONE_PATTERN,
    LINKEDIN_PATTERN,
    TELEGRAM_PATTERN,
    TWITTER_PATTERN
)

# Инициализация клиентов
llm = OpenRouterClient()
logger = setup_logger(__name__)

load_dotenv()
tavily_client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))


# ==========================================
# ИНСТРУМЕНТЫ (Tools)
# ==========================================

@lru_cache(maxsize=100)
def search_internet(query: str, depth: str = "basic") -> str:
    """Выполняет поиск в интернете с кэшированием результатов.

    Args:
        query (str): Поисковый запрос
        depth (str): Глубина поиска ('basic' или 'advanced')

    Returns:
        str: Результаты поиска в виде текста

    Raises:
        Exception: При ошибке поиска
    """
    logger.info(f"Поиск: '{query}'")
    try:
        response = tavily_client.search(query=query, search_depth=depth)
        search_results = []
        for result in response.get('results', []):
            search_results.append(
                f"URL: {result['url']}\n"
                f"Текст: {result['content']}\n"
                "---"
            )
        return "\n".join(search_results) if search_results else "Ничего не найдено."
    except Exception as e:
        logger.error(f"Ошибка Tavily: {str(e)}")
        return f"Ошибка поиска: {str(e)}"

# ==========================================
# АГЕНТЫ (Agents) - УРОВЕНЬ "МЕГА-УМНЫЕ"
# ==========================================

def run_hunter_agent(niche: str, count: int = 5) -> List[str]:
    """
    Агент 0: Хантер (Охотник). 
    Сам ищет новые компании на рынке и возвращает их списком (Python List).
    """
    print(f"🎯 Агент 'Хантер' вышел на охоту. Ищет {count} компаний в нише: '{niche}'...")
    
    # Формируем несколько поисковых запросов для большей точности
    search_queries = [
        f"крупнейшие {niche} рейтинг топ",
        f"ведущие компании {niche} список",
        f"лидеры рынка {niche} россия"
    ]
    
    all_data = ""
    for query in search_queries:
        try:
            print(f"🔍 Поиск по запросу: {query}")
            raw_data = search_internet(query, depth="advanced")
            all_data += raw_data + "\n\n"
        except Exception as e:
            print(f"⚠️ Ошибка при поиске: {str(e)}")
            continue
    
    # Инструкция для модели с улучшенным промптом
    full_prompt = (
        f"Ты - опытный аналитик рынка B2B. Твоя задача: найти {count} реально существующих компаний в нише '{niche}'.\n\n"
        "ВАЖНО: Нужны только крупные, проверенные компании. Никаких фейковых или несуществующих названий.\n\n"
        "Формат ответа: Строгий JSON-массив с названиями компаний.\n"
        "Пример: [\"Тинькофф Банк\", \"Альфа-Банк\", \"ВТБ\"]\n\n"
        f"Данные для анализа:\n{all_data}\n\n"
        "Если находишь меньше компаний чем нужно, верни сколько есть. Главное - качество и достоверность.\n"
        "ТОЛЬКО JSON-МАССИВ. Без пояснений и дополнительного текста."
    )

    max_retries = 3
    for attempt in range(max_retries):
        try:
            content = llm.chat(full_prompt).strip()
            json_match = re.search(r'\[.*\]', content, re.DOTALL)
            
            if json_match:
                companies_list = json.loads(json_match.group(0))
                if companies_list:
                    # Фильтруем пустые значения и дубликаты
                    companies_list = list(filter(None, companies_list))
                    companies_list = list(dict.fromkeys(companies_list))
                    
                    print(f"✅ Хантер нашел {len(companies_list)} компаний!")
                    return companies_list[:count]
                    
            print(f"⚠️ Попытка {attempt + 1}: Некорректный формат ответа")
            
        except json.JSONDecodeError:
            print(f"⚠️ Попытка {attempt + 1}: Ошибка парсинга JSON")
            continue
        except Exception as e:
            print(f"⚠️ Попытка {attempt + 1}: {str(e)}")
            continue
    
    print("❌ Хантер не смог найти компании после всех попыток")
    return []

def run_scout_agent(company_name: str) -> Dict[str, Optional[str]]:
    """
    Агент 1: Скаут. 
    Теперь возвращает структурированный словарь (dict): новости + домен отдельно.
    """
    print(f"🤖 Агент 'Скаут' изучает: {company_name}...")
    search_query = f"{company_name} новости 2025 2026 официальный сайт"
    search_data = search_internet(search_query)
    
    full_prompt = (
        f"Ты - AI-разведчик. Проанализируй компанию '{company_name}'.\n"
        "Найди в тексте ниже официальный домен компании (например, yandex.ru).\n"
        "Сделай краткую бизнес-выжимку (2-3 факта).\n\n"
        f"Данные:\n{search_data}\n\n"
        "Ответь СТРОГО в формате JSON:\n"
        '{\n"domain": "домен.ру или null",\n"news": "Твоя выжимка фактов"\n}'
    )

    try:
        content = llm.chat(full_prompt).strip()
        
        json_match = re.search(r'\{.*\}', content, re.DOTALL)
        if json_match:
            result = json.loads(json_match.group(0))
            print(f"✅ 'Скаут' собрал досье на {company_name}.")
            return result
        else:
            return {"domain": None, "news": "Не удалось структурировать новости."}
    except Exception as e:
         print(f"🔥 Ошибка Скаута: {e}")
         return {"domain": None, "news": "Ошибка разведки."}

from dataclasses import dataclass
from typing import List, Dict, Optional
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from bs4 import BeautifulSoup
import re
import json
from utils import safe_json_extract, normalize_contacts
from logger import setup_logger

logger = setup_logger(__name__)

@dataclass
class DetectiveResult:
    """Результаты работы детектива"""
    emails: List[str]
    phones: List[str] 
    social_links: List[str]

    def to_dict(self) -> Dict[str, List[str]]:
        return {
            "emails": self.emails,
            "phones": self.phones,
            "social_links": self.social_links
        }

def create_session() -> requests.Session:
    """Создает сессию с retry и таймаутами"""
    session = requests.Session()
    retry = Retry(
        total=3,
        backoff_factor=0.5,
        status_forcelist=[500, 502, 503, 504]
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount('http://', adapter)
    session.mount('https://', adapter)
    return session

def run_detective_agent(domain: str, company_name: str) -> Dict[str, List[str]]:
    """
    Агент 2: Интеллектуальный Детектив.
    Собирает контактные данные компании через парсинг сайта и OSINT.
    
    Args:
        domain: Домен компании
        company_name: Название компании
        
    Returns:
        Dict с найденными контактами:
        {
            'emails': список емейлов,
            'phones': список телефонов,
            'social_links': список соцсетей
        }
    """
    if not domain:
        return {
            'emails': [],
            'phones': [],
            'social_links': []
        }

    logger.info(f"Детектив начинает поиск контактов для {company_name} ({domain})")
    
    # Инициализируем результаты
    found_data = {
        'emails': set(),
        'phones': set(),
        'social_links': set()
    }
    
    # ПЛАН А: Парсинг сайта
    urls = [
        f"http://{domain}", 
        f"http://{domain}/contacts", 
        f"http://{domain}/about",
        f"http://{domain}/company",
        f"http://{domain}/ru/contacts",
        f"http://{domain}/ru/about"
    ]

    for url in urls:
        print(f"Сканирую {url}...")
        try:
            res = requests.get(url, headers=HTTP_HEADERS, timeout=HTTP_TIMEOUT, verify=True)
            res.raise_for_status()
            
            if res.status_code == 200:
                soup = BeautifulSoup(res.text, 'html.parser')
                page_text = soup.get_text()
                
                # Поиск емейлов
                emails = re.findall(EMAIL_PATTERN, page_text)
                for link in soup.find_all('a', href=True):
                    if 'mailto:' in link['href']:
                        email = link['href'].replace('mailto:', '').strip()
                        if re.match(EMAIL_PATTERN, email):
                            emails.append(email)
                
                # Фильтрация емейлов
                for email in emails:
                    if not email.lower().endswith(('.png', '.jpg', '.gif', '.css', '.js')):
                        found_data['emails'].add(email)
                
                # Поиск телефонов
                phones = re.findall(PHONE_PATTERN, page_text)
                found_data['phones'].update(phones)
                
                # Поиск соцсетей
                for link in soup.find_all('a', href=True):
                    href = link['href']
                    if re.search(LINKEDIN_PATTERN, href):
                        found_data['social_links'].add(f"LinkedIn: {href}")
                    elif re.search(TELEGRAM_PATTERN, href):
                        found_data['social_links'].add(f"Telegram: {href}")
                    elif re.search(TWITTER_PATTERN, href):
                        found_data['social_links'].add(f"Twitter: {href}")
                        
        except requests.exceptions.RequestException as e:
            print(f"Ошибка при запросе {url}: {str(e)}")
            continue
        except Exception as e:
            print(f"Неожиданная ошибка при обработке {url}: {str(e)}")
            continue
            
    # ПЛАН Б: OSINT-разведка
    if not any([found_data['emails'], found_data['phones'], found_data['social_links']]):
        print("⚠️ На сайте мало данных. Начинаю OSINT-разведку...")
        
        # Поиск через Tavily
        osint_queries = [
            f"contact email phone {company_name} {domain}",
            f"linkedin company {company_name}",
            f"telegram channel {company_name}"
        ]
        
        for query in osint_queries:
            try:
                osint_data = search_internet(query)
                
                # Поиск всех типов контактов в результатах
                found_data['emails'].update(re.findall(EMAIL_PATTERN, osint_data))
                found_data['phones'].update(re.findall(PHONE_PATTERN, osint_data))
                
                # Поиск соцсетей
                linkedin_matches = re.findall(LINKEDIN_PATTERN, osint_data)
                telegram_matches = re.findall(TELEGRAM_PATTERN, osint_data)
                twitter_matches = re.findall(TWITTER_PATTERN, osint_data)
                
                found_data['social_links'].update([f"LinkedIn: {url}" for url in linkedin_matches])
                found_data['social_links'].update([f"Telegram: {url}" for url in telegram_matches])
                found_data['social_links'].update([f"Twitter: {url}" for url in twitter_matches])
                
            except Exception as e:
                print(f"Ошибка OSINT-поиска: {str(e)}")
                continue
    
    # Конвертируем set в list для JSON-сериализации
    result = {
        'emails': list(found_data['emails']),
        'phones': list(found_data['phones']),
        'social_links': list(found_data['social_links'])
    }
    
    print(f"✅ Детектив завершил работу. Найдено: {len(result['emails'])} емейлов, "
          f"{len(result['phones'])} телефонов, {len(result['social_links'])} соцсетей")
    
    return result

@dataclass
class EmailSequence:
    """Последовательность писем"""
    initial_email: str
    follow_up_1: str
    follow_up_2: str

    def to_json(self) -> str:
        return json.dumps({
            "initial_email": self.initial_email,
            "follow_up_1": self.follow_up_1,
            "follow_up_2": self.follow_up_2
        }, ensure_ascii=False)

def run_negotiator_agent(
    company_name: str,
    company_info: str,
    target_role: str,
    our_product: str,
    generate_sequence: bool = False
) -> str:
    """
    Агент 3: Переговорщик с техникой AIDA и цепочкой писем.
    
    Args:
        company_name: Название компании
        company_info: Информация о компании
        target_role: Должность ЛПР
        our_product: Описание нашего продукта
        generate_sequence: Генерировать ли цепочку писем
        
    Returns:
        Dict с письмами:
        {
            'initial_email': str,
            'follow_up_1': str,
            'follow_up_2': str
        }
    """
    print(f"👔 'Переговорщик' пишет черновик для {company_name}...")
    
    # Шаг 1: Пишем черновик
    draft_prompt = (
        "Ты — топовый B2B-продавец. Напиши 'холодное' письмо на русском языке.\n"
        f"Кому: {target_role}\nКомпания: {company_name}\nФакты для персонализации: {company_info}\nНаш продукт: {our_product}\n\n"
        "Письмо должно быть коротким (3 абзаца), не спамным, заканчиваться вопросом. Выдай только текст."
    )
    
    try:
        draft_text = llm.chat(draft_prompt)
        
        # Шаг 2: Самокритика (Self-Reflection)
        print("🧠 'Переговорщик' проверяет свой черновик на 'спамность'...")
        critic_prompt = (
            f"Оцени это холодное письмо:\n\n{draft_text}\n\n"
            "Звучит ли оно как шаблонный спам? Есть ли в нем реальная персонализация? Слишком ли агрессивно мы продаем?\n"
            "Перепиши это письмо так, чтобы оно звучало максимально естественно, как от живого человека, и убрав агрессивные продажи. Выдай ТОЛЬКО улучшенный текст."
        )
        final_text = llm.chat(critic_prompt)
        
        # Формируем JSON с последовательностью писем
        sequence = {
            "initial_email": final_text,
            "follow_up_1": "" if not generate_sequence else llm.chat(
                "Напиши короткое follow-up письмо через 3 дня, " 
                f"напоминающее о предыдущем письме для {company_name}"
            ),
            "follow_up_2": "" if not generate_sequence else llm.chat(
                "Напиши финальное короткое письмо через 7 дней, " 
                f"закрывающее цепочку писем для {company_name}"
            )
        }
        
        print("✅ 'Переговорщик' утвердил финальную версию писем.")
        return json.dumps(sequence, ensure_ascii=False)
        
    except Exception as e:
        print(f"🔥 Ошибка Переговорщика: {e}")
        return "Ошибка генерации письма."
def run_mailer_agent(
    to_email: str,
    subject: str,
    body_text: str,
    smtp_server: str,
    port: int,
    login: str,
    password: str,
    sender_name: Optional[str] = None
) -> str:
    """
    Агент 4: Почтальон. Физически отправляет письмо через SMTP сервер.
    """
    print(f"📧 Агент 'Почтальон' готовит отправку на адрес: {to_email}...")
    
    # Забираем настройки из нашего сейфа .env
    smtp_server = os.getenv("SMTP_SERVER")
    smtp_port = os.getenv("SMTP_PORT")
    smtp_login = os.getenv("SMTP_LOGIN")
    smtp_password = os.getenv("SMTP_PASSWORD")
    sender_name = os.getenv("SENDER_NAME", "AI-Sales Agent")

    if not all([smtp_server, smtp_port, smtp_login, smtp_password]):
        return "⚠️ Ошибка: Настройки SMTP не заполнены в .env. Письмо не отправлено."

    try:
        # Создаем само письмо (конверт)
        msg = EmailMessage()
        msg.set_content(body_text)
        
        msg['Subject'] = subject
        msg['From'] = f"{sender_name} <{smtp_login}>"
        msg['To'] = to_email

        # Подключаемся к почтовому серверу и отправляем (используем SSL для безопасности)
        port = int(smtp_port)
        with smtplib.SMTP_SSL(smtp_server, port) as server:
            server.login(smtp_login, smtp_password)
            server.send_message(msg)
            
        print(f"✅ 'Почтальон' успешно доставил письмо!")
        return "Отправлено успешно."

    except Exception as e:
        print(f"🔥 Ошибка 'Почтальона': {e}")
        return f"Ошибка отправки: {e}"
