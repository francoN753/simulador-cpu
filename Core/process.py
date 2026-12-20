"""Estructura de un proceso simulado y sus estados."""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


# Estados del ciclo de vida que pide el enunciado.
class ProcessState(Enum):
    NEW = "Nuevo"
    READY = "Listo"
    RUNNING = "Ejecutando"
    TERMINATED = "Terminado"


# Datos de entrada (pid, llegada, ráfaga, prioridad) y datos que llena el algoritmo.
# Prioridad: un número menor indica mayor prioridad.
@dataclass
class Process:
    pid: str
    arrival_time: int
    burst_time: int
    priority: int = 1
    remaining_time: int = field(init=False)          # ráfaga pendiente (RR y desalojo)
    state: ProcessState = field(default=ProcessState.NEW, init=False)
    start_time: Optional[int] = field(default=None, init=False)       # primera vez en CPU
    completion_time: Optional[int] = field(default=None, init=False)  # instante en que termina

    def __post_init__(self) -> None:
        # Valida los datos al crear el proceso; los errores se muestran en la interfaz.
        if not self.pid or not str(self.pid).strip():
            raise ValueError("El ID del proceso no puede estar vacío.")
        if self.arrival_time < 0:
            raise ValueError(f"{self.pid}: el tiempo de llegada debe ser >= 0.")
        if self.burst_time <= 0:
            raise ValueError(f"{self.pid}: el tiempo de ráfaga debe ser > 0.")
        if self.priority < 0:
            raise ValueError(f"{self.pid}: la prioridad debe ser >= 0.")
        self.remaining_time = self.burst_time

    def clone(self) -> Process:
        # Copia limpia para que cada simulación empiece desde el estado inicial.
        return Process(self.pid, self.arrival_time, self.burst_time, self.priority)
