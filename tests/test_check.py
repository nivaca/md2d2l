"""Pruebas de la validación: errores y avisos."""
import unittest
from helpers import EXAMPLE, EXPORT, load, small

m = load()


def check(md, **kw):
    levels, crit = m.parse(md)
    return m.check(levels, crit, kw.get("total", 5.0), kw.get("thirds", True))


class Check(unittest.TestCase):
    def test_example_clean(self):
        self.assertEqual(check(EXAMPLE.read_text(encoding="utf-8")), ([], []))

    def test_wrong_total(self):
        errors, _ = check(small("2,50 | 1,67 | 0,83 | 0"))
        self.assertTrue(any("suman 4,50" in e for e in errors))

    def test_values_go_up(self):
        errors, _ = check(small("3,00 | 1,00 | 2,00 | 0"))
        self.assertTrue(any("no bajan" in e for e in errors))

    def test_warnings(self):
        _, warns = check(small("3,00 | 2,00 | 2,00 | 0,5"))
        text = "\n".join(warns)
        self.assertIn("valen lo mismo", text)
        self.assertIn("no 0", text)
        self.assertIn("escalera por tercios", text)

    def test_no_thirds(self):
        _, warns = check(small("3,00 | 2,50 | 1,00 | 0"), thirds=False)
        self.assertEqual(warns, [])

    def test_repeated_descriptor(self):
        md = small().replace("Dos bueno.", "Uno excelente.")
        _, warns = check(md)
        self.assertTrue(any("descriptor repetido" in w for w in warns))

    def test_export_known_problems(self):
        # the course export has known faults; they must come out as warnings
        (name, levels, crit, ov), = m.load_xml_rubrics(EXPORT)
        s = sum(c[1][0] for c in crit)
        errors, warns = m.check(levels, crit, s, True)
        self.assertEqual(errors, [])
        self.assertEqual(len(crit), 8)
        self.assertTrue(any("descriptor repetido" in w for w in warns))
        self.assertTrue(any("0,05" in w for w in warns))
        self.assertEqual(max(ov), 11.0)


if __name__ == "__main__":
    unittest.main()
