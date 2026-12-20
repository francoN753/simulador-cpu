"""Pruebas del núcleo contra el cálculo manual de los conjuntos del enunciado.

Ejecutar con:  make test   (o  python3 test_core.py)
"""
import unittest
from pathlib import Path

from Core.metrics import best_algorithms, calculate_metrics
from Core.process import Process
from Utils.file_handler import load_processes
from Utils.process_generator import FCFS, PRIORITY, ROUND_ROBIN, SJF, create_scheduler

DATA = Path(__file__).resolve().parent / "data"

CONJUNTO_1 = [("P1", 0, 8, 3), ("P2", 1, 4, 1), ("P3", 2, 9, 4), ("P4", 3, 5, 2)]
CONJUNTO_2 = [("P1", 0, 10, 2), ("P2", 2, 3, 1), ("P3", 4, 6, 3), ("P4", 6, 1, 1), ("P5", 8, 4, 2)]

# (algoritmo, quantum, desalojo) -> (retorno prom., espera prom., respuesta prom., CPU %)
ESPERADO_1 = {
    (FCFS, 2, False): (15.25, 8.75, 8.75, 100.0),
    (SJF, 2, False): (14.25, 7.75, 7.75, 100.0),
    (ROUND_ROBIN, 2, False): (19.25, 12.75, 2.0, 100.0),
    (ROUND_ROBIN, 4, False): (18.25, 11.75, 4.5, 100.0),
    (PRIORITY, 2, False): (14.25, 7.75, 7.75, 100.0),
    (PRIORITY, 2, True): (13.0, 6.5, 4.25, 100.0),
}
ESPERADO_2 = {
    (FCFS, 2, False): (13.2, 8.4, 8.4, 100.0),
    (SJF, 2, False): (11.4, 6.6, 6.6, 100.0),
    (ROUND_ROBIN, 2, False): (13.0, 8.2, 1.8, 100.0),
    (ROUND_ROBIN, 4, False): (13.8, 9.0, 4.4, 100.0),
    (PRIORITY, 2, False): (11.8, 7.0, 7.0, 100.0),
    (PRIORITY, 2, True): (9.6, 4.8, 4.0, 100.0),
}


def simular(procesos, algoritmo, quantum=2, desalojo=False):
    scheduler = create_scheduler(algoritmo, quantum, desalojo)
    resultado = scheduler.run([Process(*p) for p in procesos])
    return resultado, calculate_metrics(resultado)


class TestConjuntosObligatorios(unittest.TestCase):
    def verificar(self, procesos, esperado):
        for (algoritmo, quantum, desalojo), valores in esperado.items():
            with self.subTest(algoritmo=algoritmo, quantum=quantum, desalojo=desalojo):
                _, m = simular(procesos, algoritmo, quantum, desalojo)
                self.assertEqual((m.avg_turnaround, m.avg_waiting, m.avg_response,
                                  m.cpu_utilization), valores)

    def test_conjunto_1(self):
        self.verificar(CONJUNTO_1, ESPERADO_1)

    def test_conjunto_2(self):
        self.verificar(CONJUNTO_2, ESPERADO_2)

    def test_fcfs_conjunto_1_por_proceso(self):
        resultado, m = simular(CONJUNTO_1, FCFS)
        self.assertEqual([(b.pid, b.start, b.end) for b in resultado.gantt],
                         [("P1", 0, 8), ("P2", 8, 12), ("P3", 12, 21), ("P4", 21, 26)])
        self.assertEqual([x.waiting_time for x in m.per_process], [0, 7, 10, 18])

    def test_round_robin_conjunto_1_gantt(self):
        resultado, _ = simular(CONJUNTO_1, ROUND_ROBIN, quantum=2)
        self.assertEqual(" ".join(f"{b.pid}{b.start}-{b.end}" for b in resultado.gantt),
                         "P10-2 P22-4 P34-6 P16-8 P48-10 P210-12 P312-14 P114-16 "
                         "P416-18 P318-20 P120-22 P422-23 P323-26")

    def test_cpu_ociosa_baja_la_utilizacion(self):
        # Conjunto 3: P5 llega en t=20 y la CPU queda ociosa de 13 a 20.
        resultado, m = simular([(p.pid, p.arrival_time, p.burst_time, p.priority)
                                for p in load_processes(DATA / "conjunto_3.json")], FCFS)
        self.assertIn(("IDLE", 13, 20), [(b.pid, b.start, b.end) for b in resultado.gantt])
        self.assertEqual(m.cpu_utilization, round(16 / 23 * 100, 2))

    def test_empate_en_la_conclusion(self):
        metricas = [simular(CONJUNTO_1, a)[1] for a in (FCFS, SJF, ROUND_ROBIN, PRIORITY)]
        self.assertEqual({m.algorithm_name for m in best_algorithms(metricas)},
                         {"SJF (No Apropiativo)", "Prioridades (No Apropiativo)"})

    def test_archivos_de_datos(self):
        for nombre, procesos in (("conjunto_1.json", CONJUNTO_1), ("conjunto_2.json", CONJUNTO_2)):
            cargados = load_processes(DATA / nombre)
            self.assertEqual([(p.pid, p.arrival_time, p.burst_time, p.priority) for p in cargados],
                             procesos)
        self.assertGreaterEqual(len(load_processes(DATA / "conjunto_3.json")), 4)


class TestPlanificacion(unittest.TestCase):
    def verificar_gantt(self, procesos, algoritmo, esperado, **parametros):
        resultado, metricas = simular(procesos, algoritmo, **parametros)
        self.assertEqual([(b.pid, b.start, b.end) for b in resultado.gantt], esperado)
        return metricas

    def test_sjf_respeta_rafaga_en_curso_y_desempata_por_pid(self):
        procesos = [("P1", 0, 5, 1), ("P3", 1, 2, 1), ("P2", 1, 2, 1)]
        self.verificar_gantt(procesos, SJF, [("P1", 0, 5), ("P2", 5, 7), ("P3", 7, 9)])

    def test_llegada_al_cierre_del_quantum(self):
        procesos = [("P1", 0, 4, 1), ("P2", 2, 1, 1)]
        self.verificar_gantt(procesos, ROUND_ROBIN,
                             [("P1", 0, 2), ("P2", 2, 3), ("P1", 3, 5)], quantum=2)

    def test_prioridad_igual_conserva_turno_y_mayor_desaloja(self):
        procesos = [("P1", 0, 4, 2), ("P2", 1, 1, 2), ("P3", 2, 1, 1)]
        metricas = self.verificar_gantt(procesos, PRIORITY,
                                       [("P1", 0, 2), ("P3", 2, 3), ("P1", 3, 5),
                                        ("P2", 5, 6)], desalojo=True)
        self.assertEqual(metricas.per_process[0].response_time, 0)
        self.verificar_gantt(procesos, PRIORITY,
                             [("P1", 0, 4), ("P3", 4, 5), ("P2", 5, 6)])

    def test_cpu_ociosa_antes_y_entre_procesos(self):
        procesos = [("P1", 2, 2, 2), ("P2", 6, 1, 1)]
        esperado = [("IDLE", 0, 2), ("P1", 2, 4), ("IDLE", 4, 6), ("P2", 6, 7)]
        for algoritmo in (SJF, ROUND_ROBIN, PRIORITY):
            with self.subTest(algoritmo=algoritmo):
                self.verificar_gantt(procesos, algoritmo, esperado, quantum=1)


class TestValidacion(unittest.TestCase):
    def test_rafaga_cero(self):
        with self.assertRaises(ValueError):
            Process("P1", 0, 0)

    def test_quantum_invalido(self):
        for quantum in (0, -1, 1.5, True):
            with self.subTest(quantum=quantum), self.assertRaises(ValueError):
                create_scheduler(ROUND_ROBIN, quantum=quantum)

    def test_sin_procesos(self):
        with self.assertRaises(ValueError):
            create_scheduler(FCFS).run([])


if __name__ == "__main__":
    unittest.main(verbosity=2)
