"""
Вспомогательные функции для обработки данных
"""
import re
import csv
import io
import logging
from typing import List, Dict, Tuple

logger = logging.getLogger(__name__)


def clean_text(text: str) -> str:
    """
    Очистка текста от HTML, нормализация пробелов, приведение к нижнему регистру
    
    Args:
        text: Исходный текст
        
    Returns:
        Очищенный текст
    """
    if not text or not isinstance(text, str):
        return ""
    
    # Удаление HTML тегов
    text = re.sub(r'<[^>]+>', '', text)
    
    # Нормализация пробелов
    text = re.sub(r'\s+', ' ', text)
    
    # Приведение к нижнему регистру
    text = text.lower().strip()
    
    return text


def parse_csv_file(file_content: bytes) -> List[str]:
    """
    Парсинг CSV файла
    
    Args:
        file_content: Содержимое файла в байтах
        
    Returns:
        Список текстов отзывов
    """
    reviews = []
    try:
        # Декодирование UTF-8
        content = file_content.decode('utf-8')
        csv_reader = csv.DictReader(io.StringIO(content))
        
        for row_num, row in enumerate(csv_reader, start=2):  # Начинаем с 2, т.к. 1 строка - заголовок
            if 'text' not in row:
                logger.warning(f"Строка {row_num}: отсутствует колонка 'text'")
                continue
            
            text = row['text'].strip()
            if text:  # Игнорируем пустые строки
                reviews.append(text)
            else:
                logger.debug(f"Строка {row_num}: пустая строка пропущена")
                
    except UnicodeDecodeError as e:
        logger.error(f"Ошибка декодирования UTF-8: {e}")
        raise ValueError("Файл должен быть в кодировке UTF-8")
    except csv.Error as e:
        logger.error(f"Ошибка парсинга CSV: {e}")
        raise ValueError(f"Некорректный формат CSV: {e}")
    except Exception as e:
        logger.error(f"Неожиданная ошибка при парсинге CSV: {e}")
        raise
    
    return reviews


def parse_txt_file(file_content: bytes) -> List[str]:
    """
    Парсинг TXT файла (каждая строка - отдельный отзыв)
    
    Args:
        file_content: Содержимое файла в байтах
        
    Returns:
        Список текстов отзывов
    """
    reviews = []
    try:
        # Декодирование UTF-8
        content = file_content.decode('utf-8')
        lines = content.split('\n')
        
        for line_num, line in enumerate(lines, start=1):
            text = line.strip()
            if text:  # Игнорируем пустые строки
                reviews.append(text)
                
    except UnicodeDecodeError as e:
        logger.error(f"Ошибка декодирования UTF-8: {e}")
        raise ValueError("Файл должен быть в кодировке UTF-8")
    except Exception as e:
        logger.error(f"Неожиданная ошибка при парсинге TXT: {e}")
        raise
    
    return reviews


def validate_file(file, max_size_mb: int = 5, max_reviews: int = 1000) -> Tuple[bool, str]:
    """
    Валидация загружаемого файла
    
    Args:
        file: Файловый объект
        max_size_mb: Максимальный размер файла в МБ
        max_reviews: Максимальное количество отзывов
        
    Returns:
        Кортеж (is_valid, error_message)
    """
    if not file:
        return False, "Файл не загружен"
    
    # Проверка размера
    file.seek(0, 2)  # Переход в конец файла
    size = file.tell()
    file.seek(0)  # Возврат в начало
    
    max_size_bytes = max_size_mb * 1024 * 1024
    if size > max_size_bytes:
        return False, f"Размер файла превышает {max_size_mb} МБ"
    
    if size == 0:
        return False, "Файл пуст"
    
    return True, ""


def generate_csv_export(reviews_data: List[Dict]) -> str:
    """
    Генерация CSV строки для экспорта
    
    Args:
        reviews_data: Список словарей с данными отзывов
        
    Returns:
        CSV строка
    """
    output = io.StringIO()
    fieldnames = ['id', 'text', 'sentiment', 'sentiment_score', 'created_at']
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    
    writer.writeheader()
    for review in reviews_data:
        writer.writerow(review)
    
    return output.getvalue()
