# storage/json_storage.py

import json
import os
from datetime import datetime
from typing import List, Dict, Any
from utils.logger import setup_logger

logger = setup_logger(__name__)


class JSONStorage:
    """
    Класс для сохранения данных в JSON файлы.
    """
    
    def __init__(self, storage_type: str = "reviews"):
        """
        Инициализация хранилища.
        
        Args:
            storage_type: Тип хранилища - "searchs", "reviews", "analysis"
        """
        self.storage_type = storage_type
        self.output_dir = self._get_output_dir()
        self._ensure_output_dir()
    
    def _get_output_dir(self) -> str:
        """Получает путь к папке для сохранения."""
        base_dir = "outputs"
        subdirs = {
            "searchs": "searchs",
            "reviews": "reviews", 
            "analysis": "analysis"
        }
        
        return os.path.join(base_dir, subdirs.get(self.storage_type, "reviews"))
    
    def _ensure_output_dir(self) -> None:
        """Создает папку для output если ее нет."""
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
            logger.info(f"Создана папка для результатов: {self.output_dir}")
    
    def save_reviews_data(self, reviews_data: List[Dict[str, Any]], 
                         filename: str = None) -> str:
        """
        Сохраняет данные отзывов в JSON файл.
        
        Args:
            reviews_data: Список словарей с данными отзывов
            filename: Имя файла (если None, генерируется автоматически)
            
        Returns:
            Имя сохраненного файла
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"otzovik_{self.storage_type}_{timestamp}.json"
        
        filepath = os.path.join(self.output_dir, filename)
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(reviews_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"✅ Данные сохранены в: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"❌ Ошибка при сохранении в {filepath}: {e}")
            raise
    
    def load_reviews_data(self, filename: str) -> List[Dict[str, Any]]:
        """
        Загружает данные отзывов из JSON файла.
        
        Args:
            filename: Имя файла для загрузки
            
        Returns:
            Список словарей с данными отзывов
        """
        filepath = os.path.join(self.output_dir, filename)
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            logger.info(f"✅ Данные загружены из: {filepath}")
            return data
            
        except Exception as e:
            logger.error(f"❌ Ошибка при загрузке из {filepath}: {e}")
            raise
    
    def get_available_files(self) -> List[str]:
        """
        Получает список доступных файлов в папке хранилища.
        
        Returns:
            Список имен файлов
        """
        if not os.path.exists(self.output_dir):
            return []
        
        files = []
        for filename in os.listdir(self.output_dir):
            if filename.endswith('.json'):
                files.append(filename)
        
        return sorted(files)