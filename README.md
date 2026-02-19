# 🔧 FixMaster — Система управления заявками в ремонтную службу

[![Python](https://img.shields.io/badge/Python-3.11-blue)](https://python.org)
[![Django](https://img.shields.io/badge/Django-4.2-green)](https://djangoproject.com)
[![License](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

Веб-сервис для эффективного взаимодействия диспетчеров и мастеров. Позволяет создавать, назначать и отслеживать заявки в ремонтной службе.


## 🚀 Возможности

- ✅ **Создание заявок** — клиент, телефон, адрес, описание проблемы
- ✅ **Панель диспетчера** — список заявок, фильтр по статусу, назначение мастера, отмена заявок
- ✅ **Панель мастера** — список назначенных заявок, действия "Взять в работу" и "Завершить"
- ✅ **Защита от гонок** — безопасная обработка параллельных запросов
- ✅ **REST API** — полная документация через Swagger
- ✅ **Docker** — легкий запуск в изолированном окружении
- ✅ **Тесты** — покрытие >90%

## 🛠 Технологии

- **Backend**: Python 3.11, Django 4.2
- **API**: Django REST Framework, Swagger (drf-yasg)
- **База данных**: SQLite (по умолчанию) / PostgreSQL
- **Фронтенд**: HTML, Bootstrap 5, jQuery
- **Контейнеризация**: Docker, Docker Compose
- **Тестирование**: unittest, coverage

## ⚡ Быстрый старт

### Вариант 1: Docker (рекомендуется)

```bash
# 1. Клонируйте репозиторий
git clone https://github.com/yourusername/fixmaster.git
cd fixmaster

# 2. Создайте .env файл
cp .env.example .env

# 3. Запустите через Docker Compose
docker-compose up --build