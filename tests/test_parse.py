"""Pruebas de la lectura del Markdown."""
import unittest
from helpers import EXAMPLE, load, small

m = load()


class Parse(unittest.TestCase):
    def test_example(self):
        levels, crit = m.parse(EXAMPLE.read_text(encoding="utf-8"))
        self.assertEqual(levels, ["Excelente", "Bueno", "Aceptable", "Deficiente"])
        self.assertEqual(len(crit), 7)
        self.assertEqual(crit[0][0], "Tesis propia, reformulada y sostenida")
        self.assertEqual(crit[0][1], [1.25, 0.83, 0.42, 0.0])
        # the weight in parentheses is not part of the name
        self.assertEqual(crit[5][0], "Aparato crítico y citación (MLA)")

    def test_total_row_ignored(self):
        _, crit = m.parse(small())
        self.assertEqual([c[0] for c in crit], ["Uno", "Dos"])

    def test_markup_removed(self):
        md = small().replace("Uno excelente.", "**Uno** *excelente* `x`.")
        _, crit = m.parse(md)
        self.assertEqual(crit[0][2][0], "Uno excelente x.")

    def test_name_mismatch(self):
        with self.assertRaises(SystemExit) as cm:
            m.parse(small(name2="Otro"))
        self.assertIn("no coincide", str(cm.exception.code))

    def test_missing_table(self):
        with self.assertRaises(SystemExit) as cm:
            m.parse("### Criterio 1 — Uno (1)\n")
        self.assertIn("tabla de pesos", str(cm.exception.code))

    def test_missing_descriptor(self):
        md = small().replace("| Deficiente | Dos deficiente. |\n", "")
        with self.assertRaises(SystemExit) as cm:
            m.parse(md)
        self.assertIn("3 descriptores", str(cm.exception.code))


if __name__ == "__main__":
    unittest.main()
