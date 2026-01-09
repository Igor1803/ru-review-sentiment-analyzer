"""
Модели базы данных для системы анализа отзывов
"""
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Text, Float, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship

Base = declarative_base()


class Upload(Base):
    """Модель загрузки файла"""
    __tablename__ = 'uploads'
    
    id = Column(Integer, primary_key=True)
    filename = Column(String(255), nullable=False)
    uploaded_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    reviews = relationship("Review", back_populates="upload", cascade="all, delete-orphan")


class Review(Base):
    """Модель отзыва"""
    __tablename__ = 'reviews'
    
    id = Column(Integer, primary_key=True)
    upload_id = Column(Integer, ForeignKey('uploads.id'), nullable=False)
    text = Column(Text, nullable=False)
    sentiment = Column(String(20), nullable=False)  # positive, neutral, negative
    sentiment_score = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    upload = relationship("Upload", back_populates="reviews")


def init_db(db_path='reviews.db'):
    """Инициализация базы данных"""
    engine = create_engine(f'sqlite:///{db_path}', echo=False)
    Base.metadata.create_all(engine)
    return engine


def get_session(engine):
    """Получить сессию базы данных"""
    Session = sessionmaker(bind=engine)
    return Session()
