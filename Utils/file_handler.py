"""Carga y guarda conjuntos de procesos en archivos de configuración.

Formatos aceptados:
    .json        ->  lista de objetos {"pid", "arrival_time", "burst_time", "priority"}
    .csv / .txt  ->  una línea por proceso: pid,llegada,rafaga,prioridad
                     (se ignoran líneas vacías, comentarios con # y la cabecera)

Todos los errores de formato se lanzan como ValueError con un mensaje listo
para mostrarle al usuario.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import List

from Core.process import Process


def load_processes(filepath: str | Path) -> List[Process]:
    """Carga procesos desde un archivo .json, .csv o .txt."""
    path = Path(filepath)
    if path.suffix.lower() == ".json":
        return load_processes_from_json(path)
    return load_processes_from_csv(path)


def save_processes(filepath: str | Path, processes: List[Process]) -> None:
    """Guarda procesos en .json o .csv según la extensión del archivo."""
    path = Path(filepath)
    if path.suffix.lower() == ".json":
        save_processes_to_json(path, processes)
    else:
        save_processes_to_csv(path, processes)


def load_processes_from_json(filepath: str | Path) -> List[Process]:
    path = Path(filepath)
    text = _read_text(path)
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path.name}: JSON inválido (línea {exc.lineno}): {exc.msg}") from exc
    if not isinstance(data, list) or not data:
        raise ValueError(f"{path.name}: el archivo debe contener una lista no vacía de procesos.")
    rows = []
    for idx, item in enumerate(data, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"{path.name}: el elemento #{idx} no es un objeto.")
        missing = [k for k in ("pid", "arrival_time", "burst_time") if k not in item]
        if missing:
            raise ValueError(f"{path.name}: al elemento #{idx} le falta: {', '.join(missing)}.")
        rows.append((idx, [item["pid"], item["arrival_time"], item["burst_time"],
                           item.get("priority", 1)]))
    return _build_processes(path.name, "elemento #", rows)


def load_processes_from_csv(filepath: str | Path) -> List[Process]:
    path = Path(filepath)
    rows = []
    for line_no, line in enumerate(_read_text(path).splitlines(), start=1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        fields = [f.strip() for f in line.replace(";", ",").split(",")]
        if fields[0].lower() in ("pid", "id", "proceso"):  # cabecera
            continue
        if len(fields) < 3:
            raise ValueError(f"{path.name}, línea {line_no}: se espera pid,llegada,rafaga[,prioridad].")
        rows.append((line_no, fields[:3] + [fields[3] if len(fields) > 3 and fields[3] else 1]))
    if not rows:
        raise ValueError(f"{path.name}: el archivo no contiene procesos.")
    return _build_processes(path.name, "línea ", rows)


def save_processes_to_json(filepath: str | Path, processes: List[Process]) -> None:
    path = Path(filepath)
    payload = [
        {"pid": p.pid, "arrival_time": p.arrival_time, "burst_time": p.burst_time, "priority": p.priority}
        for p in processes
    ]
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)


def save_processes_to_csv(filepath: str | Path, processes: List[Process]) -> None:
    path = Path(filepath)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["pid", "llegada", "rafaga", "prioridad"])
        for p in processes:
            writer.writerow([p.pid, p.arrival_time, p.burst_time, p.priority])


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ValueError(f"No se pudo leer el archivo {path}: {exc.strerror or exc}") from exc


def _build_processes(filename: str, where: str, rows: list) -> List[Process]:
    """Convierte filas [pid, llegada, ráfaga, prioridad] en Process, validando cada una."""
    processes: List[Process] = []
    seen_pids = set()
    for ref, (pid, arrival, burst, priority) in rows:
        location = f"{filename}, {where}{ref}"
        pid = str(pid).strip()
        try:
            arrival, burst, priority = int(arrival), int(burst), int(priority)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{location}: llegada, ráfaga y prioridad deben ser enteros.") from exc
        if pid in seen_pids:
            raise ValueError(f"{location}: ID de proceso duplicado ({pid}).")
        seen_pids.add(pid)
        try:
            processes.append(Process(pid, arrival, burst, priority))
        except ValueError as exc:  # reglas de Process: llegada >= 0, ráfaga > 0, ...
            raise ValueError(f"{location}: {exc}") from exc
    return processes
