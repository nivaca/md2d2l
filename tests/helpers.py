"""Utilidades comunes de las pruebas de md2d2l."""
import importlib.util, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXAMPLE = ROOT / "rubrica-ejemplo.md"
EXPORT = pathlib.Path(__file__).resolve().parent / "rubrics_d2l_export.xml"


def load():
    # el script no es un paquete: se carga desde su ruta
    spec = importlib.util.spec_from_file_location("md2d2l", ROOT / "md2d2l.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


TABLE = """| # | Criterio | Peso | Exc. | Bue. | Ace. | Def. |
|---|---|---|---|---|---|---|
| 1 | Uno | 3,0 | {a} |
| 2 | Dos | 2,0 | 2,00 | 1,33 | 0,67 | 0 |
| | **Total** | **5,0** | | | | |
"""

SECTION = """
### Criterio {n} — {name} ({peso})

| Nivel | Descriptor |
|---|---|
| Excelente | {name} excelente. |
| Bueno | {name} bueno. |
| Aceptable | {name} aceptable. |
| Deficiente | {name} deficiente. |
"""


def small(first="3,00 | 2,00 | 1,00 | 0", name2="Dos"):
    """Una rúbrica mínima de dos criterios."""
    return (TABLE.format(a=first)
            + SECTION.format(n=1, name="Uno", peso="3,0")
            + SECTION.format(n=2, name=name2, peso="2,0"))
