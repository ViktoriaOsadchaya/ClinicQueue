# backend/app/analytics.py
import math
from .schemas import SimulationInput

# Функция для вычисления вероятности P0 в СМО M/M/s
def _calculate_p0(lambda_rate: float, mu_rate: float, s_channels: int) -> float:
    rho = lambda_rate / (s_channels * mu_rate)
    
    if rho >= 1:
        # Нестационарный случай, очередь растет бесконечно
        return 0.0

    sum_term = 0.0
    for n in range(s_channels):
        sum_term += ((lambda_rate / mu_rate)**n) / math.factorial(n)
        
    p0 = 1.0 / (sum_term + ((lambda_rate / mu_rate)**s_channels / (math.factorial(s_channels) * (1 - rho))))
    return p0

def calculate_m_m_s_metrics(data: SimulationInput) -> dict:
    """Расчет основных метрик СМО типа M/M/s."""
    L = data.lambda_rate # Интенсивность поступления (пациентов/час)
    Mu = data.mu_rate   # Интенсивность обслуживания (обслуживаний/час на канал)
    S = data.s_channels # Число каналов (врачей)
    
    # 1. Проверка на стабильность
    if L / (S * Mu) >= 1.0:
        return {
            "Lq": 0.0, "Wq": float('inf'), # Среднее время ожидания в очереди
            "L": float('inf'), "W": float('inf'), # Среднее время в системе
            "Pq": 1.0, "rho": L / Mu,
            "error": "Система нестабильна: интенсивность поступления превышает пропускную способность."
        }
    
    # 2. Расчет P0
    P0 = _calculate_p0(L, Mu, S)
    
    # 3. Вероятность того, что все каналы заняты (P_queue)
    # Используется формула: P(n >= S) = C_s * P0
    Cs = ((L / Mu)**S) / (math.factorial(S) * (1 - (L / (S * Mu))))
    Pq = P0 * Cs
    
    # 4. Средняя длина очереди (Lq)
    Lq = (Pq * L) / (S * Mu - L)
    
    # 5. Среднее время ожидания в очереди (Wq, в часах)
    Wq_hours = Lq / L
    Wq_min = Wq_hours * 60 # Время в минутах
    
    # 6. Среднее время в системе (W, в минутах)
    W_min = Wq_min + (1 / Mu) * 60
    
    # 7. Среднее количество занятых каналов (L)
    L_total = Lq + (L / Mu)
    
    return {
        "P0": round(P0, 4),           # Вероятность простоя
        "Pq": round(Pq, 4),           # Вероятность ожидания в очереди
        "Lq": round(Lq, 4),           # Средняя длина очереди
        "Wq": round(Wq_min, 1),       # Среднее время ожидания в очереди (мин)
        "L": round(L_total, 4),       # Среднее число пациентов в системе
        "W": round(W_min, 1),         # Среднее время в системе (мин)
        "rho_util": round(L / (S * Mu), 4) # Коэффициент использования каналов
    }