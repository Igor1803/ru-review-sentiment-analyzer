"""
Тесты для модуля utils
"""
import pytest
import io
from utils import clean_text, parse_csv_file, parse_txt_file, validate_file, generate_csv_export


class TestCleanText:
    """Тесты функции очистки текста"""
    
    def test_remove_html(self):
        """Тест удаления HTML тегов"""
        text = "<p>Текст с <b>HTML</b> тегами</p>"
        result = clean_text(text)
        assert result == "текст с html тегами"
    
    def test_normalize_spaces(self):
        """Тест нормализации пробелов"""
        text = "Текст   с    множественными    пробелами"
        result = clean_text(text)
        assert result == "текст с множественными пробелами"
    
    def test_lowercase(self):
        """Тест приведения к нижнему регистру"""
        text = "ТЕКСТ В ВЕРХНЕМ РЕГИСТРЕ"
        result = clean_text(text)
        assert result == "текст в верхнем регистре"
    
    def test_empty_string(self):
        """Тест обработки пустой строки"""
        assert clean_text("") == ""
        assert clean_text("   ") == ""
    
    def test_none_input(self):
        """Тест обработки None"""
        assert clean_text(None) == ""
    
    def test_complex_html(self):
        """Тест обработки сложного HTML"""
        text = "<div><p>Первый <span>абзац</span></p><br/>Второй абзац</div>"
        result = clean_text(text)
        assert result == "первый абзац второй абзац"


class TestParseCSV:
    """Тесты парсинга CSV файлов"""
    
    def test_valid_csv(self):
        """Тест валидного CSV"""
        content = b"text\nОтзыв 1\nОтзыв 2\nОтзыв 3"
        reviews = parse_csv_file(content)
        assert len(reviews) == 3
        assert reviews[0] == "Отзыв 1"
        assert reviews[1] == "Отзыв 2"
        assert reviews[2] == "Отзыв 3"
    
    def test_empty_lines_ignored(self):
        """Тест игнорирования пустых строк"""
        content = b"text\nОтзыв 1\n\nОтзыв 2\n  \nОтзыв 3"
        reviews = parse_csv_file(content)
        assert len(reviews) == 3
    
    def test_missing_text_column(self):
        """Тест обработки отсутствующей колонки text"""
        content = b"id,name\n1,Test"
        with pytest.raises(ValueError, match="отсутствует колонка"):
            parse_csv_file(content)
    
    def test_utf8_encoding(self):
        """Тест обработки UTF-8"""
        content = "text\nОтличный товар!\nПлохое качество".encode('utf-8')
        reviews = parse_csv_file(content)
        assert len(reviews) == 2
        assert "Отличный" in reviews[0]
    
    def test_invalid_encoding(self):
        """Тест обработки неверной кодировки"""
        content = "text\nTest".encode('latin-1')
        # Должно вызвать ошибку или обработать корректно
        try:
            reviews = parse_csv_file(content)
            # Если не вызвало ошибку, проверяем результат
            assert isinstance(reviews, list)
        except (UnicodeDecodeError, ValueError):
            # Ожидаемое поведение
            pass


class TestParseTXT:
    """Тесты парсинга TXT файлов"""
    
    def test_valid_txt(self):
        """Тест валидного TXT"""
        content = b"Отзыв 1\nОтзыв 2\nОтзыв 3"
        reviews = parse_txt_file(content)
        assert len(reviews) == 3
        assert reviews[0] == "Отзыв 1"
    
    def test_empty_lines_ignored(self):
        """Тест игнорирования пустых строк"""
        content = b"Отзыв 1\n\nОтзыв 2\n  \nОтзыв 3"
        reviews = parse_txt_file(content)
        assert len(reviews) == 3
    
    def test_single_line(self):
        """Тест одной строки"""
        content = b"Единственный отзыв"
        reviews = parse_txt_file(content)
        assert len(reviews) == 1
        assert reviews[0] == "Единственный отзыв"


class TestValidateFile:
    """Тесты валидации файлов"""
    
    def test_valid_file(self):
        """Тест валидного файла"""
        file_obj = io.BytesIO(b"test content")
        is_valid, error = validate_file(file_obj, max_size_mb=5, max_reviews=1000)
        assert is_valid
        assert error == ""
    
    def test_empty_file(self):
        """Тест пустого файла"""
        file_obj = io.BytesIO(b"")
        is_valid, error = validate_file(file_obj)
        assert not is_valid
        assert "пуст" in error.lower()
    
    def test_large_file(self):
        """Тест большого файла"""
        large_content = b"x" * (6 * 1024 * 1024)  # 6 МБ
        file_obj = io.BytesIO(large_content)
        is_valid, error = validate_file(file_obj, max_size_mb=5)
        assert not is_valid
        assert "размер" in error.lower() or "превышает" in error.lower()
    
    def test_none_file(self):
        """Тест None файла"""
        is_valid, error = validate_file(None)
        assert not is_valid
        assert "не загружен" in error.lower()


class TestGenerateCSVExport:
    """Тесты генерации CSV для экспорта"""
    
    def test_valid_export(self):
        """Тест валидного экспорта"""
        reviews_data = [
            {
                'id': 1,
                'text': 'Отзыв 1',
                'sentiment': 'positive',
                'sentiment_score': 0.95,
                'created_at': '2024-01-01T00:00:00'
            },
            {
                'id': 2,
                'text': 'Отзыв 2',
                'sentiment': 'negative',
                'sentiment_score': 0.85,
                'created_at': '2024-01-02T00:00:00'
            }
        ]
        csv_content = generate_csv_export(reviews_data)
        assert 'id,text,sentiment,sentiment_score,created_at' in csv_content
        assert 'Отзыв 1' in csv_content
        assert 'positive' in csv_content
    
    def test_empty_export(self):
        """Тест экспорта пустого списка"""
        csv_content = generate_csv_export([])
        assert 'id,text,sentiment,sentiment_score,created_at' in csv_content
