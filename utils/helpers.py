# utils/helpers.py (добавлен метод to_dict)
import re
import hashlib
from typing import Any, Optional
from datetime import datetime
import time


def clean_text(text: str) -> str:
    """
    Очистка текста от лишних пробелов и символов.
    
    Args:
        text (str): Исходный текст
        
    Returns:
        str: Очищенный текст
    """
    if not text:
        return ""
    
    # Убираем лишние пробелы, переносы строк
    text = re.sub(r'\s+', ' ', text)
    return text.strip()


def generate_id(*args) -> str:
    """
    Генерация уникального ID на основе переданных аргументов.
    
    Args:
        *args: Аргументы для генерации ID
        
    Returns:
        str: Уникальный ID (12 символов)
    """
    content = "_".join(str(arg) for arg in args)
    return hashlib.md5(content.encode('utf-8')).hexdigest()[:12]


def format_timestamp(timestamp: Optional[float] = None) -> str:
    """
    Форматирование временной метки в читаемый вид.
    
    Args:
        timestamp (float, optional): Временная метка. Если None, используется текущее время
        
    Returns:
        str: Отформатированная дата и время
    """
    if timestamp is None:
        timestamp = time.time()
    
    return datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d %H:%M:%S')


def validate_url(url: str) -> bool:
    """
    Простая валидация URL.
    
    Args:
        url (str): URL для проверки
        
    Returns:
        bool: True если URL валиден
    """
    pattern = re.compile(
        r'^https?://'  # http:// or https://
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain...
        r'localhost|'  # localhost...
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # ...or ip
        r'(?::\d+)?'  # optional port
        r'(?:/?|[/?]\S+)$', re.IGNORECASE)
    
    return pattern.match(url) is not None


def chunk_list(lst: list, chunk_size: int) -> list:
    """
    Разделение списка на chunks указанного размера.
    
    Args:
        lst (list): Исходный список
        chunk_size (int): Размер chunk'а
        
    Returns:
        list: Список chunks
    """
    return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]


def print_progress_bar(iteration: int, total: int, prefix: str = '', 
                      suffix: str = '', length: int = 50, fill: str = '█') -> None:
    """
    Вывод progress bar в консоль.
    
    Args:
        iteration (int): Текущая итерация
        total (int): Общее количество итераций
        prefix (str): Префикс для progress bar
        suffix (str): Суффикс для progress bar
        length (int): Длина progress bar в символах
        fill (str): Символ для заполнения
    """
    percent = ("{0:.1f}").format(100 * (iteration / float(total)))
    filled_length = int(length * iteration // total)
    bar = fill * filled_length + '-' * (length - filled_length)
    print(f'\r{prefix} |{bar}| {percent}% {suffix}', end='\r')
    
    # Print New Line on Complete
    if iteration == total:
        print()