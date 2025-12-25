# backend/app/simulation.py
import simpy
import random
from datetime import datetime, timedelta
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from .models import Practitioner, AppointmentType, Appointment
from .database import AsyncSessionLocal


async def simulate_patient_flow(
    duration_minutes: int = 480,      # 8-часовой рабочий день
    lambda_rate_per_hour: float = 15.0   # среднее количество пациентов в час
):
    """
    Реалистичная симуляция потока пациентов с использованием SimPy
    (подходит для курса Simulation в University of Jyväskylä)
    """
    lambda_per_minute = lambda_rate_per_hour / 60.0

    async with AsyncSessionLocal() as db:
        # Загружаем врачей и типы приёмов из БД
        practitioners = (await db.execute(select(Practitioner))).scalars().all()
        types = (await db.execute(select(AppointmentType))).scalars().all()

        if not practitioners:
            return {"error": "Нет врачей в базе данных"}
        if not types:
            return {"error": "Нет типов приёмов в базе данных"}

        patient_counter = 0

        def patient_generator(env):
            nonlocal patient_counter
            while True:
                # Экспоненциальное межприходное время (Пуассон)
                yield env.timeout(random.expovariate(lambda_per_minute))

                patient_counter += 1
                doctor = random.choice(practitioners)
                visit_type = random.choice(types)

                # Время записи — текущее время симуляции
                sim_time = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0) + timedelta(minutes=env.now)
                
                # Реальное время прихода пациента (с возможным опозданием/ранним приходом)
                arrival_offset = random.gauss(0, 10)  # ±10 минут в среднем
                arrival_time = sim_time + timedelta(minutes=arrival_offset)

                appointment = Appointment(
                    practitioner_id=doctor.id,
                    appointment_type_id=visit_type.id,
                    client_name=f"Пациент_{patient_counter:04d}",
                    client_phone=f"+3584{random.randint(10000000, 99999999)}",
                    appointment_time=sim_time,
                    arrival_time=arrival_time,
                    status="arrived" if arrival_offset <= 15 else "late" if arrival_offset > 15 else "booked",
                )
                db.add(appointment)

                print(f"[{env.now:6.1f} мин] → {appointment.client_name} → {doctor.name} ({visit_type.title}), "
                      f"пришёл в {arrival_time.strftime('%H:%M')}")

        # Запускаем SimPy
        env = simpy.Environment()
        env.process(patient_generator(env))
        env.run(until=duration_minutes)

        await db.commit()

    return {
        "status": "completed",
        "simulated_hours": round(duration_minutes / 60, 1),
        "patients_generated": patient_counter,
        "average_rate_per_hour": lambda_rate_per_hour,
        "note": "Simulation powered by SimPy — University of Jyväskylä style"
    }