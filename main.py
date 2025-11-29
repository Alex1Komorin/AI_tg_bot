# main.py

import os
import sys
from datetime import datetime

# Добавляем путь к корневой папке проекта для импортов
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from parsers import OtzovikSearchParser, OtzovikParser
from analyzers import ReviewAnalyzer
from utils.logger import setup_logger
from storage import JSONStorage

# Настройка логирования
logger = setup_logger(__name__)


def main():
    """
    Основная функция для запуска интерактивного парсера otzovik.com
    """
    search_parser = None
    review_parser = None
    
    try:
        print("🎬 OTZOVIK INTERACTIVE PARSER")
        print("=" * 60)
        print("🔍 Этот парсер выполняет поиск по сайту и собирает отзывы")
        print("=" * 60)
        
        # Получаем поисковый запрос от пользователя
        search_query = input("\n🔍 Введите что вы хотите найти на Otzovik.com: ").strip()
        
        if not search_query:
            print("❌ Поисковый запрос не может быть пустым!")
            return
        
        print(f"\n🎯 Поисковый запрос: '{search_query}'")
        print("⏳ Инициализируем парсеры...")
        
        # Создаем экземпляры парсеров
        search_parser = OtzovikSearchParser()
        review_parser = OtzovikParser()
        
        logger.info("✅ Парсеры инициализированы")
        
        # Шаг 1: Поиск продуктов
        print(f"\n🔍 Выполняем поиск: '{search_query}'...")
        products = search_parser.search_products(search_query)
        
        if not products:
            print("❌ По вашему запросу ничего не найдено")
            return
        
        print(f"✅ Найдено продуктов: {len(products)}")
        
        # Показываем найденные продукты
        print("\n📦 НАЙДЕННЫЕ ПРОДУКТЫ:")
        print("-" * 50)
        for i, product in enumerate(products, 1):
            print(f"{i}. {product['title']}")
        
        # Выбор продуктов для парсинга
        print(f"\n🎯 Выберите продукты для парсинга отзывов:")
        print("   - Введите номера продуктов через запятую (например: 1,3,5)")
        print("   - Или введите 'all' для выбора всех продуктов")
        
        selection = input("Ваш выбор: ").strip().lower()
        
        if selection == 'all':
            selected_products = products
        else:
            try:
                selected_indices = [int(x.strip()) - 1 for x in selection.split(',')]
                selected_products = [products[i] for i in selected_indices if 0 <= i < len(products)]
            except (ValueError, IndexError):
                print("❌ Неверный формат ввода. Будут обработаны первые 3 продукта.")
                selected_products = products[:3]
        
        if not selected_products:
            print("❌ Не выбрано ни одного продукта")
            return
        
        # Настройка парсинга
        print(f"\n⚙️  НАСТРОЙКИ ПАРСИНГА:")
        try:
            max_pages = int(input("Сколько страниц отзывов парсить для каждого продукта? (по умолчанию 2): ") or "2")
            max_pages = max(1, min(max_pages, 10))  # Ограничиваем от 1 до 10 страниц
        except ValueError:
            max_pages = 2
            print("⚠️  Используем значение по умолчанию: 2 страницы")
        
        print(f"\n🚀 ЗАПУСКАЕМ ПАРСИНГ...")
        print(f"📦 Продуктов для обработки: {len(selected_products)}")
        print(f"📄 Страниц на продукт: {max_pages}")
        print("=" * 50)
        
        # Шаг 2: Парсинг отзывов для выбранных продуктов
        all_reviews = []
        
        for i, product in enumerate(selected_products, 1):
            print(f"\n🔄 Обрабатываем продукт {i}/{len(selected_products)}: {product['title']}")
            
            try:
                # Парсим отзывы для текущего продукта
                product_reviews = review_parser.get_all_reviews(product['url'], max_pages=max_pages)
                
                # Добавляем информацию о продукте к каждому отзыву
                for review in product_reviews:
                    review['product_title'] = product['title']
                    review['product_url'] = product['url']
                    review['search_query'] = search_query
                
                all_reviews.extend(product_reviews)
                print(f"✅ Собрано отзывов: {len(product_reviews)}")
                
            except Exception as e:
                logger.error(f"❌ Ошибка парсинга отзывов для '{product['title']}': {e}")
                print(f"❌ Ошибка при обработке продукта: {product['title']}")
                continue
        
        if not all_reviews:
            print("❌ Не удалось собрать ни одного отзыва")
            return
        
        # Шаг 3: Сохранение результатов
        print(f"\n💾 СОХРАНЯЕМ РЕЗУЛЬТАТЫ...")
        
        # Сохраняем результаты поиска
        search_storage = JSONStorage(storage_type="searchs")
        safe_query = "".join(c for c in search_query if c.isalnum() or c in (' ', '-', '_')).rstrip()
        safe_query = safe_query.replace(' ', '_')[:50]
        
        search_filename = search_storage.save_reviews_data(
            [{"search_query": search_query, "products": products, "selected_products": selected_products}],
            filename=f"search_{safe_query}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )
        
        # Сохраняем отзывы
        reviews_storage = JSONStorage(storage_type="reviews")
        reviews_filename = reviews_storage.save_reviews_data(
            all_reviews,
            filename=f"reviews_{safe_query}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )
        
        # Шаг 4: Анализ собранных отзывов
        print(f"\n📊 ЗАПУСКАЕМ АНАЛИЗ ОТЗЫВОВ...")
        analyzer = ReviewAnalyzer()
        analysis_results = analyzer.analyze_reviews(all_reviews)
        
        # Выводим подробную статистику парсинга
        print_detailed_statistics(all_reviews, search_parser, review_parser, search_query)
        
        # Выводим анализ отзывов
        analyzer.print_analysis_report(analysis_results)
        
        # Сохраняем результаты анализа
        analysis_filename = analyzer.save_analysis_results(
            analysis_results,
            filename=f"analysis_{safe_query}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )
        
        print(f"\n✅ Результаты поиска сохранены в: {search_filename}")
        print(f"✅ Результаты отзывов сохранены в: {reviews_filename}")
        print(f"✅ Результаты анализа сохранены в: {analysis_filename}")
        print("🎉 Парсинг и анализ завершены успешно!")
        
    except KeyboardInterrupt:
        print("\n⏹️ Парсинг прерван пользователем")
    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}")
        print(f"❌ Произошла ошибка: {e}")
    finally:
        # Закрываем ресурсы
        if search_parser:
            search_parser.close()
        if review_parser:
            review_parser.close()
        print("🔒 Ресурсы освобождены")


def print_detailed_statistics(reviews_data: list, search_parser: OtzovikSearchParser, 
                             review_parser: OtzovikParser, search_query: str):
    """
    Вывод подробной статистики парсинга.
    
    Args:
        reviews_data: Список отзывов
        search_parser: Парсер поиска
        review_parser: Парсер отзывов
        search_query: Поисковый запрос
    """
    print("\n" + "=" * 80)
    print("📊 ДЕТАЛЬНАЯ СТАТИСТИКА ПАРСИНГА")
    print("=" * 80)
    print(f"🔍 Поисковый запрос: '{search_query}'")
    
    # Основная статистика
    print(f"📈 Всего отзывов собрано: {len(reviews_data)}")
    
    search_stats = search_parser.request_manager.get_request_stats()
    review_stats = review_parser.get_request_stats()
    total_requests = search_stats['total_requests'] + review_stats['total_requests']
    
    print(f"🌐 Всего запросов сделано: {total_requests}")
    print(f"   - Поисковых запросов: {search_stats['total_requests']}")
    print(f"   - Запросов отзывов: {review_stats['total_requests']}")
    
    if not reviews_data:
        print("⚠️  Отзывы не найдены")
        return
    
    # Группируем отзывы по продуктам
    products_reviews = {}
    for review in reviews_data:
        product_title = review.get('product_title', 'Неизвестный продукт')
        if product_title not in products_reviews:
            products_reviews[product_title] = []
        products_reviews[product_title].append(review)
    
    print(f"📦 Обработано продуктов: {len(products_reviews)}")
    print("\n📊 СТАТИСТИКА ПО ПРОДУКТАМ:")
    for product_title, product_reviews in products_reviews.items():
        print(f"   • {product_title}: {len(product_reviews)} отзывов")
    
    # Статистика по авторам
    authors = [r.get('author', '') for r in reviews_data if r.get('author')]
    unique_authors = len(set(authors))
    print(f"👥 Уникальных авторов: {unique_authors}")
    
    # Статистика по рейтингам
    ratings = [r.get('rating', '') for r in reviews_data if r.get('rating')]
    print(f"⭐ Отзывов с рейтингом: {len(ratings)}")
    
    # Распределение рейтингов
    rating_counts = {}
    for rating in ratings:
        rating_counts[rating] = rating_counts.get(rating, 0) + 1
    
    if rating_counts:
        print("📊 Распределение рейтингов:")
        for rating, count in sorted(rating_counts.items()):
            print(f"   {rating} звезд: {count} отзывов")
    
    # Статистика по датам
    dates = [r.get('date', '') for r in reviews_data if r.get('date')]
    print(f"📅 Отзывов с датой: {len(dates)}")
    
    # Статистика по контенту
    reviews_with_text = len([r for r in reviews_data if r.get('review_text', '').strip()])
    reviews_with_pluses = len([r for r in reviews_data if r.get('pluses', '').strip()])
    reviews_with_minuses = len([r for r in reviews_data if r.get('minuses', '').strip()])
    reviews_with_title = len([r for r in reviews_data if r.get('title', '').strip()])
    
    print(f"📝 Отзывов с текстом: {reviews_with_text}")
    print(f"🏷️  Отзывов с заголовком: {reviews_with_title}")
    print(f"✅ Отзывов с плюсами: {reviews_with_pluses}")
    print(f"❌ Отзывов с минусами: {reviews_with_minuses}")
    
    # Вывод первых нескольких отзывов для preview
    print_preview(reviews_data)


def print_preview(reviews_data: list, count: int = 3):
    """
    Вывод превью первых нескольких отзывов.
    
    Args:
        reviews_data: Список отзывов
        count: Количество отзывов для показа
    """
    print(f"\n👀 ПРЕВЬЮ ПЕРВЫХ {min(count, len(reviews_data))} ОТЗЫВОВ:")
    print("-" * 80)
    
    for i, review in enumerate(reviews_data[:count], 1):
        print(f"\n--- Отзыв {i} ---")
        print(f"📦 Продукт: {review.get('product_title', 'N/A')}")
        print(f"🆔 ID: {review.get('id', 'N/A')}")
        print(f"👤 Автор: {review.get('author', 'N/A')}")
        print(f"📊 Карма: {review.get('karma', 'N/A')}")
        print(f"⭐ Рейтинг: {review.get('rating', 'N/A')}")
        print(f"📅 Дата: {review.get('date', 'N/A')}")
        
        # Заголовок
        title = review.get('title', '')
        if title:
            print(f"🏷️  Заголовок: {title}")
        
        # Текст отзыва (обрезанный)
        text = review.get('review_text', '')
        if text:
            preview = text[:120] + "..." if len(text) > 120 else text
            print(f"📝 Текст: {preview}")
        
        # Плюсы
        pluses = review.get('pluses', '')
        if pluses:
            pluses_preview = pluses[:80] + "..." if len(pluses) > 80 else pluses
            print(f"✅ Плюсы: {pluses_preview}")
        
        # Минусы
        minuses = review.get('minuses', '')
        if minuses:
            minuses_preview = minuses[:80] + "..." if len(minuses) > 80 else minuses
            print(f"❌ Минусы: {minuses_preview}")
        
        print("-" * 50)


def run_direct_parsing():
    """
    Режим прямого парсинга по URL (старый функционал)
    """
    print("\n" + "=" * 60)
    print("🔗 РЕЖИМ ПРЯМОГО ПАРСИНГА ПО URL")
    print("=" * 60)
    
    parser = None
    try:
        url = input("Введите URL для парсинга: ").strip()
        if not url:
            print("❌ URL не может быть пустым!")
            return
        
        try:
            max_pages = int(input("Сколько страниц парсить? (по умолчанию 3): ") or "3")
        except ValueError:
            max_pages = 3
        
        parser = OtzovikParser()
        print(f"\n🎯 Парсим: {url}")
        print(f"📄 Страниц: {max_pages}")
        
        reviews_data = parser.get_all_reviews(url, max_pages=max_pages)
        
        if reviews_data:
            # Сохраняем в новую структуру
            reviews_storage = JSONStorage(storage_type="reviews")
            filename = reviews_storage.save_reviews_data(reviews_data)
            
            # Анализ отзывов
            print(f"\n📊 АНАЛИЗИРУЕМ ОТЗЫВЫ...")
            analyzer = ReviewAnalyzer()
            analysis_results = analyzer.analyze_reviews(reviews_data)
            analyzer.print_analysis_report(analysis_results)
            
            # Сохраняем анализ
            analysis_filename = analyzer.save_analysis_results(analysis_results)
            
            print_detailed_statistics(reviews_data, None, parser, "Прямой парсинг")
            print(f"\n✅ Результаты парсинга сохранены в: {filename}")
            print(f"✅ Результаты анализа сохранены в: {analysis_filename}")
        else:
            print("❌ Отзывы не найдены")
            
    except Exception as e:
        logger.error(f"Ошибка в прямом парсинге: {e}")
        print(f"❌ Ошибка: {e}")
    finally:
        if parser:
            parser.close()


def run_analysis_only():
    """
    Режим только анализа существующих файлов с отзывов.
    """
    print("\n" + "=" * 60)
    print("📊 РЕЖИМ АНАЛИЗА СУЩЕСТВУЮЩИХ ОТЗЫВОВ")
    print("=" * 60)
    
    # Ищем файлы в новой и старой структуре
    search_storage = JSONStorage(storage_type="searchs")
    reviews_storage = JSONStorage(storage_type="reviews")
    analysis_storage = JSONStorage(storage_type="analysis")
    
    # Получаем файлы из всех мест
    all_files = []
    
    # Новые файлы из outputs/
    all_files.extend([f"outputs/reviews/{f}" for f in reviews_storage.get_available_files()])
    all_files.extend([f"outputs/searchs/{f}" for f in search_storage.get_available_files()])
    
    # Старые файлы из output/
    old_output_dir = "output"
    if os.path.exists(old_output_dir):
        for filename in os.listdir(old_output_dir):
            if filename.endswith('.json'):
                # Проверяем, что это не файл анализа
                if not filename.startswith('analysis_') and not 'analysis' in filename:
                    all_files.append(f"output/{filename}")
    
    # Файлы анализа (только для информации)
    analysis_files = [f"outputs/analysis/{f}" for f in analysis_storage.get_available_files()]
    
    if not all_files:
        print("❌ Не найдено JSON файлов с отзывами")
        print("\n💡 Совет: Сначала запустите парсинг (режим 1 или 2)")
        return
    
    print("📂 Доступные файлы с отзывами:")
    for i, filepath in enumerate(all_files, 1):
        if os.path.exists(filepath):
            file_size = os.path.getsize(filepath) / 1024  # Размер в KB
            print(f"   {i}. {filepath} ({file_size:.1f} KB)")
    
    if analysis_files:
        print(f"\n📊 Файлы анализа (не для загрузки):")
        for filepath in analysis_files[:3]:  # Показываем только первые 3
            if os.path.exists(filepath):
                file_size = os.path.getsize(filepath) / 1024
                print(f"   📈 {filepath} ({file_size:.1f} KB)")
        if len(analysis_files) > 3:
            print(f"   ... и еще {len(analysis_files) - 3} файлов анализа")
    
    try:
        file_choice = int(input(f"\nВыберите файл для анализа (1-{len(all_files)}): ")) - 1
        if 0 <= file_choice < len(all_files):
            selected_file = all_files[file_choice]
            print(f"\n🎯 Анализируем файл: {selected_file}")
            
            # Запускаем анализ
            analyzer = ReviewAnalyzer()
            reviews = analyzer.load_reviews_from_file(selected_file)
            results = analyzer.analyze_reviews(reviews)
            
            # Выводим отчет
            analyzer.print_analysis_report(results)
            
            # АВТОМАТИЧЕСКИ сохраняем результаты анализа через анализатор
            base_name = os.path.splitext(os.path.basename(selected_file))[0]
            analysis_filename = analyzer.save_analysis_results(results, f"analysis_{base_name}.json")
            
            print(f"\n✅ Результаты анализа автоматически сохранены в: {analysis_filename}")
                
        else:
            print("❌ Неверный выбор файла")
            
    except (ValueError, IndexError):
        print("❌ Неверный формат ввода")
    except Exception as e:
        print(f"❌ Ошибка анализа: {e}")


if __name__ == "__main__":
    print("🎬 OTZOVIK PARSER - ИНТЕРАКТИВНЫЙ ПАРСЕР")
    print("=" * 60)
    print("Доступные режимы:")
    print("1. 🔍 Поиск и парсинг (основной режим)")
    print("2. 🔗 Прямой парсинг по URL")
    print("3. 📊 Анализ существующих отзывов")
    print("4. ❌ Выход")
    
    while True:
        choice = input("\nВыберите режим (1-4): ").strip()
        
        if choice == '1':
            main()
            break
        elif choice == '2':
            run_direct_parsing()
            break
        elif choice == '3':
            run_analysis_only()
            break
        elif choice == '4':
            print("👋 До свидания!")
            break
        else:
            print("❌ Неверный выбор. Попробуйте снова.")
    
    print("\n" + "=" * 60)
    print("🏁 ПРОГРАММА ЗАВЕРШЕНА")
    print("=" * 60)