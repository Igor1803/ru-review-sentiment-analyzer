"""
Тесты для модуля анализа тональности
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from sentiment_analyzer import SentimentAnalyzer, get_analyzer, SENTIMENT_CLASSES


class TestSentimentAnalyzer:
    """Тесты анализатора тональности"""
    
    @patch('sentiment_analyzer.AutoTokenizer')
    @patch('sentiment_analyzer.AutoModelForSequenceClassification')
    def test_analyze_positive(self, mock_model_class, mock_tokenizer_class):
        """Тест анализа положительного текста (mock)"""
        # Настройка моков
        mock_tokenizer = Mock()
        mock_tokenizer.from_pretrained.return_value = mock_tokenizer
        mock_tokenizer_class.from_pretrained.return_value = mock_tokenizer
        
        mock_model = Mock()
        mock_model.to.return_value = mock_model
        mock_model.eval.return_value = None
        mock_model_class.from_pretrained.return_value = mock_model
        
        # Мок токенизации
        mock_tokenizer.return_value = {
            'input_ids': Mock(),
            'attention_mask': Mock()
        }
        
        # Мок предсказания
        import torch
        mock_outputs = Mock()
        mock_outputs.logits = torch.tensor([[0.1, 0.2, 0.7]])  # positive имеет наибольшую вероятность
        mock_model.return_value = mock_outputs
        
        analyzer = SentimentAnalyzer()
        
        # Тест анализа
        sentiment, score = analyzer.analyze("Отличный товар!")
        assert sentiment in SENTIMENT_CLASSES.values()
        assert 0 <= score <= 1
    
    def test_analyze_empty_text(self):
        """Тест анализа пустого текста"""
        with patch('sentiment_analyzer.AutoTokenizer'), \
             patch('sentiment_analyzer.AutoModelForSequenceClassification'):
            analyzer = SentimentAnalyzer()
            sentiment, score = analyzer.analyze("")
            assert sentiment == 'neutral'
            assert score == 0.0
    
    def test_analyze_none_text(self):
        """Тест анализа None"""
        with patch('sentiment_analyzer.AutoTokenizer'), \
             patch('sentiment_analyzer.AutoModelForSequenceClassification'):
            analyzer = SentimentAnalyzer()
            sentiment, score = analyzer.analyze(None)
            assert sentiment == 'neutral'
            assert score == 0.0
    
    def test_analyze_batch(self):
        """Тест пакетного анализа"""
        with patch('sentiment_analyzer.AutoTokenizer'), \
             patch('sentiment_analyzer.AutoModelForSequenceClassification'):
            analyzer = SentimentAnalyzer()
            texts = ["Текст 1", "Текст 2", "Текст 3"]
            results = analyzer.analyze_batch(texts)
            assert len(results) == 3
            for sentiment, score in results:
                assert sentiment in SENTIMENT_CLASSES.values()
                assert 0 <= score <= 1
    
    def test_sentiment_classes(self):
        """Тест корректности классов тональности"""
        assert 0 in SENTIMENT_CLASSES
        assert 1 in SENTIMENT_CLASSES
        assert 2 in SENTIMENT_CLASSES
        assert SENTIMENT_CLASSES[0] == 'negative'
        assert SENTIMENT_CLASSES[1] == 'neutral'
        assert SENTIMENT_CLASSES[2] == 'positive'


class TestGetAnalyzer:
    """Тесты функции get_analyzer"""
    
    def test_singleton_pattern(self):
        """Тест паттерна singleton"""
        # Сбрасываем глобальный экземпляр
        import sentiment_analyzer
        sentiment_analyzer._analyzer_instance = None
        
        with patch('sentiment_analyzer.SentimentAnalyzer') as mock_analyzer_class:
            analyzer1 = get_analyzer()
            analyzer2 = get_analyzer()
            # Должен быть вызван только один раз
            assert analyzer1 == analyzer2
