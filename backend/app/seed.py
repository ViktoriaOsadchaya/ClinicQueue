# backend/app/seed.py

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from datetime import time
from .models import Practitioner, AppointmentType, Schedule

async def seed_database_async(db: AsyncSession):
    # Проверка на дублирование данных
    result = await db.execute(select(Practitioner).limit(1))
    if result.scalars().first():
        return

    # 1. Создание Врачей
    practitioners = [
        Practitioner(name="Иванов И. И.", specialty="Терапевт"),
        Practitioner(name="Петрова А. К.", specialty="Кардиолог"),
    ]
    db.add_all(practitioners)

    # 2. Создание Расписания 
    schedules = [
        Schedule(practitioner_id=1, day_of_week=i, start_time=time(9, 0), end_time=time(17, 0), slot_duration_minutes=30)
        for i in range(1, 6) # ПН-ПТ
    ]
    schedules.append(Schedule(practitioner_id=2, day_of_week=2, start_time=time(10, 0), end_time=time(14, 0), slot_duration_minutes=60))
    db.add_all(schedules)

    # 3. Создание Типов Приемов
    appointment_types = [
        AppointmentType(title="Общая консультация", duration_min=15),
        AppointmentType(title="Повторный осмотр", duration_min=25),
    ]
    db.add_all(appointment_types)

    await db.commit()