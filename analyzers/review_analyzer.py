# analyzers/review_analyzer.py
import os
import json
import re
from collections import Counter
from typing import Dict, List, Tuple, Any
from utils.logger import setup_logger
from storage import JSONStorage
logger = setup_logger(__name__)


class ReviewAnalyzer:
    """
    Анализатор отзывов для подсчета статистики по плюсам, минусам и рейтингам.
    """
    
    def __init__(self):
        self.pluses_counter = Counter()
        self.minuses_counter = Counter()
        self.ratings = []
        self.total_reviews = 0
        self.storage = JSONStorage(storage_type="analysis")
        
    def load_reviews_from_file(self, filename: str) -> List[Dict[str, Any]]:
        """
        Загрузка отзывов из JSON файла.
        
        Args:
            filename: Путь к JSON файлу с отзывами
            
        Returns:
            Список отзывов
        """
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                reviews = json.load(f)
            
            logger.info(f"✅ Загружено {len(reviews)} отзывов из {filename}")
            return reviews
            
        except Exception as e:
            logger.error(f"❌ Ошибка загрузки файла {filename}: {e}")
            raise
    
    def analyze_reviews(self, reviews: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Основной анализ отзывов.
        
        Args:
            reviews: Список отзывов для анализа
            
        Returns:
            Словарь с результатами анализа
        """
        self.total_reviews = len(reviews)
        logger.info(f"🔍 Анализируем {self.total_reviews} отзывов...")
        
        # Сбрасываем счетчики
        self.pluses_counter.clear()
        self.minuses_counter.clear()
        self.ratings = []
        
        # Анализируем каждый отзыв
        for review in reviews:
            self._analyze_single_review(review)
        
        # Формируем результаты
        return self._compile_results()
    
    def _analyze_single_review(self, review: Dict[str, Any]):
        """
        Анализ одного отзыва.
        
        Args:
            review: Данные отзыва
        """
        # Обрабатываем рейтинг
        rating = self._extract_rating(review.get('rating', ''))
        if rating is not None:
            self.ratings.append(rating)
        
        # Обрабатываем плюсы
        pluses = review.get('pluses', '')
        if pluses and pluses.strip():
            self._process_pluses(pluses)
        
        # Обрабатываем минусы
        minuses = review.get('minuses', '')
        if minuses and minuses.strip():
            self._process_minuses(minuses)
    
    def _extract_rating(self, rating_str: str) -> float:
        """
        Извлечение числового значения рейтинга из строки.
        
        Args:
            rating_str: Строка с рейтингом
            
        Returns:
            Числовое значение рейтинга или None если не удалось извлечь
        """
        if not rating_str:
            return None
        
        try:
            # Ищем числа в строке (например: "5", "4.5", "3 из 5")
            numbers = re.findall(r'\d+\.?\d*', rating_str)
            if numbers:
                rating = float(numbers[0])
                # Нормализуем рейтинг к шкале 1-5
                if rating > 5:
                    rating = rating / 2  # Если рейтинг 10-балльный
                return min(5, max(1, rating))  # Ограничиваем диапазон 1-5
        except (ValueError, IndexError):
            pass
        
        return None
    
    def _process_pluses(self, pluses_text: str):
        """
        Обработка текста плюсов и добавление в счетчик.
        
        Args:
            pluses_text: Текст с плюсами
        """
        phrases = self._split_into_phrases(pluses_text)
        for phrase in phrases:
            if phrase and len(phrase) > 2:  # Игнорируем слишком короткие фразы
                self.pluses_counter[phrase] += 1
    
    def _process_minuses(self, minuses_text: str):
        """
        Обработка текста минусов и добавление в счетчик.
        
        Args:
            minuses_text: Текст с минусами
        """
        phrases = self._split_into_phrases(minuses_text)
        for phrase in phrases:
            if phrase and len(phrase) > 2:  # Игнорируем слишком короткие фразы
                self.minuses_counter[phrase] += 1
    
    def _split_into_phrases(self, text: str) -> List[str]:
        """
        Разделение текста на отдельные фразы.
        
        Args:
            text: Исходный текст
            
        Returns:
            Список фраз
        """
        # Разделяем по точкам, запятым, точкам с запятой и переносам строк
        phrases = re.split(r'[.,;!\?]\s*|\n+', text)
        
        # Очищаем и фильтруем фразы
        cleaned_phrases = []
        for phrase in phrases:
            phrase = phrase.strip()
            if phrase and len(phrase) > 2:
                # Приводим к нижнему регистру для группировки
                cleaned_phrases.append(phrase.lower())
        
        return cleaned_phrases
    
    def _compile_results(self) -> Dict[str, Any]:
        """
        Компиляция результатов анализа.
        
        Returns:
            Словарь с результатами
        """
        # Статистика по рейтингам
        rating_stats = self._calculate_rating_stats()
        
        # Топ плюсов и минусов
        top_pluses = self.pluses_counter.most_common(10)
        top_minuses = self.minuses_counter.most_common(10)
        
        # Общая статистика
        reviews_with_pluses = sum(1 for count in self.pluses_counter.values())
        reviews_with_minuses = sum(1 for count in self.minuses_counter.values())
        
        return {
            'total_reviews': self.total_reviews,
            'rating_statistics': rating_stats,
            'top_pluses': [
                {'phrase': phrase, 'count': count, 'percentage': (count / self.total_reviews) * 100}
                for phrase, count in top_pluses
            ],
            'top_minuses': [
                {'phrase': phrase, 'count': count, 'percentage': (count / self.total_reviews) * 100}
                for phrase, count in top_minuses
            ],
            'summary': {
                'unique_pluses': len(self.pluses_counter),
                'unique_minuses': len(self.minuses_counter),
                'reviews_with_pluses': reviews_with_pluses,
                'reviews_with_minuses': reviews_with_minuses,
                'reviews_with_rating': len(self.ratings)
            }
        }
    
    def _calculate_rating_stats(self) -> Dict[str, Any]:
        """
        Расчет статистики по рейтингам.
        
        Returns:
            Словарь со статистикой рейтингов
        """
        if not self.ratings:
            return {
                'average_rating': 0,
                'min_rating': 0,
                'max_rating': 0,
                'rating_distribution': {},
                'total_ratings': 0
            }
        
        avg_rating = sum(self.ratings) / len(self.ratings)
        min_rating = min(self.ratings)
        max_rating = max(self.ratings)
        
        # Распределение рейтингов
        rating_dist = Counter()
        for rating in self.ratings:
            # Округляем до целого для распределения
            rounded_rating = round(rating)
            rating_dist[rounded_rating] += 1
        
        # Преобразуем в процентное соотношение
        rating_dist_percentage = {
            rating: {
                'count': count,
                'percentage': (count / len(self.ratings)) * 100
            }
            for rating, count in rating_dist.items()
        }
        
        return {
            'average_rating': round(avg_rating, 2),
            'min_rating': min_rating,
            'max_rating': max_rating,
            'rating_distribution': rating_dist_percentage,
            'total_ratings': len(self.ratings)
        }
    
    def print_analysis_report(self, analysis_results: Dict[str, Any]):
        """
        Красивый вывод результатов анализа.
        
        Args:
            analysis_results: Результаты анализа
        """
        print("\n" + "=" * 80)
        print("📊 ДЕТАЛЬНЫЙ АНАЛИЗ ОТЗЫВОВ")
        print("=" * 80)
        
        # Основная статистика
        print(f"📈 ОБЩАЯ СТАТИСТИКА:")
        print(f"   • Всего отзывов: {analysis_results['total_reviews']}")
        print(f"   • Уникальных плюсов: {analysis_results['summary']['unique_pluses']}")
        print(f"   • Уникальных минусов: {analysis_results['summary']['unique_minuses']}")
        print(f"   • Отзывов с плюсами: {analysis_results['summary']['reviews_with_pluses']}")
        print(f"   • Отзывов с минусами: {analysis_results['summary']['reviews_with_minuses']}")
        print(f"   • Отзывов с рейтингом: {analysis_results['summary']['reviews_with_rating']}")
        
        # Статистика рейтингов
        rating_stats = analysis_results['rating_statistics']
        if rating_stats['total_ratings'] > 0:
            print(f"\n⭐ СТАТИСТИКА РЕЙТИНГОВ:")
            print(f"   • Средний рейтинг: {rating_stats['average_rating']}/5")
            print(f"   • Минимальный рейтинг: {rating_stats['min_rating']}/5")
            print(f"   • Максимальный рейтинг: {rating_stats['max_rating']}/5")
            print(f"   • Распределение рейтингов:")
            for rating, dist in sorted(rating_stats['rating_distribution'].items()):
                stars = '★' * rating + '☆' * (5 - rating)
                print(f"     {stars} {rating}/5: {dist['count']} отзывов ({dist['percentage']:.1f}%)")
        
        # Топ плюсов
        if analysis_results['top_pluses']:
            print(f"\n✅ ТОП-10 ПЛЮСОВ (из {analysis_results['total_reviews']} отзывов):")
            for i, plus in enumerate(analysis_results['top_pluses'], 1):
                print(f"   {i:2d}. {plus['phrase']}")
                print(f"       📊 {plus['count']} отзывов ({plus['percentage']:.1f}%)")
        
        # Топ минусов
        if analysis_results['top_minuses']:
            print(f"\n❌ ТОП-10 МИНУСОВ (из {analysis_results['total_reviews']} отзывов):")
            for i, minus in enumerate(analysis_results['top_minuses'], 1):
                print(f"   {i:2d}. {minus['phrase']}")
                print(f"       📊 {minus['count']} отзывов ({minus['percentage']:.1f}%)")
        
        print("=" * 80)
    
    def save_analysis_results(self, analysis_results: Dict[str, Any], filename: str = None):
        """
        Сохранение результатов анализа в JSON файл.
        
        Args:
            analysis_results: Результаты анализа
            filename: Имя файла для сохранения
        """
        if not filename:
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"analysis_results_{timestamp}.json"
        
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(analysis_results, f, ensure_ascii=False, indent=2)
            
            logger.info(f"✅ Результаты анализа сохранены в: {filename}")
            return filename
            
        except Exception as e:
            logger.error(f"❌ Ошибка сохранения результатов анализа: {e}")
            raise


# Функции для удобного использования
def analyze_reviews_file(filename: str) -> Dict[str, Any]:
    """
    Быстрый анализ файла с отзывами.
    
    Args:
        filename: Путь к JSON файлу с отзывами
        
    Returns:
        Результаты анализа
    """
    analyzer = ReviewAnalyzer()
    reviews = analyzer.load_reviews_from_file(filename)
    results = analyzer.analyze_reviews(reviews)
    analyzer.print_analysis_report(results)
    
    # АВТОМАТИЧЕСКИ сохраняем результаты анализа через анализатор
    if results['total_reviews'] > 0:
        base_name = os.path.splitext(os.path.basename(filename))[0]
        analysis_filename = analyzer.save_analysis_results(results, f"analysis_{base_name}.json")
        print(f"\n✅ Результаты анализа автоматически сохранены в: {analysis_filename}")
    
    return results  


def compare_multiple_files(filepaths: List[str]) -> Dict[str, Any]:
    """
    Сравнительный анализ нескольких файлов с отзывами.
    
    Args:
        filepaths: Список путей к JSON файлам
        
    Returns:
        Сравнительные результаты
    """
    comparison_results = {}
    
    for filepath in filepaths:
        print(f"\n🔍 Анализируем файл: {filepath}")
        try:
            analyzer = ReviewAnalyzer()
            reviews = analyzer.load_reviews_from_file(filepath)
            results = analyzer.analyze_reviews(reviews)
            comparison_results[filepath] = results
            analyzer.print_analysis_report(results)
        except Exception as e:
            print(f"❌ Ошибка анализа файла {filepath}: {e}")
    
    return comparison_results