"""
Модуль для анализа тональности текстов на русском языке
"""
import logging
from typing import Dict, Tuple
from transformers import AutoTokenizer, AutoModelForSequenceClassification
import torch

logger = logging.getLogger(__name__)

# Классы тональности для модели blanchefort/rubert-base-cased-sentiment
# 0: neutral, 1: positive, 2: negative
SENTIMENT_CLASSES = {
    0: 'neutral',
    1: 'positive',
    2: 'negative'
}


class SentimentAnalyzer:
    """Класс для анализа тональности текстов"""
    
    def __init__(self, model_name: str = "blanchefort/rubert-base-cased-sentiment"):
        """
        Инициализация анализатора
        
        Args:
            model_name: Название модели HuggingFace
            Используется модель blanchefort/rubert-base-cased-sentiment,
            специально обученная для анализа тональности на русском языке.
            Альтернатива: "cointegrated/rubert-tiny2" (быстрее, но менее точная)
        """
        self.model_name = model_name
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.tokenizer = None
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """Загрузка модели и токенизатора"""
        try:
            logger.info(f"Загрузка модели {self.model_name}...")
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            self.model = AutoModelForSequenceClassification.from_pretrained(self.model_name)
            self.model.to(self.device)
            self.model.eval()
            logger.info("Модель успешно загружена")
        except Exception as e:
            logger.error(f"Ошибка загрузки модели: {e}")
            raise
    
    def analyze(self, text: str) -> Tuple[str, float]:
        """
        Анализ тональности текста
        
        Args:
            text: Текст для анализа
            
        Returns:
            Кортеж (sentiment, score): класс тональности и уверенность
        """
        if not text or not text.strip():
            return 'neutral', 0.0
        
        try:
            # Токенизация
            inputs = self.tokenizer(
                text,
                truncation=True,
                padding=True,
                max_length=512,
                return_tensors='pt'
            ).to(self.device)
            
            # Предсказание
            with torch.no_grad():
                outputs = self.model(**inputs)
                logits = outputs.logits
                probabilities = torch.softmax(logits, dim=-1)
                predicted_class = torch.argmax(probabilities, dim=-1).item()
                confidence = probabilities[0][predicted_class].item()
            
            sentiment = SENTIMENT_CLASSES.get(predicted_class, 'neutral')
            
            return sentiment, float(confidence)
            
        except Exception as e:
            logger.error(f"Ошибка анализа тональности: {e}")
            return 'neutral', 0.0
    
    def analyze_batch(self, texts: list) -> list:
        """
        Анализ тональности для списка текстов
        
        Args:
            texts: Список текстов для анализа
            
        Returns:
            Список кортежей (sentiment, score)
        """
        results = []
        for text in texts:
            sentiment, score = self.analyze(text)
            results.append((sentiment, score))
        return results


# Глобальный экземпляр анализатора (ленивая загрузка)
_analyzer_instance = None


def get_analyzer() -> SentimentAnalyzer:
    """Получить глобальный экземпляр анализатора"""
    global _analyzer_instance
    if _analyzer_instance is None:
        _analyzer_instance = SentimentAnalyzer()
    return _analyzer_instance
