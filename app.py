"""
Основное Flask приложение для системы анализа отзывов
"""
import os
import logging
import time
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_file
from werkzeug.utils import secure_filename
from werkzeug.exceptions import RequestEntityTooLarge
import io

from models import init_db, get_session, Upload, Review
from utils import (
    clean_text, parse_csv_file, parse_txt_file, 
    validate_file, generate_csv_export
)
from sentiment_analyzer import get_analyzer

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('app.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5 МБ
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['SECRET_KEY'] = os.urandom(24)

# Создание директории для загрузок
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Инициализация базы данных
db_engine = init_db()

# Функция для получения сессии БД
def get_db_session():
    """Получить сессию БД для текущего запроса"""
    return get_session(db_engine)

# Разрешенные расширения
ALLOWED_EXTENSIONS = {'csv', 'txt'}


def allowed_file(filename):
    """Проверка разрешенного расширения файла"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/')
def index():
    """Главная страница"""
    return render_template('index.html')


@app.route('/api/upload', methods=['POST'])
def upload_file():
    """API endpoint для загрузки файла"""
    start_time = time.time()
    
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'Файл не загружен'}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'error': 'Файл не выбран'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'Неподдерживаемый формат файла. Используйте CSV или TXT'}), 400
        
        # Валидация файла
        is_valid, error_msg = validate_file(file)
        if not is_valid:
            return jsonify({'error': error_msg}), 400
        
        # Чтение содержимого файла
        file_content = file.read()
        filename = secure_filename(file.filename)
        
        logger.info(f"Загрузка файла: {filename}, размер: {len(file_content)} байт")
        
        # Парсинг файла
        try:
            if filename.endswith('.csv'):
                reviews_texts = parse_csv_file(file_content)
            else:  # .txt
                reviews_texts = parse_txt_file(file_content)
        except ValueError as e:
            return jsonify({'error': str(e)}), 400
        
        # Проверка количества отзывов
        if len(reviews_texts) > 1000:
            return jsonify({'error': 'Превышено максимальное количество отзывов (1000)'}), 400
        
        if len(reviews_texts) == 0:
            return jsonify({'error': 'Файл не содержит отзывов'}), 400
        
        logger.info(f"Извлечено {len(reviews_texts)} отзывов")
        
        # Получаем сессию БД
        db_session = get_db_session()
        
        try:
            # Создание записи о загрузке
            upload = Upload(filename=filename, uploaded_at=datetime.utcnow())
            db_session.add(upload)
            db_session.flush()  # Получаем ID
            
            # Очистка и анализ текстов
            analyzer = get_analyzer()
            processed_reviews = []
            
            for text in reviews_texts:
                cleaned_text = clean_text(text)
                if cleaned_text:
                    sentiment, score = analyzer.analyze(cleaned_text)
                    review = Review(
                        upload_id=upload.id,
                        text=cleaned_text,
                        sentiment=sentiment,
                        sentiment_score=score
                    )
                    processed_reviews.append(review)
            
            # Сохранение в БД
            db_session.add_all(processed_reviews)
            db_session.commit()
            
            processing_time = time.time() - start_time
            logger.info(f"Обработка завершена за {processing_time:.2f} секунд. Обработано {len(processed_reviews)} отзывов")
            
            return jsonify({
                'success': True,
                'upload_id': upload.id,
                'reviews_count': len(processed_reviews),
                'processing_time': round(processing_time, 2)
            })
        except Exception as e:
            db_session.rollback()
            raise
        finally:
            db_session.close()
        
        
    except RequestEntityTooLarge:
        return jsonify({'error': 'Размер файла превышает 5 МБ'}), 400
    except Exception as e:
        logger.error(f"Ошибка при загрузке файла: {e}", exc_info=True)
        return jsonify({'error': f'Ошибка обработки: {str(e)}'}), 500


@app.route('/api/reviews', methods=['GET'])
def get_reviews():
    """API endpoint для получения отзывов"""
    db_session = get_db_session()
    try:
        upload_id = request.args.get('upload_id', type=int)
        sentiment_filter = request.args.get('sentiment', type=str)
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        
        query = db_session.query(Review)
        
        if upload_id:
            query = query.filter(Review.upload_id == upload_id)
        
        if sentiment_filter and sentiment_filter in ['positive', 'neutral', 'negative']:
            query = query.filter(Review.sentiment == sentiment_filter)
        
        # Общее количество
        total = query.count()
        
        # Пагинация
        reviews = query.order_by(Review.created_at.desc()).offset((page - 1) * per_page).limit(per_page).all()
        
        reviews_data = [{
            'id': r.id,
            'text': r.text,
            'sentiment': r.sentiment,
            'sentiment_score': round(r.sentiment_score, 3) if r.sentiment_score else None,
            'created_at': r.created_at.isoformat()
        } for r in reviews]
        
        return jsonify({
            'reviews': reviews_data,
            'total': total,
            'page': page,
            'per_page': per_page,
            'pages': (total + per_page - 1) // per_page
        })
        
    except Exception as e:
        logger.error(f"Ошибка при получении отзывов: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500
    finally:
        db_session.close()


@app.route('/api/stats', methods=['GET'])
def get_stats():
    """API endpoint для получения статистики"""
    db_session = get_db_session()
    try:
        upload_id = request.args.get('upload_id', type=int)
        
        query = db_session.query(Review)
        if upload_id:
            query = query.filter(Review.upload_id == upload_id)
        
        total = query.count()
        
        # Подсчет по тональности
        positive = query.filter(Review.sentiment == 'positive').count()
        neutral = query.filter(Review.sentiment == 'neutral').count()
        negative = query.filter(Review.sentiment == 'negative').count()
        
        return jsonify({
            'total': total,
            'positive': positive,
            'neutral': neutral,
            'negative': negative
        })
        
    except Exception as e:
        logger.error(f"Ошибка при получении статистики: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500
    finally:
        db_session.close()


@app.route('/api/export', methods=['GET'])
def export_reviews():
    """API endpoint для экспорта отзывов в CSV"""
    db_session = get_db_session()
    try:
        upload_id = request.args.get('upload_id', type=int)
        sentiment_filter = request.args.get('sentiment', type=str)
        
        query = db_session.query(Review)
        
        if upload_id:
            query = query.filter(Review.upload_id == upload_id)
        
        if sentiment_filter and sentiment_filter in ['positive', 'neutral', 'negative']:
            query = query.filter(Review.sentiment == sentiment_filter)
        
        reviews = query.order_by(Review.created_at.desc()).all()
        
        reviews_data = [{
            'id': r.id,
            'text': r.text,
            'sentiment': r.sentiment,
            'sentiment_score': round(r.sentiment_score, 3) if r.sentiment_score else None,
            'created_at': r.created_at.isoformat()
        } for r in reviews]
        
        csv_content = generate_csv_export(reviews_data)
        
        # Создание файла для отправки
        output = io.BytesIO()
        output.write(csv_content.encode('utf-8-sig'))  # UTF-8 с BOM для Excel
        output.seek(0)
        
        filename = f"reviews_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        return send_file(
            output,
            mimetype='text/csv',
            as_attachment=True,
            download_name=filename
        )
        
    except Exception as e:
        logger.error(f"Ошибка при экспорте: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500
    finally:
        db_session.close()


@app.errorhandler(404)
def not_found(error):
    """Обработчик 404"""
    return jsonify({'error': 'Страница не найдена'}), 404


@app.errorhandler(500)
def internal_error(error):
    """Обработчик 500"""
    logger.error(f"Внутренняя ошибка: {error}", exc_info=True)
    return jsonify({'error': 'Внутренняя ошибка сервера'}), 500


if __name__ == '__main__':
    logger.info("Запуск приложения...")
    app.run(debug=True, host='0.0.0.0', port=5000)
