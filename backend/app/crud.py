# backend/app/crud.py (ИСПРАВЛЕННЫЙ)

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from .models import Practitioner, AppointmentType
from .schemas import AppointmentCreate, PractitionerOut, AppointmentTypeOut
from typing import List

# Асинхронные CRUD-операции для получения данных

async def get_practitioners_async(db: AsyncSession) -> List[PractitionerOut]:
    result = await db.execute(select(Practitioner))
    return result.scalars().all()

async def get_appointment_types_async(db: AsyncSession) -> List[AppointmentTypeOut]:
    result = await db.execute(select(AppointmentType))
    return result.scalars().all()

# Создание пациента и записи теперь будет в main.py для простоты, 
# либо вы должны были передавать клиента в Appointment.
# Поскольку в вашем main.py нет Patient-модели, мы оставим crud минимальным.