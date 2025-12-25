# backend/app/services.py (ИСПРАВЛЕНО)

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, extract, and_
from .models import Schedule, Appointment, AppointmentType
# 🚨 ВАЖНО: Добавляем timezone, чтобы корректно работать с UTC
from datetime import datetime, time, timedelta, date, timezone
from typing import List, Dict
import numpy as np 
import os 

# --- Расчет свободных слотов (Основная бизнес-логика) ---

async def get_available_slots(db: AsyncSession, practitioner_id: int, target_date: date) -> List[str]:
    """
    Рассчитывает список свободных временных слотов для врача на конкретную дату.
    
    Исправлено: Условие now = datetime.now() скорректировано, чтобы оно 
    отключалось для будущих дат и правильно сравнивало naive datetime.
    """
    
    day_of_week = target_date.isoweekday()

    # 1. Получение графика работы на этот день
    schedule_result = await db.execute(
        select(Schedule).where(
            and_(
                Schedule.practitioner_id == practitioner_id,
                Schedule.day_of_week == day_of_week
            )
        )
    )
    schedule = schedule_result.scalars().first()

    if not schedule:
        return [] # Нет рабочего графика

    # 2. Получение занятых слотов (забронированные записи и их длительность)
    appointments_result = await db.execute(
        select(Appointment.appointment_time, AppointmentType.duration_min)
        .join(AppointmentType, Appointment.appointment_type_id == AppointmentType.id)
        .where(
            and_(
                Appointment.practitioner_id == practitioner_id,
                # Фильтруем по дате (это корректно, т.к. appointment_time теперь naive)
                extract('year', Appointment.appointment_time) == target_date.year,
                extract('month', Appointment.appointment_time) == target_date.month,
                extract('day', Appointment.appointment_time) == target_date.day
            )
        )
    )
    
    # Создаем словарь занятых интервалов
    occupied_slots: Dict[datetime, timedelta] = {
        app_time: timedelta(minutes=duration) 
        for app_time, duration in appointments_result.all()
    }

    # 3. Генерация и проверка всех потенциальных слотов
    
    # Преобразуем Time-объекты из Schedule в naive datetime на целевую дату
    start_dt = datetime.combine(target_date, schedule.start_time)
    end_dt = datetime.combine(target_date, schedule.end_time)
    slot_duration = timedelta(minutes=schedule.slot_duration_minutes)
    
    current_time = start_dt
    available_slots = []
    
    # 🚨 ИСПРАВЛЕНИЕ: Исключаем прошедшие слоты только сегодня
    # Получаем текущее naive datetime (локальное время)
    now_naive = datetime.now()
    
    # ❗️ Условие пропуска прошедших слотов: 
    # Если запрашиваемая дата СЕГОДНЯ, мы пропускаем слоты, время которых меньше текущего
    is_today = (target_date == now_naive.date()) 
    
    while current_time < end_dt:
        slot_end = current_time + slot_duration
        is_occupied = False
        
        # 🚨 ИСПРАВЛЕНИЕ ЛОГИКИ: Пропускаем слоты, если это сегодня И время слота уже прошло.
        if is_today and current_time < now_naive:
            current_time += slot_duration
            continue

        # Проверяем пересечение с занятыми слотами
        for occupied_start, occupied_duration in occupied_slots.items():
            occupied_end = occupied_start + occupied_duration
            
            # Условие пересечения:
            # (Начало нового слота < Конец занятого) И (Конец нового слота > Начало занятого)
            if current_time < occupied_end and slot_end > occupied_start:
                is_occupied = True
                break
        
        # Если слот не занят, добавляем его
        if not is_occupied:
            available_slots.append(current_time.strftime("%H:%M"))

        current_time += slot_duration

    return available_slots

# --- Функции аналитики и вспомогательные функции (без изменений) ---

async def wait_durations_minutes_async(db: AsyncSession, dt_from: datetime = None, dt_to: datetime = None) -> List[float]:
    """ Заглушка, требующая service_start_at. """
    return []

def percentile_report(waits: List[float], percentiles: List[int]) -> Dict[str, float]:
    """Синхронная функция, рассчитывающая процентили времени ожидания."""
    if not waits:
        return {f"p{p}": 0.0 for p in percentiles}
        
    arr = np.array(waits)
    return {f"p{p}": float(np.percentile(arr, p)) for p in percentiles}

def send_sms(phone: str, text: str) -> None:
    """Заглушка для отправки SMS."""
    sender = os.getenv("SMS_SENDER_NAME", "ClinicQueue")
    print(f"[SMS::{sender}] -> {phone}: {text}")