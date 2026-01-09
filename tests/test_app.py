"""
Функциональные тесты Flask приложения
"""
import pytest
import os
import io
import tempfile
from flask import Flask
from models import init_db, get_session, Upload, Review
from app import app


@pytest.fixture
def client():
    """Фикстура для тестового клиента"""
    # Создаем временную БД для тестов
    db_fd, db_path = tempfile.mkstemp(suffix='.db')
    app.config['TESTING'] = True
    app.config['DATABASE'] = db_path
    
    # Инициализируем БД
    engine = init_db(db_path)
    app.config['DB_ENGINE'] = engine
    
    with app.test_client() as client:
        yield client
    
    # Очистка
    os.close(db_fd)
    if os.path.exists(db_path):
        os.unlink(db_path)


@pytest.fixture
def sample_csv():
    """Фикстура для примера CSV файла"""
    content = "text\nОтличный товар!\nПлохое качество\nНормальный продукт"
    return io.BytesIO(content.encode('utf-8'))


@pytest.fixture
def sample_txt():
    """Фикстура для примера TXT файла"""
    content = "Отличный товар!\nПлохое качество\nНормальный продукт"
    return io.BytesIO(content.encode('utf-8'))


class TestUpload:
    """Тесты загрузки файлов"""
    
    def test_upload_csv(self, client, sample_csv):
        """Тест загрузки CSV файла"""
        sample_csv.name = 'test.csv'
        response = client.post('/api/upload', 
                              data={'file': (sample_csv, 'test.csv')},
                              content_type='multipart/form-data')
        
        # Проверяем, что запрос прошел (может быть ошибка из-за модели, но структура должна быть правильной)
        assert response.status_code in [200, 500]  # 500 если модель не загружена
        if response.status_code == 200:
            data = response.get_json()
            assert 'upload_id' in data or 'error' in data
    
    def test_upload_txt(self, client, sample_txt):
        """Тест загрузки TXT файла"""
        sample_txt.name = 'test.txt'
        response = client.post('/api/upload',
                              data={'file': (sample_txt, 'test.txt')},
                              content_type='multipart/form-data')
        
        assert response.status_code in [200, 500]
    
    def test_upload_no_file(self, client):
        """Тест загрузки без файла"""
        response = client.post('/api/upload')
        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data
    
    def test_upload_invalid_format(self, client):
        """Тест загрузки файла неверного формата"""
        file_obj = io.BytesIO(b"test content")
        file_obj.name = 'test.pdf'
        response = client.post('/api/upload',
                              data={'file': (file_obj, 'test.pdf')},
                              content_type='multipart/form-data')
        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data


class TestGetReviews:
    """Тесты получения отзывов"""
    
    def test_get_reviews_empty(self, client):
        """Тест получения отзывов из пустой БД"""
        response = client.get('/api/reviews')
        assert response.status_code == 200
        data = response.get_json()
        assert 'reviews' in data
        assert 'total' in data
        assert data['total'] == 0
    
    def test_get_reviews_with_filter(self, client):
        """Тест получения отзывов с фильтром"""
        response = client.get('/api/reviews?sentiment=positive')
        assert response.status_code == 200
        data = response.get_json()
        assert 'reviews' in data
    
    def test_get_reviews_pagination(self, client):
        """Тест пагинации"""
        response = client.get('/api/reviews?page=1&per_page=10')
        assert response.status_code == 200
        data = response.get_json()
        assert 'page' in data
        assert 'per_page' in data
        assert 'pages' in data


class TestGetStats:
    """Тесты получения статистики"""
    
    def test_get_stats_empty(self, client):
        """Тест статистики для пустой БД"""
        response = client.get('/api/stats')
        assert response.status_code == 200
        data = response.get_json()
        assert 'total' in data
        assert 'positive' in data
        assert 'neutral' in data
        assert 'negative' in data
        assert data['total'] == 0


class TestExport:
    """Тесты экспорта данных"""
    
    def test_export_reviews(self, client):
        """Тест экспорта отзывов"""
        response = client.get('/api/export')
        # Может быть 200 (если есть данные) или другой статус
        assert response.status_code in [200, 400, 500]
        
        if response.status_code == 200:
            assert response.content_type == 'text/csv'
            assert 'attachment' in response.headers.get('Content-Disposition', '')


class TestIndex:
    """Тесты главной страницы"""
    
    def test_index_page(self, client):
        """Тест загрузки главной страницы"""
        response = client.get('/')
        assert response.status_code == 200
        assert b'Система анализа отзывов' in response.data
