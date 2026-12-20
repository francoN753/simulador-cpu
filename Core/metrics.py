"""Cálculo de métricas por proceso y del sistema, y elección del mejor algoritmo."""
from __future__ import annotations
from dataclasses import dataclass
from typing import List
from Core.scheduler import SimulationResult


# Métricas de un proceso.
@dataclass
class ProcessMetrics:
    pid: str
    arrival_time: int
    burst_time: int
    priority: int
    start_time: int
    completion_time: int
    turnaround_time: int
    waiting_time: int
    response_time: int


# Métricas promedio de un algoritmo y uso de CPU.
@dataclass
class SystemMetrics:
    algorithm_name: str
    per_process: List[ProcessMetrics]
    avg_turnaround: float
    avg_waiting: float
    avg_response: float
    cpu_utilization: float


def calculate_metrics(result: SimulationResult) -> SystemMetrics:
    # Retorno = fin - llegada; espera = retorno - ráfaga; respuesta = primer inicio - llegada.
    per_process: List[ProcessMetrics] = []
    for proc in sorted(result.processes, key=lambda p: p.pid):
        assert proc.start_time is not None and proc.completion_time is not None
        turnaround = proc.completion_time - proc.arrival_time
        waiting = turnaround - proc.burst_time
        response = proc.start_time - proc.arrival_time
        per_process.append(
            ProcessMetrics(
                proc.pid, proc.arrival_time, proc.burst_time, proc.priority,
                proc.start_time, proc.completion_time, turnaround, waiting, response,
            )
        )
    n = len(per_process)
    avg_turnaround = round(sum(m.turnaround_time for m in per_process) / n, 2)
    avg_waiting = round(sum(m.waiting_time for m in per_process) / n, 2)
    avg_response = round(sum(m.response_time for m in per_process) / n, 2)
    # Uso de CPU = tiempo ocupado / tiempo total x 100 (los tramos IDLE no cuentan como ocupados).
    busy_time = sum(b.duration for b in result.gantt if b.pid != "IDLE")
    cpu_util = round((busy_time / result.total_time) * 100, 2) if result.total_time > 0 else 0.0
    return SystemMetrics(result.algorithm_name, per_process, avg_turnaround, avg_waiting, avg_response, cpu_util)


def _ranking_key(m: SystemMetrics):
    # Criterio: menor espera promedio; desempata menor retorno y luego mayor uso de CPU.
    return (m.avg_waiting, m.avg_turnaround, -m.cpu_utilization)


def best_algorithms(metrics_list: List[SystemMetrics]) -> List[SystemMetrics]:
    """Devuelve el mejor algoritmo, o todos los que empatan en el primer lugar."""
    best_key = min(_ranking_key(m) for m in metrics_list)
    return [m for m in metrics_list if _ranking_key(m) == best_key]


def _decimal(value: float) -> str:
    # Coma decimal, igual que las tablas de la interfaz.
    return f"{value:.2f}".replace(".", ",")


def recommend_best_algorithm(metrics_list: List[SystemMetrics]) -> str:
    # Texto de la conclusión automática que muestra la pestaña de comparación.
    winners = best_algorithms(metrics_list)
    best = winners[0]
    figures = (
        f"(Espera promedio: {_decimal(best.avg_waiting)}, "
        f"Retorno promedio: {_decimal(best.avg_turnaround)}, "
        f"Uso de CPU: {_decimal(best.cpu_utilization)} %)."
    )

    if len(winners) == 1:
        return f"Mejor algoritmo para este conjunto: {best.algorithm_name} {figures}"
    names = ", ".join(m.algorithm_name for m in winners[:-1]) + f" y {winners[-1].algorithm_name}"
    return f"Empate: {names} obtienen el mismo resultado en este conjunto {figures}"
