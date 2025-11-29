# models/__init__.py

from .review import Review

# Делаем класс Review доступным при импорте из папки models
__all__ = ['Review']