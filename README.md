Clinic SMO — quick start (Windows PowerShell)

Use the project's virtual environment before running scripts. On Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

To initialize the database (preferred):

```powershell
.\run_seed.ps1
```

Or manually (after activation):

```powershell
# activate venv
.\.venv\Scripts\Activate.ps1
# run seed
python seed.py
```

To run the backend server:

```powershell
.\.venv\Scripts\uvicorn.exe backend.app.main:app --reload --port 8000
```

# 1. Открой PowerShell в папке проекта C:\Hospital_Project

# 2. Один раз — первый запуск (скачает образы и соберёт всё)
docker-compose up --build

# 3. Последующие запуски — ещё быстрее
docker-compose up

# Остановить всё
docker-compose down

# Остановить и полностью очистить базу (начать с нуля)
docker-compose down -v

# Запустить в фоне (чтобы консоль освободить)
docker-compose up -d

# Посмотреть логи (если что-то пошло не так)
docker-compose logs -f

# Быстрая демо-симуляция (30 минут, ~60 пациентов)
curl -X POST "http://localhost:8000/simulate?minutes=30&lambda_rate=2"

# Научная SimPy-симуляция (8-часовой день, 20 пациентов/час)
curl -X POST "http://localhost:8000/simulate?minutes=480&lambda_rate=20"

docker-compose restart backend