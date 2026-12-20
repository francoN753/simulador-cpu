"""Paneles de resultados: métricas por proceso, diagrama de Gantt y comparación."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Dict, List

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from Core.metrics import SystemMetrics, best_algorithms, recommend_best_algorithm
from Core.scheduler import GanttBlock, SimulationResult

IDLE = "IDLE"
PALETTE = ["#4C78A8", "#F58518", "#54A24B", "#E45756", "#72B7B2",
           "#B279A2", "#EECA3B", "#9D755D", "#FF9DA6", "#79706E"]
IDLE_COLOR = "#D9D9D9"


def fmt(value: float) -> str:
    """Número con 2 decimales y coma decimal (12,50)."""
    return f"{value:.2f}".replace(".", ",")


def colors_by_process(pids: List[str]) -> Dict[str, str]:
    return {pid: PALETTE[i % len(PALETTE)] for i, pid in enumerate(sorted(pids))}


def format_gantt_text(result: SimulationResult) -> str:
    """Diagrama de Gantt textual en dos líneas, por ejemplo:

    | P1      | P2  | P3        |
    0         8     12          21
    """
    gantt: List[GanttBlock] = result.gantt
    if not gantt:
        return ""
    scale = 2 if result.total_time <= 40 else 1  # caracteres por unidad de tiempo
    bar, ticks = "", {}
    for block in gantt:
        label = "--" if block.pid == IDLE else block.pid
        width = max(len(label) + 2, block.duration * scale)
        ticks[len(bar)] = str(block.start)
        bar += "|" + label.center(width)
    ticks[len(bar)] = str(gantt[-1].end)
    bar += "|"
    line = [" "] * (len(bar) + 4)
    for pos, text in ticks.items():
        for i, ch in enumerate(text):
            if pos + i < len(line):
                line[pos + i] = ch
    return bar + "\n" + "".join(line).rstrip()


def _table(parent: tk.Misc, columns: List[tuple], height: int) -> ttk.Treeview:
    """Treeview con barra de desplazamiento; el marco contenedor queda en `.frame`."""
    frame = ttk.Frame(parent)
    tree = ttk.Treeview(frame, columns=[c for c, _ in columns], show="headings", height=height)
    for name, width in columns:
        tree.heading(name, text=name)
        tree.column(name, width=width, anchor="center", stretch=True)
    scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)
    tree.pack(side="left", fill="both", expand=True)
    scroll.pack(side="right", fill="y")
    tree.frame = frame
    return tree


class SimulationPanel(ttk.Frame):
    """Resultado de un algoritmo: resumen, tabla de métricas y diagrama de Gantt."""

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent, padding=8)
        self.title = ttk.Label(self, text="Ejecuta una simulación para ver los resultados.",
                               style="Title.TLabel")
        self.title.pack(anchor="w")

        summary = ttk.Frame(self)
        summary.pack(fill="x", pady=(6, 8))
        self.values: Dict[str, ttk.Label] = {}
        for i, name in enumerate(["Retorno promedio", "Espera promedio",
                                  "Respuesta promedio", "Utilización de CPU"]):
            card = ttk.Frame(summary, style="Card.TFrame", padding=(10, 6))
            card.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 6, 0))
            summary.columnconfigure(i, weight=1)
            ttk.Label(card, text=name, style="CardName.TLabel").pack(anchor="w")
            self.values[name] = ttk.Label(card, text="—", style="CardValue.TLabel")
            self.values[name].pack(anchor="w")

        ttk.Label(self, text="Métricas por proceso", style="Section.TLabel").pack(anchor="w")
        self.table = _table(self, [("Proceso", 70), ("Llegada", 70), ("Ráfaga", 70),
                                   ("Prioridad", 70), ("Finalización", 90), ("Retorno", 70),
                                   ("Espera", 70), ("Respuesta", 80)], height=6)
        self.table.frame.pack(fill="x", pady=(2, 8))

        ttk.Label(self, text="Diagrama de Gantt", style="Section.TLabel").pack(anchor="w")
        self.gantt_text = tk.Text(self, height=3, wrap="none", font="TkFixedFont",
                                  relief="flat", background="#F7F7F7")
        self.gantt_text.pack(fill="x", pady=(2, 4))
        self.gantt_text.configure(state="disabled")

        self.figure = Figure(figsize=(7, 1.9), dpi=100)
        self.figure.subplots_adjust(left=0.03, right=0.98, bottom=0.26, top=0.97)
        self.canvas = FigureCanvasTkAgg(self.figure, master=self)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

    def show(self, result: SimulationResult, metrics: SystemMetrics) -> None:
        self.title.configure(text=f"Algoritmo: {metrics.algorithm_name}")
        self.values["Retorno promedio"].configure(text=fmt(metrics.avg_turnaround))
        self.values["Espera promedio"].configure(text=fmt(metrics.avg_waiting))
        self.values["Respuesta promedio"].configure(text=fmt(metrics.avg_response))
        self.values["Utilización de CPU"].configure(text=f"{fmt(metrics.cpu_utilization)} %")

        self.table.delete(*self.table.get_children())
        for m in metrics.per_process:
            self.table.insert("", "end", values=(
                m.pid, m.arrival_time, m.burst_time, m.priority, m.completion_time,
                m.turnaround_time, m.waiting_time, m.response_time))

        self.gantt_text.configure(state="normal")
        self.gantt_text.delete("1.0", "end")
        self.gantt_text.insert("1.0", format_gantt_text(result))
        self.gantt_text.configure(state="disabled")
        self._draw_gantt(result)

    def _draw_gantt(self, result: SimulationResult) -> None:
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        colors = colors_by_process([p.pid for p in result.processes])
        for block in result.gantt:
            if block.pid == IDLE:
                ax.broken_barh([(block.start, block.duration)], (0, 1), facecolors=IDLE_COLOR,
                               edgecolor="white", hatch="//")
                continue
            ax.broken_barh([(block.start, block.duration)], (0, 1), facecolors=colors[block.pid],
                           edgecolor="white", linewidth=1.5)
            ax.text(block.start + block.duration / 2, 0.5, block.pid, ha="center", va="center",
                    color="white", fontsize=9, fontweight="bold")
        ticks = sorted({b.start for b in result.gantt} | {result.total_time})
        ax.set_xticks(ticks)
        ax.tick_params(axis="x", labelsize=8)
        ax.set_yticks([])
        ax.set_ylim(-0.6, 1.6)
        ax.set_xlim(0, max(1, result.total_time))
        ax.set_xlabel("Tiempo", fontsize=9)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        self.canvas.draw_idle()


class ComparisonPanel(ttk.Frame):
    """Tabla comparativa, conclusión automática y gráficos de comparación."""

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent, padding=8)
        self.title = ttk.Label(self, text="Pulsa «Comparar los 4 algoritmos» para ver la comparación.",
                               style="Title.TLabel")
        self.title.pack(anchor="w")

        self.table = _table(self, [("Algoritmo", 170), ("Retorno prom.", 100),
                                   ("Espera prom.", 100), ("Respuesta prom.", 110),
                                   ("Utilización CPU", 110)], height=4)
        self.table.frame.pack(fill="x", pady=(8, 8))
        self.table.tag_configure("best", background="#E3F2E1")

        self.conclusion = ttk.Label(self, text="", style="Conclusion.TLabel",
                                    wraplength=760, justify="left")
        self.conclusion.pack(fill="x", pady=(0, 8))

        self.figure = Figure(figsize=(7, 3.2), dpi=100)
        self.canvas = FigureCanvasTkAgg(self.figure, master=self)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

    def show(self, metrics_list: List[SystemMetrics]) -> None:
        winners = {m.algorithm_name for m in best_algorithms(metrics_list)}
        self.title.configure(text="Comparación de algoritmos")
        self.table.delete(*self.table.get_children())
        for m in metrics_list:
            self.table.insert("", "end", tags=("best",) if m.algorithm_name in winners else (),
                              values=(m.algorithm_name, fmt(m.avg_turnaround), fmt(m.avg_waiting),
                                      fmt(m.avg_response), f"{fmt(m.cpu_utilization)} %"))
        self.conclusion.configure(text="Conclusión: " + recommend_best_algorithm(metrics_list))
        self._draw_charts(metrics_list)

    def _draw_charts(self, metrics_list: List[SystemMetrics]) -> None:
        self.figure.clear()
        times, cpu = self.figure.subplots(1, 2, gridspec_kw={"width_ratios": [3.2, 1]})
        labels = [m.algorithm_name.replace(" (", "\n(") for m in metrics_list]
        xs = range(len(metrics_list))
        series = [("Retorno", "avg_turnaround", "#4C78A8"),
                  ("Espera", "avg_waiting", "#F58518"),
                  ("Respuesta", "avg_response", "#54A24B")]
        width = 0.28
        for i, (name, field, color) in enumerate(series):
            values = [getattr(m, field) for m in metrics_list]
            bars = times.bar([x + (i - 1) * width for x in xs], values, width, label=name, color=color)
            times.bar_label(bars, labels=[fmt(v) for v in values], fontsize=6, padding=2)
        times.set_xticks(list(xs))
        times.set_xticklabels(labels, fontsize=8)
        times.set_ylabel("Unidades de tiempo", fontsize=9)
        times.set_title("Tiempos promedio (menor es mejor)", fontsize=10)
        # Leyenda en una fila sobre el gráfico para que no tape las barras.
        times.legend(fontsize=8, frameon=False, ncol=3, loc="upper center",
                     bbox_to_anchor=(0.5, 1.0))
        times.set_ylim(0, max(m.avg_turnaround for m in metrics_list) * 1.3)

        values = [m.cpu_utilization for m in metrics_list]
        bars = cpu.bar(list(xs), values, 0.6, color="#72B7B2")
        cpu.bar_label(bars, labels=[f"{v:.1f}".replace(".", ",") for v in values],
                      fontsize=6, padding=2)
        cpu.set_xticks(list(xs))
        # Nombre corto (FCFS, SJF, RR, Prio.) para que quepa bajo cada barra.
        cpu.set_xticklabels([m.algorithm_name.split(" (")[0].replace("Round Robin", "RR")
                             .replace("Prioridades", "Prio.")
                             for m in metrics_list], fontsize=7)
        cpu.set_ylim(0, 115)
        cpu.set_title("Utilización de CPU (%)", fontsize=10)
        for ax in (times, cpu):
            for side in ("top", "right"):
                ax.spines[side].set_visible(False)
        self.figure.tight_layout()
        self.canvas.draw_idle()
