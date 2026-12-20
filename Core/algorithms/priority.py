# Planificación por prioridades con o sin desalojo.
# Un valor numérico menor indica mayor prioridad.

from collections import deque
from heapq import heappop, heappush
from typing import List
from Core.process import Process, ProcessState
from Core.scheduler import GanttBlock, Scheduler, SimulationResult


class PriorityScheduler(Scheduler):
    def __init__(self, preemptive: bool = False) -> None:
        # Con apropiación, una nueva llegada puede interrumpir al proceso en ejecución.
        self.preemptive = preemptive
        mode = "Apropiativo" if preemptive else "No Apropiativo"
        self.name = f"Prioridades ({mode})"

    def _schedule(self, processes: List[Process]) -> SimulationResult:
        # pending se ordena por llegada para localizar el próximo evento.
        # ready reúne las nuevas llegadas y los procesos que aún necesitan CPU.
        pending = deque(sorted(processes, key=lambda p: p.arrival_time))
        ready = []
        completed: List[Process] = []
        gantt: List[GanttBlock] = []
        current_time = 0

        while pending or ready:
            while pending and pending[0].arrival_time <= current_time:
                proc = pending.popleft()
                proc.state = ProcessState.READY
                heappush(ready, (proc.priority, proc.arrival_time, proc.pid, proc))
            if not ready:
                next_arrival = pending[0].arrival_time
                self._append_gantt(gantt, "IDLE", current_time, next_arrival)
                current_time = next_arrival
                continue
            # A igual prioridad se respeta la llegada original, incluso después
            # de un desalojo. El PID resuelve el último empate.
            entry = heappop(ready)
            proc = entry[-1]
            # Al reanudar un proceso se conserva su primer inicio para las métricas.
            if proc.start_time is None:
                proc.start_time = current_time
            proc.state = ProcessState.RUNNING
            exec_time = proc.remaining_time
            if self.preemptive and pending:
                # En la próxima llegada se vuelve a comparar la prioridad.
                until_arrival = pending[0].arrival_time - current_time
                exec_time = min(exec_time, until_arrival)
            end_time = current_time + exec_time
            self._append_gantt(gantt, proc.pid, current_time, end_time)
            proc.remaining_time -= exec_time
            current_time = end_time
            if proc.remaining_time == 0:
                proc.completion_time = current_time
                proc.state = ProcessState.TERMINATED
                completed.append(proc)
            else:
                # Si el mismo proceso vuelve a ganar, _append_gantt une los
                # intervalos contiguos en un único bloque de ejecución.
                proc.state = ProcessState.READY
                heappush(ready, entry)

        return SimulationResult(self.name, completed, gantt, current_time)
