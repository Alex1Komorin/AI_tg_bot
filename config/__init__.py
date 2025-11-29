# config/__init__.py

from .settings import PARSER_CONFIG, USER_AGENTS, LOGGING_CONFIG

# Делаем настройки доступными при импорте папки config
__all__ = ['PARSER_CONFIG', 'USER_AGENTS', 'LOGGING_CONFIG']