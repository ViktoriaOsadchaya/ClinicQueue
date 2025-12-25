# backend/app/models.py

from sqlalchemy import Column, Integer, String, DateTime, Time, ForeignKey
from sqlalchemy.orm import relationship, declarative_base
from datetime import datetime

Base = declarative_base()

# --- ВРАЧИ ---
class Practitioner(Base):
    __tablename__ = "practitioners"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True, nullable=False)
    specialty = Column(String) 
    appointments = relationship("Appointment", back_populates="practitioner")
    
# --- ТИПЫ ПРИЕМОВ ---
class AppointmentType(Base):
    __tablename__ = "appointment_types"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True, nullable=False) 
    duration_min = Column(Integer, nullable=False) 
    appointments = relationship("Appointment", back_populates="appointment_type")

# --- ЗАПИСЬ НА ПРИЕМ (С ИСПРАВЛЕННЫМ service_start_at) ---
class Appointment(Base):
    __tablename__ = "appointments"
    
    id = Column(Integer, primary_key=True, index=True)
    practitioner_id = Column(Integer, ForeignKey("practitioners.id"), nullable=False)
    appointment_type_id = Column(Integer, ForeignKey("appointment_types.id"), nullable=False)
    
    client_name = Column(String, nullable=False)
    client_phone = Column(String)
    
    appointment_time = Column(DateTime, nullable=False)
    arrival_time = Column(DateTime, default=datetime.utcnow) 
    service_start_at = Column(DateTime, nullable=True) # 💥 ИСПРАВЛЕНО
    status = Column(String, default="booked") 

    practitioner = relationship("Practitioner", back_populates="appointments")
    appointment_type = relationship("AppointmentType", back_populates="appointments")
    
# --- РАСПИСАНИЕ ---
class Schedule(Base):
    __tablename__ = "schedules"
    id = Column(Integer, primary_key=True, index=True)
    practitioner_id = Column(Integer, ForeignKey("practitioners.id"), nullable=False)
    day_of_week = Column(Integer, nullable=False)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    slot_duration_minutes = Column(Integer, default=30)
    practitioner = relationship("Practitioner")