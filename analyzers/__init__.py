# analyzers/__init__.py
"""
Пакет для анализа собранных отзывов.
"""

from .review_analyzer import ReviewAnalyzer, analyze_reviews_file, compare_multiple_files

__all__ = ['ReviewAnalyzer', 'analyze_reviews_file', 'compare_multiple_files']