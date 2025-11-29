# parsers/otzovik_parser.py
from bs4 import BeautifulSoup
from typing import List, Dict, Optional

from config import PARSER_CONFIG
from models import Review
from utils import RequestManager, generate_id, clean_text
from utils.logger import setup_logger

logger = setup_logger(__name__)


class OtzovikParser:
    def __init__(self):
        self.request_manager = RequestManager()
        self.base_url = PARSER_CONFIG['BASE_URL']
        
    def parse_author_info(self, item_left) -> Dict[str, str]:
        """Парсим информацию об авторе"""
        author_info = {'author': '', 'karma': ''}
        
        if not item_left:
            return author_info
            
        user_info = item_left.find('div', class_='user-info')
        
        if user_info:
            user_login = user_info.find('a', class_='user-login')
            
            if user_login:
                name_span = user_login.find('span', itemprop='name')
                
                if name_span:
                    author_info['author'] = clean_text(name_span.get_text())
                else:
                    author_info['author'] = clean_text(user_login.get_text())
            
            karma_line = user_info.find('div', class_='karma-line')
            
            if karma_line:
                karma_span = karma_line.find('span', class_=lambda x: x and 'karma' in x.lower())
                
                if karma_span:
                    author_info['karma'] = clean_text(karma_span.get_text())
        
        return author_info

    def parse_rating_and_date(self, item_right) -> Dict[str, str]:
        """Парсим рейтинг и дату"""
        rating_data = {'rating': '', 'date': ''}
        
        rating_wrap = item_right.find('div', class_='rating-wrap')
        
        if rating_wrap:
            rating_score = rating_wrap.find('div', class_='rating-score')
            
            if rating_score:
                rating_span = rating_score.find('span')
                
                if rating_span:
                    rating_data['rating'] = clean_text(rating_span.get_text())
            
            review_postdate = rating_wrap.find('div', class_='review-postdate')
            
            if review_postdate:
                date_span = review_postdate.find('span')
                
                if date_span:
                    rating_data['date'] = clean_text(date_span.get_text())
        
        return rating_data

    def parse_review_content(self, item_right) -> Dict[str, str]:
        """Парсим содержимое отзыва"""
        content = {'review_text': '', 'pluses': '', 'minuses': '', 'title': ''}
        
        review_body_wrap = item_right.find('div', class_='review-body-wrap')
        
        if not review_body_wrap:
            return content
        
        # Заголовок отзыва
        review_title = review_body_wrap.find('div', class_='review-title')
        if review_title:
            title_link = review_title.find('a')
            if title_link:
                content['title'] = clean_text(title_link.get_text())
        
        # Основной текст отзыва
        review_teaser = review_body_wrap.find('div', class_='review-teaser')
        
        if review_teaser:
            content['review_text'] = clean_text(review_teaser.get_text())
        
        # Плюсы
        review_plus = review_body_wrap.find('div', class_='review-plus')
        
        if review_plus:
            plus_text = review_plus.get_text(strip=True)
            if plus_text.startswith('Достоинства:'):
                content['pluses'] = clean_text(plus_text.replace('Достоинства:', ''))
            else:
                content['pluses'] = clean_text(plus_text)
        
        # Минусы
        review_minus = review_body_wrap.find('div', class_='review-minus')
        
        if review_minus:
            minus_text = review_minus.get_text(strip=True)
            if minus_text.startswith('Недостатки:'):
                content['minuses'] = clean_text(minus_text.replace('Недостатки:', ''))
            else:
                content['minuses'] = clean_text(minus_text)
        
        return content

    def parse_review_item(self, review_item, page_number: int, review_index: int) -> Optional[Review]:
        """Парсим один отзыв"""
        try:
            item_right = review_item.find('div', class_='item-right')
            item_left = review_item.find('div', class_='item-left')
            
            if not item_right:
                return None
            
            author_info = self.parse_author_info(item_left)
            rating_data = self.parse_rating_and_date(item_right)
            content = self.parse_review_content(item_right)
            
            # Создаем объект Review
            review = Review(
                author=author_info['author'],
                karma=author_info['karma'],
                rating=rating_data['rating'],
                review_text=content['review_text'],
                pluses=content['pluses'],
                minuses=content['minuses'],
                title=content['title'],
                date=rating_data['date'],
                page_number=page_number,
                review_index=review_index
            )
            
            # Проверяем, что есть хоть какой-то контент
            has_content = any([
                review.review_text,
                review.pluses, 
                review.minuses,
                review.rating,
                review.author
            ])
            
            if has_content:
                logger.info(f"✓ Обработан отзыв {review.id} от '{review.author}'")
                return review
            else:
                logger.warning("✗ Пропуск: Отзыв не содержит данных")
                return None
                
        except Exception as e:
            logger.error(f"❌ Ошибка при парсинге отзыва: {e}")
            return None

    def parse_page(self, url: str, page_number: int) -> List[Review]:
        """Парсим одну страницу"""
        response = self.request_manager.safe_request(url)
        if not response:
            return []

        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Ищем отзывы по основным классам
        review_items = soup.find_all('div', class_=lambda x: x and 'item' in x)
        
        logger.info(f"Найдено отзывов на странице {page_number}: {len(review_items)}")
        
        # Парсим каждый отзыв
        reviews = []
        for i, item in enumerate(review_items, 1):
            review = self.parse_review_item(item, page_number, i)
            if review:
                reviews.append(review)
        
        logger.info(f"Успешно обработано: {len(reviews)} отзывов")
        return reviews

    def get_all_reviews(self, base_url: str, max_pages: int = 5) -> List[Dict]:
        """Парсим все страницы и возвращаем данные в виде словарей"""
        all_reviews = []
        
        for page in range(1, max_pages + 1):
            if page == 1:
                url = base_url
            else:
                url = f"{base_url}{page}/"
            
            logger.info(f"📄 Обрабатываем страницу {page}/{max_pages}")
            page_reviews = self.parse_page(url, page)
            
            if page_reviews:
                # Конвертируем объекты Review в словари
                reviews_data = [review.to_dict() for review in page_reviews]
                all_reviews.extend(reviews_data)
                logger.info(f"Добавлено {len(page_reviews)} отзывов. Всего: {len(all_reviews)}")
            else:
                logger.warning(f"На странице {page} не найдено отзывов")
                break
            
            # Задержка между страницами
            if page < max_pages:
                self.request_manager.random_delay(
                    PARSER_CONFIG['PAGE_DELAY_MIN'],
                    PARSER_CONFIG['PAGE_DELAY_MAX']
                )
        
        return all_reviews

    def get_request_stats(self) -> Dict:
        """Получить статистику запросов"""
        return self.request_manager.get_request_stats()

    def close(self):
        """Закрыть ресурсы"""
        self.request_manager.close()