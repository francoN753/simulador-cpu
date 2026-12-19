"""Punto de entrada del simulador: make run  (o  python3 main.py)."""
import sys

from UI.interface import SchedulerApp


def main() -> None:
    if sys.platform == "win32":  # texto nítido en pantallas con escalado en Windows
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass
    app = SchedulerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
