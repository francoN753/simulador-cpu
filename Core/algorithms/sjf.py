# SJF no apropiativo (Shortest Job First).
# Cada vez que la CPU queda libre, se elige la ráfaga más corta disponible.

from collections import deque
from heapq import heappop, heappush
from typing import List
from Core.process import Process, ProcessState
from Core.scheduler import GanttBlock, Scheduler, SimulationResult


class SJFScheduler(Scheduler):
    name = "SJF (No Apropiativo)"

    def _schedule(self, processes: List[Process]) -> SimulationResult:
        # pending conserva las llegadas futuras. Solo los procesos en ready
        # pueden competir por la CPU en el instante current_time.
        pending = deque(sorted(processes, key=lambda p: p.arrival_time))
        ready = []
        completed: List[Process] = []
        gantt: List[GanttBlock] = []
        current_time = 0

        while pending or ready:
            while pending and pending[0].arrival_time <= current_time:
                proc = pending.popleft()
                proc.state = ProcessState.READY
                # El montículo selecciona la menor ráfaga y desempata por llegada y PID.
                heappush(ready, (proc.burst_time, proc.arrival_time, proc.pid, proc))
            if not ready:
                # La CPU queda ociosa hasta la próxima llegada. El intervalo
                # IDLE cuenta para el tiempo total y la utilización de CPU.
                next_arrival = pending[0].arrival_time
                self._append_gantt(gantt, "IDLE", current_time, next_arrival)
                current_time = next_arrival
                continue
            _, _, _, proc = heappop(ready)
            proc.start_time = current_time
            proc.state = ProcessState.RUNNING
            # La ráfaga se ejecuta completa. Las llegadas durante este intervalo
            # se incorporan a ready al comenzar la siguiente iteración.
            end_time = current_time + proc.burst_time
            self._append_gantt(gantt, proc.pid, current_time, end_time)
            proc.remaining_time = 0
            proc.completion_time = end_time
            proc.state = ProcessState.TERMINATED
            current_time = end_time
            completed.append(proc)

        return SimulationResult(self.name, completed, gantt, current_time)
