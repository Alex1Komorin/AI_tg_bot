# utils/request_manager.py

import time
import random
import requests
import os
from typing import Optional

from config import PARSER_CONFIG, USER_AGENTS
from utils.logger import setup_logger

# Создаем логгер для этого модуля
logger = setup_logger(__name__)


class RequestManager:
    """
    Класс для управления HTTP запросами с задержками и повторными попытками.
    """
    
    def __init__(self, config: Optional[dict] = None):
        """
        Инициализация менеджера запросов.
        
        Args:
            config (dict, optional): Конфигурация. Если None, используется дефолтная
        """
        self.config = config or PARSER_CONFIG
        self.session = requests.Session()
        self.request_count = 0
        self.debug_dir = "debug_htmls"
        self._ensure_debug_dir()
        self.setup_session()
    
    def _ensure_debug_dir(self) -> None:
        """Создает папку для debug HTML если ее нет."""
        if not os.path.exists(self.debug_dir):
            os.makedirs(self.debug_dir)
            logger.debug(f"Создана папка для debug HTML: {self.debug_dir}")
    
    def setup_session(self) -> None:
        """Настройка HTTP сессии с заголовками."""
        self.session.headers.update({
            'User-Agent': random.choice(USER_AGENTS),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'ru-RU,ru;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
        })
        logger.debug("HTTP сессия настроена")
    
    def random_delay(self, min_delay: Optional[float] = None, 
                    max_delay: Optional[float] = None) -> None:
        """
        Случайная задержка между запросами.
        
        Args:
            min_delay (float): Минимальная задержка в секундах
            max_delay (float): Максимальная задержка в секундах
        """
        min_delay = min_delay or self.config['REQUEST_DELAY_MIN']
        max_delay = max_delay or self.config['REQUEST_DELAY_MAX']
        
        delay = random.uniform(min_delay, max_delay)
        logger.debug(f"Задержка: {delay:.2f} секунд")
        time.sleep(delay)
    
    def safe_request(self, url: str, max_retries: Optional[int] = None, 
                    debug_filename: Optional[str] = None) -> Optional[requests.Response]:
        """
        Безопасный HTTP запрос с повторными попытками и обработкой ошибок.
        
        Args:
            url (str): URL для запроса
            max_retries (int, optional): Максимальное количество попыток
            debug_filename (str, optional): Имя файла для сохранения debug HTML
            
        Returns:
            Optional[requests.Response]: Ответ сервера или None при ошибке
        """
        max_retries = max_retries or self.config['MAX_RETRIES']
        
        for attempt in range(max_retries):
            try:
                self.random_delay()
                self.request_count += 1
                
                logger.info(f"Запрос #{self.request_count}: {url} (попытка {attempt + 1})")
                
                response = self.session.get(
                    url, 
                    timeout=self.config['TIMEOUT'],
                    allow_redirects=True
                )
                
                if response.status_code == 200:
                    logger.debug(f"Успешный запрос: {url}")
                    
                    # Сохраняем debug HTML если указано имя файла
                    if debug_filename:
                        self._save_debug_html(response.content, debug_filename)
                    
                    return response
                
                elif response.status_code in [503, 507, 429]:
                    # Сервер просит подождать
                    wait_time = random.uniform(10, 30)
                    logger.warning(
                        f"Ошибка {response.status_code} для {url}. "
                        f"Ждем {wait_time:.1f} секунд..."
                    )
                    time.sleep(wait_time)
                
                else:
                    logger.error(f"HTTP ошибка {response.status_code} для {url}")
                    
            except requests.RequestException as e:
                logger.error(f"Ошибка запроса (попытка {attempt + 1}): {e}")
                
                if attempt < max_retries - 1:
                    retry_delay = random.uniform(10, 30)
                    logger.info(f"Повторная попытка через {retry_delay:.1f} секунд...")
                    time.sleep(retry_delay)
                else:
                    logger.error(f"Все {max_retries} попыток завершились ошибкой для {url}")
        
        return None
    
    def _save_debug_html(self, content: bytes, filename: str) -> None:
        """
        Сохраняет HTML контент в debug папку.
        
        Args:
            content: HTML контент
            filename: Имя файла
        """
        try:
            filepath = os.path.join(self.debug_dir, filename)
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content.decode('utf-8'))
            logger.debug(f"💾 Debug HTML сохранен: {filepath}")
        except Exception as e:
            logger.error(f"❌ Ошибка сохранения debug HTML: {e}")
    
    def get_request_stats(self) -> dict:
        """
        Получить статистику запросов.
        
        Returns:
            dict: Статистика запросов
        """
        return {
            'total_requests': self.request_count,
            'user_agent': self.session.headers.get('User-Agent')
        }
    
    def close(self) -> None:
        """Закрытие сессии."""
        self.session.close()
        logger.debug("HTTP сессия закрыта")