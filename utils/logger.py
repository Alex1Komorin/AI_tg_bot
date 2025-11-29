# utils/logger.py

import logging
import sys
import os
from typing import Optional

# Импортируем настройки из config
from config import LOGGING_CONFIG


def setup_logger(name: str, level: Optional[str] = None) -> logging.Logger:
    """
    Настройка и создание логгера.
    
    Args:
        name (str): Имя логгера (обычно __name__)
        level (str, optional): Уровень логирования. Если None, берется из настроек
    
    Returns:
        logging.Logger: Настроенный логгер
    """
    logger = logging.getLogger(name)
    
    # Если логгер уже настроен, возвращаем его
    if logger.handlers:
        return logger
    
    # Создаем папку для логов если ее нет
    log_dir = "logs"
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    # Устанавливаем уровень логирования
    log_level = level or LOGGING_CONFIG['level']
    logger.setLevel(getattr(logging, log_level.upper()))
    
    # Создаем форматтер
    formatter = logging.Formatter(LOGGING_CONFIG['format'])
    
    # Handler для записи в файл
    log_filepath = os.path.join(log_dir, LOGGING_CONFIG['file'])
    file_handler = logging.FileHandler(
        log_filepath, 
        encoding='utf-8'
    )
    file_handler.setFormatter(formatter)
    
    # Handler для вывода в консоль
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    
    # Добавляем handlers к логгеру
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    # Запрещаем передачу сообщений родительским логгерам
    logger.propagate = False
    
    return logger


def get_logger(name: str) -> logging.Logger:
    """
    Быстрое получение логгера (без дополнительной настройки).
    
    Args:
        name (str): Имя логгера
        
    Returns:
        logging.Logger: Логгер
    """
    return logging.getLogger(name)