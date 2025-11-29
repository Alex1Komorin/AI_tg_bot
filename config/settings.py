import os
from dotenv import load_dotenv

load_dotenv()

# Настройки парсера
PARSER_CONFIG = {
    'BASE_URL': 'https://otzovik.com',
    'MAX_PAGES': int(os.getenv('MAX_PAGES', '10')),
    'REQUEST_DELAY_MIN': float(os.getenv('REQUEST_DELAY_MIN', '3')),
    'REQUEST_DELAY_MAX': float(os.getenv('REQUEST_DELAY_MAX', '8')),
    'PAGE_DELAY_MIN': float(os.getenv('PAGE_DELAY_MIN', '5')),
    'PAGE_DELAY_MAX': float(os.getenv('PAGE_DELAY_MAX', '15')),
    'TIMEOUT': int(os.getenv('TIMEOUT', '30')),
    'MAX_RETRIES': int(os.getenv('MAX_RETRIES', '3')),
}

# Настройки User-Agent
USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
]

# Настройки логирования
LOGGING_CONFIG = {
    'level': os.getenv('LOG_LEVEL', 'INFO'),
    'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    'file': 'otzovik_parser.log'
}