from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List
from datetime import datetime, date, timedelta

import traceback

# ✅ ВСЕ НЕОБХОДИМЫЕ ИМПОРТЫ
from .database import engine, get_db, AsyncSessionLocal  # ← КРИТИЧЕСКИ ВАЖНО!
from .models import Base, Practitioner, Appointment, AppointmentType, Schedule
from .schemas import SimulationInput, SimulationResult 
from .schemas import Statistics
from .schemas import PractitionerOut, AppointmentTypeOut, AppointmentCreate, AppointmentOut, PatientAppointmentOut
from .seed import seed_database_async

# ✅ ИСПРАВЛЕННЫЙ ИМПОРТ ДЛЯ SIMPY:
# Фактическая функция называется simulate_patient_flow. Даем ей псевдоним run_simulation, 
# чтобы не менять код в эндпоинте.
from backend.app.simulation import simulate_patient_flow as run_simulation 


# ✅ ИМПОРТ ДЛЯ СЛотов (если есть файл services.py)

try:
    from .services import get_available_slots
except ImportError:
    async def get_available_slots(db: AsyncSession, practitioner_id: int, target_date: date) -> List[str]:
        return ["10:00", "11:00", "12:00"]  # Заглушка

# Инициализация FastAPI
app = FastAPI(
    title="ClinicQueue API",
    description="Система управления очередями для клиник",
    version="1.0.0"
)

# Настройка CORS
origins = [
    "http://127.0.0.1:8000",
    "http://localhost:8000",
    "http://localhost:3000",
    "*"
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ✅ СОБЫТИЕ ЗАПУСКА — СОЗДАНИЕ ТАБЛИЦ И СИДИРОВАНИЕ
@app.on_event("startup")
async def startup_event():
    """Создание таблиц и заполнение тестовыми данными."""
    print("🚀 Запуск сервера...")

    # 1. Создание всех таблиц
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        print("✅ Таблицы созданы")

    # 2. Заполнение тестовыми данными
    try:
        async with AsyncSessionLocal() as db:
            await seed_database_async(db)
        print("✅ Тестовые данные добавлены")
    except Exception as e:
        print(f"⚠️  Предупреждение при сидировании: {e}")

    print("🚀 Сервер полностью готов к работе!")

@app.on_event("shutdown")
async def shutdown_event():
    """Закрытие соединений при остановке."""
    await engine.dispose()
    print("🔴 Сервер остановлен")
# ---------------------------------------------------
# ✅ 0. ОБСЛУЖИВАНИЕ ФРОНТЕНДА
# ---------------------------------------------------
app.mount("/app", StaticFiles(directory="frontend", html=True), name="frontend")
@app.get("/")
async def read_root():
    """Перенаправление на фронтенд."""
    return RedirectResponse(url="/app")
# ---------------------------------------------------
# ✅ 1. ВРАЧИ (PRACTITIONERS)
# ---------------------------------------------------
@app.get("/practitioners", response_model=List[PractitionerOut])
async def list_practitioners(db: AsyncSession = Depends(get_db)):
    """Получить список всех врачей."""
    from sqlalchemy import select
    result = await db.execute(select(Practitioner))
    doctors = result.scalars().all()
    print(f"📋 Возвращено {len(doctors)} врачей")
    return doctors

@app.get("/practitioners/{practitioner_id}/available_slots", response_model=List[str])
async def get_practitioner_slots(
    practitioner_id: int, 
    date: str, 
    db: AsyncSession = Depends(get_db)
):

    """Получить свободные слоты для врача на указанную дату."""
    try:
        from datetime import datetime
        target_date = datetime.strptime(date, '%Y-%m-%d').date()
        slots = await get_available_slots(db, practitioner_id, target_date)
        print(f"⏰ Свободные слоты для врача {practitioner_id} на {date}: {len(slots)}")
        return slots if slots else []
    except ValueError:
        raise HTTPException(status_code=400, detail="Неверный формат даты. Используйте YYYY-MM-DD.")
    except Exception as e:
        print(f"❌ Ошибка получения слотов: {e}")
        raise HTTPException(status_code=500, detail="Ошибка получения слотов")

# ---------------------------------------------------
# ✅ 2. ТИПЫ ПРИЕМОВ (APPOINTMENT TYPES)
# ---------------------------------------------------

@app.get("/appointment-types", response_model=List[AppointmentTypeOut])
async def list_appointment_types(db: AsyncSession = Depends(get_db)):
    """Получить список всех типов приемов."""
    from sqlalchemy import select

    result = await db.execute(select(AppointmentType))

    types = result.scalars().all()

    print(f"📋 Возвращено {len(types)} типов приемов")

    return types


# ---------------------------------------------------
# ✅ 3. СОЗДАНИЕ ЗАПИСИ (APPOINTMENTS)
# ---------------------------------------------------
@app.post("/appointments", response_model=AppointmentOut, status_code=201)
async def create_appointment(
    appointment_data: AppointmentCreate, 
    db: AsyncSession = Depends(get_db)
):
    """Создать новую запись на прием."""
    try:
        print(f"📝 Создание записи: {appointment_data.patient_name} к врачу {appointment_data.practitioner_id}")
        # Проверяем существование врача
        from sqlalchemy import select
        practitioner = await db.execute(
            select(Practitioner).where(Practitioner.id == appointment_data.practitioner_id)
        )
        if not practitioner.scalar_one_or_none():
            raise HTTPException(status_code=404, detail="Врач не найден")

        # Проверяем существование типа приема
        appointment_type = await db.execute(
            select(AppointmentType).where(AppointmentType.id == appointment_data.appointment_type_id)
        )
        if not appointment_type.scalar_one_or_none():
            raise HTTPException(status_code=404, detail="Тип приема не найден")

        # ✅ Создаем запись с NAIVE временем (без timezone)
        appointment_time_naive = appointment_data.start_time.replace(tzinfo=None)
        arrival_time_naive = datetime.utcnow().replace(tzinfo=None)
        new_appointment = Appointment(

            practitioner_id=appointment_data.practitioner_id,
            appointment_type_id=appointment_data.appointment_type_id,
            client_name=appointment_data.patient_name,
            client_phone=appointment_data.patient_phone,
            appointment_time=appointment_time_naive,
            arrival_time=arrival_time_naive,
            status="booked"
        )

        db.add(new_appointment)
        await db.commit()
        await db.refresh(new_appointment)
        print(f"✅ Запись создана! ID: {new_appointment.id}")
        return new_appointment

    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        print(f"❌ Ошибка создания записи: {type(e).__name__}: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail="Ошибка сохранения записи")
    
@app.get("/appointments/patient", response_model=List[PatientAppointmentOut])
async def get_patient_appointments(
    phone: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Получить все активные записи (статус 'booked' или 'arrived')
    для пациента по номеру телефона.
    """
    
    # Ищем записи по номеру телефона, которые еще не завершены
    stmt = select(
        Appointment.id,
        Appointment.appointment_time,
        Appointment.status,
        # Получаем имя врача, объединяя таблицы
        Practitioner.name.label('practitioner_name'),
        # Получаем название типа приема
        AppointmentType.title.label('appointment_type_title')
    ).join(
        Practitioner, Appointment.practitioner_id == Practitioner.id
    ).join(
        AppointmentType, Appointment.appointment_type_id == AppointmentType.id
    ).where(
        Appointment.client_phone == phone,
        Appointment.status.in_(['booked', 'arrived', 'late'])
    ).order_by(
        Appointment.appointment_time
    )

    result = await db.execute(stmt)
    # Используем RowMapping, чтобы Pydantic мог принять поля с алиасами (label)
    appointments_raw = result.mappings().all() 
    
    # Преобразование RowMapping в List[PatientAppointmentOut]
    appointments = [PatientAppointmentOut.model_validate(raw) for raw in appointments_raw]
    
    print(f"📋 Найдено {len(appointments)} записей для пациента с тел. {phone}")
    return appointments

# ---------------------------------------------------
# ✅ 4. ДОПОЛНИТЕЛЬНЫЕ ЭНДПОИНТЫ ДЛЯ МОНИТОРИНГА
# ---------------------------------------------------

@app.get("/health")
async def health_check():
    """Проверка работоспособности сервера."""
    return {"status": "healthy", "message": "ClinicQueue API работает!"}


@app.post("/simulate-simpy")
async def simulate_with_simpy():
    """Запуск реалистичной SimPy-симуляции (для курса JYU)"""
    # Теперь run_simulation — это псевдоним для simulate_patient_flow
    result = await run_simulation(duration_minutes=480, lambda_rate_per_hour=0.25)
    return result

# ---------------------------------------------------
# ✅ 5. АНАЛИТИКА / СИМУЛЯЦИЯ (M/M/s)
# ---------------------------------------------------
@app.post("/analytics/simulate", response_model=SimulationResult)
async def simulate_analytics(input_data: SimulationInput):
    """
    Рассчитать ключевые метрики системы массового обслуживания M/M/s
    (Многие каналы, экспоненциальное время прихода/обслуживания).
    """
    from .analytics import calculate_m_m_s_metrics
    
    metrics = calculate_m_m_s_metrics(input_data)
    
    if "error" in metrics:
          raise HTTPException(status_code=400, detail=metrics["error"])
    
    return {
        "status": "success",
        "input": input_data,
        "metrics": metrics,
        "note": "Расчет M/M/s"
    }

# ---------------------------------------------------
# ✅ 6. АКТУАЛЬНАЯ СТАТИСТИКА (ИСПОЛЬЗУЕМ ЭТОТ, более полный блок)
# ---------------------------------------------------
# main.py, строка ~298
@app.get("/stats", response_model=Statistics)
async def get_stats(db: AsyncSession = Depends(get_db)):
    """Возвращает общую статистику системы..."""
    from .analytics import get_real_time_stats
    return await get_real_time_stats(db)

async def get_real_time_stats(db: AsyncSession) -> Statistics:
    """
    Собирает статистику в реальном времени из базы данных.
    """
    # 1. Считаем количество сущностей
    doctors_count = (await db.execute(select(func.count(Practitioner.id)))).scalar_one()
    types_count = (await db.execute(select(func.count(AppointmentType.id)))).scalar_one()
    
    # 2. Считаем активные записи в очереди
    # Считаем все записи, которые еще не завершены ('completed' или 'cancelled')
    active_appointments_count = (
        await db.execute(
            select(func.count(Appointment.id)).where(
                Appointment.status.in_(['booked', 'arrived', 'late'])
            )
        )
    ).scalar_one()

    # 3. Расчет метрик ожидания 
    
    # ВАЖНО: Front-end (index.html) ожидает эти поля, поэтому возвращаем их
    return Statistics(
        doctors=doctors_count,
        appointment_types=types_count,
        appointments=active_appointments_count,
        avg_wait=0.0, 
        p90_wait=0.0
    )