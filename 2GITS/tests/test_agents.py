"""
Тесты для агентов
"""

import pytest
from unittest.mock import patch, MagicMock
from agents import run_hunter_agent, run_scout_agent, run_detective_agent

def test_hunter_agent():
    """Тест агента Хантер"""
    with patch('agents.search_internet') as mock_search:
        mock_search.return_value = 'Компания А, Компания Б'
        result = run_hunter_agent('IT компании', count=2)
        assert len(result) <= 2
        assert isinstance(result, list)
        mock_search.assert_called_once()

def test_scout_agent():
    """Тест агента Скаут"""
    with patch('agents.search_internet') as mock_search:
        mock_search.return_value = 'domain.com новости о компании'
        result = run_scout_agent('Тестовая Компания')
        assert isinstance(result, dict)
        assert 'domain' in result
        assert 'news' in result

def test_detective_agent():
    """Тест агента Детектив"""
    with patch('requests.get') as mock_get:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.text = '<html>test@example.com</html>'
        mock_get.return_value = mock_response
        
        result = run_detective_agent('example.com', 'Тест')
        assert '@' in result

if __name__ == '__main__':
    pytest.main([__file__])
