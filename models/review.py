# models/review.py (обновленная версия)
import hashlib
from dataclasses import dataclass, asdict
from typing import Optional


@dataclass
class Review:
    """
    Модель для представления отзыва с сайта otzovik.com
    """
    author: str                    # Автор отзыва
    karma: str                     # Карма автора
    rating: str                    # Рейтинг (1-5)
    review_text: str               # Основной текст отзыва
    pluses: str                    # Плюсы
    minuses: str                   # Минусы
    date: str                      # Дата отзыва
    page_number: int               # Номер страницы
    review_index: int              # Индекс отзыва на странице
    title: str = ""                # Заголовок отзыва
    id: Optional[str] = None       # Уникальный ID (генерируется автоматически)
    
    def __post_init__(self):
        """
        Автоматически вызывается после инициализации объекта.
        Генерируем ID если он не был передан.
        """
        if not self.id:
            self.id = self._generate_id()
    
    def _generate_id(self) -> str:
        """
        Генерирует уникальный ID на основе содержимого отзыва.
        """
        content = f"{self.author}_{self.title}_{self.date}_{self.page_number}_{self.review_index}"
        return hashlib.md5(content.encode('utf-8')).hexdigest()[:12]
    
    def to_dict(self) -> dict:
        """
        Конвертирует объект Review в словарь.
        
        Returns:
            dict: Словарь с данными отзыва
        """
        return asdict(self)
    
    def __str__(self) -> str:
        """Строковое представление отзыва"""
        return f"Review(id={self.id}, author={self.author}, rating={self.rating}, page={self.page_number})"
    
    def __repr__(self) -> str:
        """Представление для отладки"""
        return (f"Review(author='{self.author}', rating='{self.rating}', "
                f"title='{self.title[:20]}...', page={self.page_number})")