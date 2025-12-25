from pydantic import BaseModel, Field
from datetime import datetime
from typing import List, Optional
from typing import Dict, Any

class SimulationInput(BaseModel):
    lambda_rate: float
    mu_rate: float
    s_channels: int

class SimulationResult(BaseModel):
    status: str
    input: SimulationInput
    metrics: Dict[str, Any]
    note: str = "Расчет M/M/s"
# --- ✅ СХЕМА ДЛЯ ВРАЧЕЙ ---
class PractitionerOut(BaseModel):
    id: int
    name: str
    specialty: Optional[str] = None

    model_config = {
        "from_attributes": True
    }

# --- ✅ ИСПРАВЛЕННАЯ СХЕМА ДЛЯ ТИПОВ ПРИЕМОВ ---
class AppointmentTypeOut(BaseModel):
    id: int
    title: str  # ← В БД поле называется "title", НЕ "name"!
    duration_min: int  # ← В БД поле называется "duration_min", НЕ "duration_minutes"!
    code: Optional[str] = None
    model_config = {
        "from_attributes": True
    }

# --- ✅ СХЕМА ДЛЯ СОЗДАНИЯ ЗАПИСИ ---
class AppointmentCreate(BaseModel):
    practitioner_id: int
    appointment_type_id: int
    patient_name: str
    patient_phone: Optional[str] = None
    start_time: datetime
    model_config = {
        "from_attributes": True

    }

# --- ✅ СХЕМА ДЛЯ ОТВЕТА ЗАПИСИ ---
class AppointmentOut(BaseModel):
    id: int
    practitioner_id: int
    appointment_type_id: int

    # Алиасы для сопоставления с БД
    patient_name: str = Field(alias='client_name')
    patient_phone: Optional[str] = Field(alias='client_phone', default=None)
    start_time: datetime = Field(alias='appointment_time')
    arrival_time: Optional[datetime] = None

    status: str
    queue_number: Optional[int] = None
    qr_code: Optional[str] = None

    model_config = {
        "from_attributes": True,
        "populate_by_name": True

    }

# --- ✅ СХЕМА ДЛЯ ОТОБРАЖЕНИЯ ЗАПИСЕЙ ПАЦИЕНТА ---
class PatientAppointmentOut(BaseModel):
    id: int
    practitioner_name: str
    appointment_type_title: str
    
    # Данные о времени/статусе
    start_time: datetime = Field(alias='appointment_time')
    status: str

    model_config = {
        "from_attributes": True,
        "populate_by_name": True
    }

class Statistics(BaseModel):
    doctors: int = 0          # Общее количество врачей
    appointment_types: int = 0 # Общее количество типов приемов
    appointments: int = 0     # Общее количество активных записей/в очереди
    avg_wait: float = 0.0     # Среднее время ожидания (реальное, из БД)
    p90_wait: float = 0.0     # 90-й процентиль времени ожидания (реальное, из БД)