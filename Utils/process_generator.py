"""Creación de procesos desde el formulario y de los planificadores por nombre."""
from typing import List

from Core.process import Process
from Core.scheduler import Scheduler

# Nombres de algoritmo que muestra la interfaz (selector del panel de control).
FCFS = "FCFS"
SJF = "SJF"
ROUND_ROBIN = "Round Robin"
PRIORITY = "Prioridades"
ALGORITHMS = (FCFS, SJF, ROUND_ROBIN, PRIORITY)


def parse_process_fields(pid: str, arrival: str, burst: str, priority: str) -> Process:
    # Convierte los textos del formulario en un Process validado.
    try:
        arr_int, burst_int, prio_int = int(arrival), int(burst), int(priority)
    except ValueError as exc:
        raise ValueError("Llegada, ráfaga y prioridad deben ser números enteros.") from exc
    return Process(pid.strip(), arr_int, burst_int, prio_int)


def create_scheduler(algorithm: str, quantum: int = 2, preemptive_priority: bool = False) -> Scheduler:
    """Crea el planificador de un algoritmo; quantum y desalojo solo aplican a RR y Prioridades."""
    from Core.algorithms.fcfs import FCFSScheduler
    from Core.algorithms.sjf import SJFScheduler
    from Core.algorithms.round_robin import RoundRobinScheduler
    from Core.algorithms.priority import PriorityScheduler
    if algorithm == FCFS:
        return FCFSScheduler()
    if algorithm == SJF:
        return SJFScheduler()
    if algorithm == ROUND_ROBIN:
        return RoundRobinScheduler(quantum)
    if algorithm == PRIORITY:
        return PriorityScheduler(preemptive_priority)
    raise ValueError(f"Algoritmo desconocido: {algorithm}")


def build_scheduler_suite(quantum: int, preemptive_priority: bool) -> List[Scheduler]:
    # Los cuatro planificadores con los mismos parámetros, para la comparación.
    return [create_scheduler(a, quantum, preemptive_priority) for a in ALGORITHMS]
