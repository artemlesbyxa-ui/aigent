"""
Интеграция с популярными CRM системами
"""
from typing import Dict, Any, Optional
import requests
from abc import ABC, abstractmethod
from logger import setup_logger

logger = setup_logger(__name__)

class CRMProvider(ABC):
    @abstractmethod
    def create_lead(self, data: Dict[str, Any]) -> bool:
        pass
    
    @abstractmethod
    def update_status(self, lead_id: str, status: str) -> bool:
        pass

class AmoCRMProvider(CRMProvider):
    def __init__(self, domain: str, access_token: str):
        self.domain = domain
        self.headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }
        
    def create_lead(self, data: Dict[str, Any]) -> bool:
        try:
            response = requests.post(
                f"https://{self.domain}/api/v4/leads",
                headers=self.headers,
                json={"leads": [data]}
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"AmoCRM error: {e}")
            return False
            
    def update_status(self, lead_id: str, status: str) -> bool:
        try:
            response = requests.patch(
                f"https://{self.domain}/api/v4/leads/{lead_id}",
                headers=self.headers,
                json={"status_id": status}
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"AmoCRM error: {e}")
            return False

class BitrixProvider(CRMProvider):
    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url
        
    def create_lead(self, data: Dict[str, Any]) -> bool:
        try:
            response = requests.post(
                f"{self.webhook_url}/crm.lead.add",
                json={"fields": data}
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Bitrix24 error: {e}")
            return False
            
    def update_status(self, lead_id: str, status: str) -> bool:
        try:
            response = requests.post(
                f"{self.webhook_url}/crm.lead.update",
                json={
                    "id": lead_id,
                    "fields": {"STATUS_ID": status}
                }
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Bitrix24 error: {e}")
            return False

class CRMService:
    def __init__(self):
        self.providers: Dict[str, CRMProvider] = {}
        
    def add_provider(self, name: str, provider: CRMProvider):
        self.providers[name] = provider
        
    def create_lead(self, provider: str, data: Dict[str, Any]) -> bool:
        if provider in self.providers:
            return self.providers[provider].create_lead(data)
        return False
        
    def update_status(self, provider: str, lead_id: str, status: str) -> bool:
        if provider in self.providers:
            return self.providers[provider].update_status(lead_id, status)
        return False

crm_service = CRMService()
