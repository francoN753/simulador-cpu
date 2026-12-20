# Simulador de Algoritmos de Planificación de CPU

Proyecto de **Sistemas Operativos** (UCAB · Prof. Gustavo Lara Jr.).

Simulador de escritorio que implementa y compara FCFS, SJF (no apropiativo), Round Robin (quantum configurable) y Prioridades (con o sin desalojo), calcula sus métricas y muestra los resultados en una interfaz Tkinter.

## Cómo ejecutarlo (Ubuntu 24.04)

```bash
make setup      # instala python3-tk y python3-matplotlib (una sola vez)
make            # abre el simulador (equivale a: make run)
make test       # 14 pruebas contra el cálculo manual de los conjuntos 1 y 2
make ejecutable  # genera dist/simulador (un solo archivo) y dist/data
make clean       # borra los __pycache__, build/ y dist/
```

### Ejecutable

`make ejecutable` empaqueta el programa en `dist/simulador` y copia los conjuntos de prueba en `dist/data`. Para entregarlo o usarlo en otra máquina con Ubuntu basta con copiar la carpeta `dist/` y correr `./simulador` dentro de ella. Necesita `python3-tk` y `python3-matplotlib` instalados (`make setup`).

Requisitos: Python 3.12, Tkinter (Tk 8.6) y matplotlib 3.6.

## Uso

1. **Procesos**: se cargan con «Cargar archivo…», con el selector de conjuntos (1, 2 y 3) o a mano con el formulario (Agregar, Actualizar, Eliminar, Vaciar). Un número de prioridad **menor** significa **mayor** prioridad.
2. **Algoritmo y parámetros**: se elige el algoritmo; el quantum se activa con Round Robin y la opción de desalojo con Prioridades.
3. **▶ Ejecutar simulación**: pestaña *Simulación* con los promedios, la tabla de métricas por proceso y el diagrama de Gantt (textual y gráfico).
4. **Comparar los 4 algoritmos**: pestaña *Comparación* con la tabla comparativa, los gráficos y la conclusión automática del mejor algoritmo (también detecta empates).

## Archivos de procesos

`data/conjunto_1.json` y `data/conjunto_2.json` son los conjuntos obligatorios del enunciado; `data/conjunto_3.json` es el caso propio (incluye un tramo de CPU ociosa). Formatos aceptados:

```json
[{"pid": "P1", "arrival_time": 0, "burst_time": 8, "priority": 3}]
```

```text
pid,llegada,rafaga,prioridad
P1,0,8,3
```

## Métricas

| Métrica | Fórmula |
|---|---|
| Retorno | finalización − llegada |
| Espera | retorno − ráfaga |
| Respuesta | primera ejecución − llegada |
| Utilización de CPU | tiempo de CPU ocupada / tiempo total × 100 |

## Estructura

```text
Core/
  process.py          # Clase Process y estados (Nuevo, Listo, Ejecutando, Terminado)
  scheduler.py        # Scheduler base, bloques de Gantt y resultado de simulación
  algorithms/         # fcfs.py, sjf.py, round_robin.py, priority.py
  metrics.py          # Métricas por proceso y del sistema; conclusión automática
UI/
  interface.py        # Ventana principal (panel de control)
  results_display.py  # Paneles de simulación y de comparación
Utils/
  file_handler.py     # Carga y guardado de procesos (.json / .csv)
  process_generator.py# Creación de procesos y de planificadores
data/                 # Conjuntos de prueba 1, 2 y 3
test_core.py          # Pruebas contra el cálculo manual
Makefile
```

## Documentación

- `docs/Manual_de_usuario.pdf`: manual de usuario (introducción, instalación, guía de uso, ejemplos y solución de problemas).
- `docs/Presentacion.pptx`: diapositivas de la exposición (14 de un máximo de 15). Incluyen el guion de la demo y notas para cada diapositiva.

## Equipo

| Integrante | Rol |
|---|---|
| Franco Nuzzo | Coordinación, repositorio, núcleo común, FCFS y Makefile |
| Ricardo Kowalski | SJF, Round Robin y Prioridades |
| Adrián Arreaza | Métricas, diagrama de Gantt y gráficos |
| Sofía Jurado-Blanco | Documentación, plan de pruebas, manual y presentación |
| Sebastián Armas | Interfaz gráfica en Tkinter |
