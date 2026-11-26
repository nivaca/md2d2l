"""Pruebas de la generación del paquete, por la línea de órdenes."""
import pathlib, subprocess, sys, tempfile, unittest, zipfile
import xml.etree.ElementTree as ET
from helpers import EXAMPLE, EXPORT, ROOT, load, small

m = load()
SCRIPT = ROOT / "md2d2l.py"


def run(*args):
    return subprocess.run([sys.executable, "-I", str(SCRIPT), *map(str, args)],
                          capture_output=True, text=True)


class Build(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = pathlib.Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_package(self):
        r = run(EXAMPLE, "-n", "Prueba <&> final", "-o", self.out, "-t", EXPORT, "--zip-name", "r.zip")
        self.assertEqual(r.returncode, 0, r.stderr)
        with zipfile.ZipFile(self.out / "r.zip") as z:
            self.assertEqual(sorted(z.namelist()), ["imsmanifest.xml", "rubrics_d2l.xml"])
            root = ET.fromstring(z.read("rubrics_d2l.xml").decode("utf-8-sig"))
        rub = root.find("rubric")
        self.assertEqual(rub.get("name"), "Prueba <&> final")
        self.assertEqual(len(rub.findall(".//criterion")), 7)
        # overall levels come from the template
        self.assertEqual(len(rub.findall(".//overall_level")), 4)
        # the package validates cleanly
        v = run("--validar-xml", self.out / "r.zip")
        self.assertEqual(v.returncode, 0, v.stdout)
        self.assertIn("errores: 0", v.stdout)

    def test_resource_code_changes(self):
        codes = set()
        for _ in range(2):
            self.assertEqual(run(EXAMPLE, "-n", "X", "-o", self.out).returncode, 0)
            xml = (self.out / "rubrics_d2l.xml").read_text(encoding="utf-8-sig")
            codes.add(ET.fromstring(xml).find("rubric").get("resource_code"))
        self.assertEqual(len(codes), 2)

    def test_errors_stop(self):
        md = self.out / "mala.md"
        md.write_text(small("2,50 | 1,67 | 0,83 | 0"), encoding="utf-8")
        r = run(md, "-n", "X", "-o", self.out / "sal")
        self.assertEqual(r.returncode, 1)
        self.assertFalse((self.out / "sal").exists())

    def test_validar_writes_nothing(self):
        r = run(EXAMPLE, "--validar")
        self.assertEqual(r.returncode, 0)
        self.assertIn("No se escribió ningún archivo", r.stdout)

    def test_missing_options(self):
        r = run(EXAMPLE)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("-n NOMBRE", r.stderr)


if __name__ == "__main__":
    unittest.main()
