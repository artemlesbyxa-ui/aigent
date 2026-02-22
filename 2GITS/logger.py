"""
Модуль логирования
"""

import logging
from config import LOG_FORMAT, LOG_LEVEL, LOG_FILE

def setup_logger(name: str) -> logging.Logger:
    """
    Создает и настраивает логгер
    
    Args:
        name: Имя логгера
        
    Returns:
        logging.Logger: Настроенный логгер
    """
    logger = logging.getLogger(name)
    logger.setLevel(LOG_LEVEL)
    
    # Файловый обработчик
    fh = logging.FileHandler(LOG_FILE)
    fh.setLevel(LOG_LEVEL)
    fh.setFormatter(logging.Formatter(LOG_FORMAT))
    logger.addHandler(fh)
    
    # Консольный обработчик
    ch = logging.StreamHandler()
    ch.setLevel(LOG_LEVEL)
    ch.setFormatter(logging.Formatter(LOG_FORMAT))
    logger.addHandler(ch)
    
    return logger
