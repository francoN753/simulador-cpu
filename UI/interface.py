"""Ventana principal del simulador (Tkinter).

Izquierda: panel de control (procesos, algoritmo, parámetros y botones).
Derecha: pestañas «Simulación» (un algoritmo) y «Comparación» (los cuatro).

La ventana solo arma la entrada y muestra resultados: la planificación la hacen
los Scheduler de Core/algorithms y las métricas Core/metrics.py.
"""
from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from tkinter import font as tkfont
from typing import Dict, List, Optional, Tuple

from Core.metrics import calculate_metrics
from Core.process import Process
from UI.results_display import ComparisonPanel, SimulationPanel
from Utils.file_handler import load_processes, save_processes
from Utils.process_generator import (ALGORITHMS, PRIORITY, ROUND_ROBIN, build_scheduler_suite,
                                     create_scheduler)


def _find_data_dir() -> Path:
    # Desde el código fuente: <repo>/data. Desde el ejecutable (make ejecutable),
    # el código va dentro de dist/simulador y los datos quedan en dist/data.
    source = Path(__file__).resolve().parent.parent / "data"
    if source.is_dir():
        return source
    return Path(sys.argv[0]).resolve().parent / "data"


DATA_DIR = _find_data_dir()
TEST_SETS = {
    "Conjunto 1": DATA_DIR / "conjunto_1.json",
    "Conjunto 2": DATA_DIR / "conjunto_2.json",
    "Conjunto 3": DATA_DIR / "conjunto_3.json",
}
QUANTUM_DEFAULT = 2
QUANTUM_MAX = 100
FIELDS = ("ID", "Llegada", "Ráfaga", "Prioridad")


class SchedulerApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Simulador de Planificación de CPU - UCAB")
        self.geometry("1280x800")
        self.minsize(1100, 700)
        self._styles()

        self.processes: List[Process] = []
        self.var_algorithm = tk.StringVar(value=ALGORITHMS[0])
        self.var_quantum = tk.StringVar(value=str(QUANTUM_DEFAULT))
        self.var_preemptive = tk.BooleanVar(value=False)
        self.fields: Dict[str, tk.StringVar] = {f: tk.StringVar() for f in FIELDS}

        self.status = ttk.Label(self, text="Listo.", style="Status.TLabel", anchor="w",
                                padding=(10, 4))
        self.status.pack(side="bottom", fill="x")

        body = ttk.Frame(self, padding=10)
        body.pack(fill="both", expand=True)
        left = ttk.Frame(body, width=440)
        left.pack(side="left", fill="y", padx=(0, 10))
        left.pack_propagate(False)
        self._process_panel(left)
        self._algorithm_panel(left)
        self._action_buttons(left)

        self.tabs = ttk.Notebook(body)
        self.tabs.pack(side="left", fill="both", expand=True)
        self.simulation_panel = SimulationPanel(self.tabs)
        self.comparison_panel = ComparisonPanel(self.tabs)
        self.tabs.add(self.simulation_panel, text="  Simulación  ")
        self.tabs.add(self.comparison_panel, text="  Comparación  ")

        self._on_algorithm_change()
        self.load_test_set("Conjunto 1")

    # ------------------------------------------------------------------ estilos
    def _styles(self) -> None:
        family = tkfont.nametofont("TkDefaultFont").actual("family")
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("Title.TLabel", font=(family, 13, "bold"))
        s.configure("Section.TLabel", font=(family, 10, "bold"))
        s.configure("Card.TFrame", background="#EEF3F8")
        s.configure("CardName.TLabel", background="#EEF3F8", foreground="#555", font=(family, 9))
        s.configure("CardValue.TLabel", background="#EEF3F8", font=(family, 15, "bold"))
        s.configure("Conclusion.TLabel", font=(family, 10), background="#E3F2E1", padding=8)
        s.configure("Status.TLabel", background="#EEF3F8", foreground="#333")
        s.configure("Hint.TLabel", foreground="#666", font=(family, 8))
        s.configure("Run.TButton", font=(family, 10, "bold"), padding=8)
        s.configure("Treeview", rowheight=22)

    # ---------------------------------------------------------- panel procesos
    def _process_panel(self, parent: ttk.Frame) -> None:
        box = ttk.LabelFrame(parent, text="Procesos", padding=8)
        box.pack(fill="both", expand=True)

        holder = ttk.Frame(box)
        holder.pack(fill="both", expand=True)
        self.table = ttk.Treeview(holder, columns=FIELDS, show="headings", height=8,
                                  selectmode="browse")
        for c in FIELDS:
            self.table.heading(c, text=c)
            self.table.column(c, width=80, anchor="center")
        scroll = ttk.Scrollbar(holder, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        self.table.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.table.bind("<<TreeviewSelect>>", self._on_select)

        form = ttk.Frame(box)
        form.pack(fill="x", pady=(8, 4))
        for i, name in enumerate(FIELDS):
            ttk.Label(form, text=name).grid(row=0, column=i, sticky="w", padx=2)
            ttk.Entry(form, textvariable=self.fields[name], width=8).grid(
                row=1, column=i, sticky="ew", padx=2)
            form.columnconfigure(i, weight=1)
        ttk.Label(box, text="Prioridad: un número menor significa mayor prioridad.",
                  style="Hint.TLabel").pack(anchor="w")

        buttons = ttk.Frame(box)
        buttons.pack(fill="x", pady=(6, 0))
        for i, (text, action) in enumerate([("Agregar", self.add_process),
                                            ("Actualizar", self.update_process),
                                            ("Eliminar", self.delete_process),
                                            ("Vaciar", self.clear_processes)]):
            ttk.Button(buttons, text=text, command=action).grid(row=0, column=i, sticky="ew", padx=2)
            buttons.columnconfigure(i, weight=1)

        files = ttk.Frame(box)
        files.pack(fill="x", pady=(6, 0))
        ttk.Button(files, text="Cargar archivo…", command=self.load_file).grid(
            row=0, column=0, sticky="ew", padx=2)
        ttk.Button(files, text="Guardar…", command=self.save_file).grid(
            row=0, column=1, sticky="ew", padx=2)
        self.var_test_set = tk.StringVar(value="Conjunto 1")
        ttk.Combobox(files, textvariable=self.var_test_set, values=list(TEST_SETS),
                     state="readonly", width=10).grid(row=0, column=2, sticky="ew", padx=2)
        ttk.Button(files, text="Usar", width=5,
                   command=lambda: self.load_test_set(self.var_test_set.get())).grid(
            row=0, column=3, sticky="ew", padx=2)
        # Solo «Guardar…» se ajusta al espacio libre: en Linux la fuente es más ancha y se cortaban
        # «Cargar archivo…» y el nombre del conjunto.
        files.columnconfigure(1, weight=1)

    # --------------------------------------------------------- panel algoritmo
    def _algorithm_panel(self, parent: ttk.Frame) -> None:
        box = ttk.LabelFrame(parent, text="Algoritmo y parámetros", padding=8)
        box.pack(fill="x", pady=(10, 0))
        ttk.Label(box, text="Algoritmo").grid(row=0, column=0, sticky="w")
        combo = ttk.Combobox(box, textvariable=self.var_algorithm, values=ALGORITHMS,
                             state="readonly", width=18)
        combo.grid(row=0, column=1, sticky="ew", padx=(8, 0))
        combo.bind("<<ComboboxSelected>>", lambda _e: self._on_algorithm_change())

        ttk.Label(box, text="Quantum").grid(row=1, column=0, sticky="w", pady=(6, 0))
        self.spin_quantum = ttk.Spinbox(box, from_=1, to=QUANTUM_MAX,
                                        textvariable=self.var_quantum, width=8)
        self.spin_quantum.grid(row=1, column=1, sticky="w", padx=(8, 0), pady=(6, 0))

        self.check_preemptive = ttk.Checkbutton(box, text="Prioridades con desalojo",
                                                variable=self.var_preemptive)
        self.check_preemptive.grid(row=2, column=0, columnspan=2, sticky="w", pady=(6, 0))
        ttk.Label(box, text="«Comparar» usa este quantum y esta opción de desalojo.",
                  style="Hint.TLabel").grid(row=3, column=0, columnspan=2, sticky="w", pady=(6, 0))
        box.columnconfigure(1, weight=1)

    def _action_buttons(self, parent: ttk.Frame) -> None:
        box = ttk.Frame(parent)
        box.pack(fill="x", pady=(10, 0))
        ttk.Button(box, text="▶  Ejecutar simulación", style="Run.TButton",
                   command=self.run_selected).pack(fill="x")
        ttk.Button(box, text="Comparar los 4 algoritmos",
                   command=self.compare_all).pack(fill="x", pady=(6, 0))

    def _on_algorithm_change(self) -> None:
        algorithm = self.var_algorithm.get()
        self.spin_quantum.configure(state="normal" if algorithm == ROUND_ROBIN else "disabled")
        self.check_preemptive.configure(state="normal" if algorithm == PRIORITY else "disabled")

    # ----------------------------------------------------- edición de procesos
    def _refresh_table(self) -> None:
        self.table.delete(*self.table.get_children())
        for p in self.processes:
            self.table.insert("", "end", iid=p.pid,
                              values=(p.pid, p.arrival_time, p.burst_time, p.priority))

    def _on_select(self, _event=None) -> None:
        selection = self.table.selection()
        if not selection:
            return
        p = next(p for p in self.processes if p.pid == selection[0])
        for name, value in zip(FIELDS, (p.pid, p.arrival_time, p.burst_time, p.priority)):
            self.fields[name].set(str(value))

    def _read_form(self, ignore_pid: Optional[str] = None) -> Optional[Process]:
        """Valida el formulario; muestra los errores y devuelve None si algo está mal."""
        pid = self.fields["ID"].get().strip()
        errors = []
        if not pid:
            errors.append("El ID no puede estar vacío.")
        elif "," in pid or ";" in pid:
            errors.append("El ID no puede contener comas ni punto y coma.")
        elif pid != ignore_pid and any(p.pid == pid for p in self.processes):
            errors.append(f"Ya existe un proceso con ID «{pid}».")
        values = {}
        for name, minimum in (("Llegada", 0), ("Ráfaga", 1), ("Prioridad", 0)):
            text = self.fields[name].get().strip() or ("1" if name == "Prioridad" else "")
            try:
                values[name] = int(text)
                if values[name] < minimum:
                    errors.append(f"{name} debe ser mayor o igual que {minimum}.")
            except ValueError:
                errors.append(f"{name} debe ser un número entero.")
        if errors:
            messagebox.showerror("Datos inválidos", "\n".join(errors), parent=self)
            return None
        return Process(pid, values["Llegada"], values["Ráfaga"], values["Prioridad"])

    def add_process(self) -> None:
        p = self._read_form()
        if p:
            self.processes.append(p)
            self._refresh_table()
            self._clear_form()

    def update_process(self) -> None:
        selection = self.table.selection()
        if not selection:
            messagebox.showinfo("Actualizar", "Selecciona un proceso de la tabla.", parent=self)
            return
        p = self._read_form(ignore_pid=selection[0])
        if p:
            index = next(i for i, q in enumerate(self.processes) if q.pid == selection[0])
            self.processes[index] = p
            self._refresh_table()

    def delete_process(self) -> None:
        selection = self.table.selection()
        if not selection:
            messagebox.showinfo("Eliminar", "Selecciona un proceso de la tabla.", parent=self)
            return
        self.processes = [p for p in self.processes if p.pid != selection[0]]
        self._refresh_table()
        self._clear_form()

    def clear_processes(self) -> None:
        if self.processes and messagebox.askyesno("Vaciar", "¿Borrar todos los procesos?",
                                                  parent=self):
            self.processes = []
            self._refresh_table()

    def _clear_form(self) -> None:
        for var in self.fields.values():
            var.set("")

    # ---------------------------------------------------------------- archivos
    def _replace_processes(self, processes: List[Process], origin: str) -> None:
        self.processes = processes
        self._refresh_table()
        self._clear_form()
        self.status.configure(text=f"Cargados {len(processes)} procesos desde {origin}.")

    def load_test_set(self, name: str) -> None:
        try:
            self._replace_processes(load_processes(TEST_SETS[name]), name)
            self.var_test_set.set(name)
        except ValueError as exc:
            messagebox.showerror("No se pudo cargar", str(exc), parent=self)

    def load_file(self) -> None:
        path = filedialog.askopenfilename(
            parent=self, title="Cargar procesos", initialdir=DATA_DIR,
            filetypes=[("Procesos", "*.json *.csv *.txt"), ("Todos", "*.*")])
        if not path:
            return
        try:
            self._replace_processes(load_processes(path), Path(path).name)
        except ValueError as exc:
            messagebox.showerror("No se pudo cargar", str(exc), parent=self)

    def save_file(self) -> None:
        if not self.processes:
            messagebox.showinfo("Guardar", "No hay procesos para guardar.", parent=self)
            return
        path = filedialog.asksaveasfilename(
            parent=self, title="Guardar procesos", initialdir=DATA_DIR,
            defaultextension=".json", filetypes=[("JSON", "*.json"), ("CSV", "*.csv")])
        if not path:
            return
        try:
            save_processes(path, self.processes)
            self.status.configure(text=f"Procesos guardados en {Path(path).name}.")
        except OSError as exc:
            messagebox.showerror("Error al guardar", str(exc), parent=self)

    # -------------------------------------------------------------- simulación
    def _parameters(self, *, uses_quantum: bool) -> Optional[Tuple[int, bool]]:
        if not self.processes:
            messagebox.showerror("Sin procesos", "Agrega o carga al menos un proceso.", parent=self)
            return None
        # El campo puede haber quedado vacío al cambiar de algoritmo.
        if not uses_quantum:
            return QUANTUM_DEFAULT, self.var_preemptive.get()
        try:
            quantum = int(self.var_quantum.get())
        except ValueError:
            quantum = 0
        if not 1 <= quantum <= QUANTUM_MAX:
            messagebox.showerror("Quantum inválido",
                                 f"El quantum debe ser un entero entre 1 y {QUANTUM_MAX}.",
                                 parent=self)
            return None
        return quantum, self.var_preemptive.get()

    def run_selected(self) -> None:
        algorithm = self.var_algorithm.get()
        params = self._parameters(uses_quantum=algorithm == ROUND_ROBIN)
        if params is None:
            return
        try:
            scheduler = create_scheduler(algorithm, *params)
            result = scheduler.run(self.processes)
            metrics = calculate_metrics(result)
        except Exception as exc:  # un error del motor no debe tumbar la interfaz
            messagebox.showerror("Error en la simulación", str(exc), parent=self)
            return
        self.simulation_panel.show(result, metrics)
        self.tabs.select(self.simulation_panel)
        self.status.configure(text=f"Simulación de {metrics.algorithm_name} completada.")

    def compare_all(self) -> None:
        params = self._parameters(uses_quantum=True)
        if params is None:
            return
        try:
            metrics_list = [calculate_metrics(s.run(self.processes))
                            for s in build_scheduler_suite(*params)]
        except Exception as exc:
            messagebox.showerror("Error en la simulación", str(exc), parent=self)
            return
        self.comparison_panel.show(metrics_list)
        self.tabs.select(self.comparison_panel)
        self.status.configure(text="Comparación de los 4 algoritmos completada.")
