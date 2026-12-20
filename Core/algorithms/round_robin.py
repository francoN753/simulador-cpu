# Round Robin reparte la CPU por turnos entre los procesos listos.
# El quantum fija la duración máxima de cada turno en unidades de tiempo.

from collections import deque
from typing import Deque, List
from Core.process import Process, ProcessState
from Core.scheduler import GanttBlock, Scheduler, SimulationResult


class RoundRobinScheduler(Scheduler):
    def __init__(self, quantum: int = 2) -> None:
        # Cada turno debe hacer avanzar el reloj de la simulación.
        if type(quantum) is not int or quantum <= 0:
            raise ValueError("El quantum debe ser un entero mayor que 0.")
        self.quantum = quantum
        self.name = f"Round Robin (Q={quantum})"

    def _schedule(self, processes: List[Process]) -> SimulationResult:
        # El PID ordena las llegadas simultáneas. Después, la cola FIFO
        # conserva el orden de los turnos con popleft al frente y append al final.
        pending = deque(sorted(processes, key=lambda p: (p.arrival_time, p.pid)))
        ready: Deque[Process] = deque()
        completed: List[Process] = []
        gantt: List[GanttBlock] = []
        current_time = 0

        def admit_arrivals() -> None:
            while pending and pending[0].arrival_time <= current_time:
                arriving = pending.popleft()
                arriving.state = ProcessState.READY
                ready.append(arriving)

        while pending or ready:
            if not ready:
                # Sin procesos listos, el reloj salta hasta la siguiente llegada.
                next_arrival = pending[0].arrival_time
                self._append_gantt(gantt, "IDLE", current_time, next_arrival)
                current_time = next_arrival
                admit_arrivals()
            proc = ready.popleft()
            # El tiempo de respuesta depende solo del primer turno del proceso.
            if proc.start_time is None:
                proc.start_time = current_time
            proc.state = ProcessState.RUNNING
            # Si termina antes de agotar el quantum, la CPU se libera de inmediato.
            exec_time = min(self.quantum, proc.remaining_time)
            end_time = current_time + exec_time
            self._append_gantt(gantt, proc.pid, current_time, end_time)
            proc.remaining_time -= exec_time
            current_time = end_time
            # Las llegadas durante el turno, incluso en el instante de cierre,
            # entran en la cola antes de reencolar al proceso que agotó su quantum.
            admit_arrivals()
            if proc.remaining_time == 0:
                proc.completion_time = current_time
                proc.state = ProcessState.TERMINATED
                completed.append(proc)
            else:
                proc.state = ProcessState.READY
                ready.append(proc)

        return SimulationResult(self.name, completed, gantt, current_time)
