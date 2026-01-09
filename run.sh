#!/bin/bash
echo "Установка зависимостей..."
pip install -r requirements.txt
echo ""
echo "Запуск приложения..."
python app.py
