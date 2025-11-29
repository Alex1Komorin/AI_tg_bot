# parsers/search_parser.py

import time
import urllib.parse
from typing import List, Dict, Optional
from bs4 import BeautifulSoup

from config import PARSER_CONFIG
from utils import RequestManager, clean_text
from utils.logger import setup_logger

logger = setup_logger(__name__)


class OtzovikSearchParser:
    """
    Парсер для поиска и сбора отзывов с otzovik.com через поисковую систему сайта.
    """
    
    def __init__(self):
        self.request_manager = RequestManager()
        self.base_url = PARSER_CONFIG['BASE_URL']
        
    def search_products(self, search_query: str) -> List[Dict[str, str]]:
        """
        Поиск товаров/услуг по запросу.
        
        Args:
            search_query: Поисковый запрос
            
        Returns:
            Список найденных продуктов с названиями и ссылками
        """
        # Кодируем поисковый запрос для URL
        encoded_query = urllib.parse.quote_plus(search_query)
        search_url = f"{self.base_url}/?search_text={encoded_query}&x=0&y=0"
        
        logger.info(f"🔍 Выполняем поиск: '{search_query}'")
        logger.info(f"🌐 URL поиска: {search_url}")
        
        response = self.request_manager.safe_request(search_url)
        if not response:
            logger.error("❌ Не удалось выполнить поисковый запрос")
            return []
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Сохраняем HTML для отладки
        with open('debug_search_results.html', 'w', encoding='utf-8') as f:
            f.write(str(soup.prettify()))
        logger.info("💾 Сохранен debug_search_results.html для отладки")
        
        products = self._parse_search_results(soup)
        
        logger.info(f"✅ Найдено продуктов: {len(products)}")
        for product in products:
            logger.info(f"   📦 {product['title']} -> {product['url']}")
            
        return products
    
    def _parse_search_results(self, soup: BeautifulSoup) -> List[Dict[str, str]]:
        """
        Парсинг результатов поиска.
        
        Args:
            soup: BeautifulSoup объект страницы поиска
            
        Returns:
            Список продуктов с названиями и ссылками
        """
        products = []
        
        # Способ 1: Ищем через product-list > item > caption > h3 > a
        product_list = soup.find('div', class_='product-list')
        if product_list:
            logger.info("🎯 Найден product-list, парсим результаты...")
            items = product_list.find_all('div', class_=lambda x: x and 'item' in x and 'sortable' in x)
            
            for item in items:
                product = self._parse_product_item(item)
                if product:
                    products.append(product)
        
        # Способ 2: Альтернативный поиск если первый не сработал
        if not products:
            logger.info("🔄 Альтернативный поиск результатов...")
            # Ищем все ссылки в заголовках
            all_links = soup.find_all('a', href=True)
            for link in all_links:
                parent_h3 = link.find_parent('h3')
                parent_div = link.find_parent('div', class_=lambda x: x and 'caption' in str(x))
                
                if parent_h3 or parent_div:
                    title = clean_text(link.get_text())
                    if title and len(title) > 5:  # Фильтруем слишком короткие тексты
                        href = link.get('href', '')
                        if href and href.startswith('/reviews/'):
                            full_url = f"{self.base_url}{href}"
                            products.append({
                                'title': title,
                                'url': full_url,
                                'relative_url': href
                            })
        
        return products
    
    def _parse_product_item(self, item) -> Optional[Dict[str, str]]:
        """
        Парсинг одного продукта из результатов поиска.
        
        Args:
            item: Элемент продукта
            
        Returns:
            Словарь с данными продукта или None
        """
        try:
            # Ищем заголовок в структуре: caption > h3 > a
            caption = item.find('div', class_='caption')
            if not caption:
                return None
                
            h3 = caption.find('h3', class_='text')
            if not h3:
                return None
                
            link = h3.find('a', href=True)
            if not link:
                return None
            
            title = clean_text(link.get_text())
            href = link.get('href', '')
            
            if not title or not href:
                return None
            
            # Формируем полный URL
            if href.startswith('/'):
                full_url = f"{self.base_url}{href}"
            else:
                full_url = href
                
            return {
                'title': title,
                'url': full_url,
                'relative_url': href
            }
            
        except Exception as e:
            logger.error(f"❌ Ошибка парсинга продукта: {e}")
            return None
    
    def get_reviews_from_product(self, product_url: str, max_pages: int = 3) -> List[Dict]:
        """
        Получение отзывов со страницы продукта.
        
        Args:
            product_url: URL страницы продукта
            max_pages: Максимальное количество страниц для парсинга
            
        Returns:
            Список отзывов
        """
        from .otzovik_parser import OtzovikParser
        
        logger.info(f"📦 Парсим отзывы для продукта: {product_url}")
        
        # Используем существующий парсер для сбора отзывов
        review_parser = OtzovikParser()
        
        try:
            reviews = review_parser.get_all_reviews(product_url, max_pages)
            logger.info(f"✅ Собрано отзывов: {len(reviews)}")
            return reviews
        finally:
            review_parser.close()
    
    def search_and_parse_reviews(self, search_query: str, max_products: int = 3, max_pages_per_product: int = 2) -> Dict:
        """
        Полный цикл: поиск продуктов и парсинг их отзывов.
        
        Args:
            search_query: Поисковый запрос
            max_products: Максимальное количество продуктов для парсинга
            max_pages_per_product: Максимальное страниц отзывов на продукт
            
        Returns:
            Словарь с результатами поиска и отзывами
        """
        logger.info(f"🎯 ЗАПУСК ПОЛНОГО ЦИКЛА ПАРСИНГА ДЛЯ: '{search_query}'")
        
        # Шаг 1: Поиск продуктов
        products = self.search_products(search_query)
        
        if not products:
            logger.warning("❌ Продукты не найдены")
            return {
                'search_query': search_query,
                'products_found': 0,
                'products': [],
                'all_reviews': []
            }
        
        # Ограничиваем количество продуктов для парсинга
        products_to_parse = products[:max_products]
        
        # Шаг 2: Парсинг отзывов для каждого продукта
        all_reviews = []
        
        for i, product in enumerate(products_to_parse, 1):
            logger.info(f"🔄 Парсим продукт {i}/{len(products_to_parse)}: {product['title']}")
            
            try:
                product_reviews = self.get_reviews_from_product(
                    product['url'], 
                    max_pages=max_pages_per_product
                )
                
                # Добавляем информацию о продукте к каждому отзыву
                for review in product_reviews:
                    review['product_title'] = product['title']
                    review['product_url'] = product['url']
                
                all_reviews.extend(product_reviews)
                logger.info(f"✅ Добавлено {len(product_reviews)} отзывов для '{product['title']}'")
                
                # Задержка между продуктами
                if i < len(products_to_parse):
                    delay = PARSER_CONFIG['PAGE_DELAY_MIN']
                    logger.info(f"⏳ Задержка {delay} сек перед следующим продуктом...")
                    time.sleep(delay)
                    
            except Exception as e:
                logger.error(f"❌ Ошибка парсинга отзывов для '{product['title']}': {e}")
                continue
        
        # Формируем итоговый результат
        result = {
            'search_query': search_query,
            'products_found': len(products),
            'products_parsed': len(products_to_parse),
            'products': products_to_parse,
            'total_reviews': len(all_reviews),
            'all_reviews': all_reviews,
            'timestamp': time.time()
        }
        
        logger.info(f"🎉 ПАРСИНГ ЗАВЕРШЕН! Найдено продуктов: {len(products)}, Отзывов: {len(all_reviews)}")
        
        return result
    
    def close(self):
        """Закрытие ресурсов"""
        self.request_manager.close()