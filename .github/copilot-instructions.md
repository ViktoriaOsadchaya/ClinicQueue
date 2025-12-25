# Инструкции для AI-агента (copilot) — Clinic SMO API

Ниже краткая, практическая сводка по репозиторию — что важно знать, чтобы быстро быть продуктивным.

- Язык: Python 3.11+ ожидается (проект использует последние версии пакетов в `requirements.txt`).
- Основной стек: FastAPI (HTTP API), SQLAlchemy (ORM), Pydantic v2 (схемы), SQLite по умолчанию, numpy для аналитики.

Ключевые файлы и архитектура
- `main.py` — точка входа FastAPI; роуты, создание таблиц (`Base.metadata.create_all(bind=engine)`), CORS. Запуск сервера: `uvicorn main:app --reload`.
- `database.py` — создаёт `engine`, `SessionLocal`, и `Base` (используется декларативная модель). Важный флаг: `echo=True` выводит SQL в консоль.
- `models.py` — SQLAlchemy-модели: `Patient`, `Practitioner`, `AppointmentType`, `Schedule`, `Slot`, `Appointment`. Используются Enum-типы `SlotStatus` и `AppointmentStatus`.
- `schemas.py` — Pydantic-схемы для запросов/ответов. Проект заявляет `pydantic==2.x` в `requirements.txt`.
- `services.py` — вспомогательная логика: метрики ожидания (`wait_durations_minutes`), `percentile_report` (numpy), `send_sms` (псевдо-отправка через print).
- `seed.py` — скрипт для инициализации таблиц и заполнения начальными данными.
- `frontend/index.html` — минимальный фронтенд (статический файл).

Распространённые проблемы и как их решать (конкретно для этого репозитория)
- "Import could not be resolved" при импортах `sqlalchemy`, `dotenv` и т.д. — обычно означает, что виртуальное окружение не активировано или зависимости не установлены. Решение: создать venv и установить `requirements.txt` (см. раздел "Быстрый старт").
- Pydantic v2: в `schemas.py` сейчас используется `class Config: from_attributes = True`. В pydantic v2 корректный синтаксис — `model_config = {"from_attributes": True}`. Ищите `class Config` в `schemas.py` и заменяйте на `model_config` при работе с Pydantic v2.
- SQLAlchemy: проект использует аргументы `connect_args` для sqlite и `declarative_base()`; оставляем как есть — это ожидаемая конструкция здесь.

Быстрый старт (Windows PowerShell)
1) Создать и активировать виртуальное окружение, установить зависимости:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2) Создать таблицы и посеять данные (seed):

```powershell
python seed.py
```

3) Запустить сервер разработки:

```powershell
uvicorn main:app --reload --port 8000
```

Полезные рабочие команды и диагностика
- Показать SQL запросы: `database.py` уже включает `echo=True` — смотрите вывод в консоли при запуске.
- Проверить, что используется правильный интерпретатор в VS Code — при ошибках "Import could not be resolved" переключитесь на `.venv`.
- Проверка переменных окружения: файл `.env` читается через `python-dotenv` (`load_dotenv()` в `database.py`). Переменные: `DATABASE_URL` (по умолчанию `sqlite:///./clinic.db`), `SMS_SENDER_NAME`.

Проектные соглашения и паттерны (что важно соблюдать)
- DB-сессия в эндпойнтах: используется зависимость `get_db()` из `database.py` (yield + close). Новые эндпойнты должны принимать `db: Session = Depends(get_db)`.
- Enum-поля в моделях: статусы — `SlotStatus`, `AppointmentStatus`. Cериализуйте/десериализуйте строки в схемах (в `SlotOut`/`AppointmentOut` поля типа `str`).
- Время: проект использует наивные datetime и `datetime.utcnow()` (см. `main.py` и `models.py`). Соблюдайте текущую конвенцию при добавлении меток времени.
- SMS: в `services.send_sms` сейчас только `print(...)` — интеграция с внешним SMS-сервисом отсутствует.

Известные места, требующие внимания при автоматическом редактировании кода
- `schemas.py`: заменить pydantic v1 `Config` на v2 `model_config`. Пример:
  - текущая конструкция: `class PatientOut(BaseModel): ...\n    class Config:\n        from_attributes = True`
  - корректно для pydantic v2: `class PatientOut(BaseModel): ...\n    model_config = {"from_attributes": True}`

Примеры кода/файлов, к которым часто нужно обращаться
- `database.py` — настройки подключения и сессии
- `models.py` — все таблицы и поля (с Enum-статусами)
- `schemas.py` — входные и выходные Pydantic-схемы (проверьте `model_config`)
- `services.py` — аналитика и утилиты (numpy используется для percentiles)
- `seed.py` — скрипт для инициализации данных

Если не хватает контекста
- Сначала попытайтесь запустить `python seed.py` и `uvicorn main:app --reload` в .venv — это быстро прояснит большинство проблем с импортами и БД.
- Для изменений в моделях/схемах выполняйте `seed.py` и проверяйте endpoints через `http://127.0.0.1:8000/docs`.

Пожалуйста, скажите, хотите ли вы:
- чтобы я автоматически заменил `class Config` на `model_config` в `schemas.py` (могу сделать это прямо сейчас),
- или чтобы я подготовил небольшую инструкцию по отладке окружения для VS Code (переключение интерпретатора, настройки Pylance).
