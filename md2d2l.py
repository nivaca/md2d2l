#!/usr/bin/env python3
"""md2d2l.py: convierte una rúbrica escrita en Markdown en un paquete de
importación de rúbricas para Brightspace (D2L): imsmanifest.xml + rubrics_d2l.xml.
También valida rúbricas, tanto el Markdown como un XML o ZIP ya exportado.

Requiere Python 3.14 o posterior; solo usa la biblioteca estándar.

Uso:
    python3 -I md2d2l.py RUBRICA.md -n "Ponencia (versión final)" -o salida/
    python3 -I md2d2l.py RUBRICA.md -n "..." -o salida/ -t rubrics_d2l.xml
    python3 -I md2d2l.py RUBRICA.md --validar
    python3 -I md2d2l.py --validar-xml rubrics_d2l.xml      (o un ZIP de exportación)

Formato del Markdown (el de `rubrica-ponencia-corregida`):

  1. Una tabla de escala y pesos, con la cabecera
         | # | Criterio | Peso | Exc. | Bue. | Ace. | Def. |
     y una fila por criterio. De cada celda se toma el primer número
     (coma o punto decimal). Los valores de Exc., Bue., Ace. y Def. son los
     que se importan, de modo que el redondeo lo decides tú en el Markdown.
     Las filas sin número en la primera columna (por ejemplo, la de total)
     se ignoran.

  2. Una sección por criterio, en el mismo orden que la tabla:
         ### Criterio 1 — Nombre del criterio (1,25)
         | Nivel | Descriptor |
         |---|---|
         | Excelente | ... |
         | Bueno | ... |
         | Aceptable | ... |
         | Deficiente | ... |
     El peso entre paréntesis al final del título no forma parte del nombre.

Opciones:
  -t / --template     rubrics_d2l.xml exportado de Brightspace. De él se copian
                      los atributos de <rubric> y los niveles globales (overall
                      levels). Sin plantilla se usan los valores observados en
                      la exportación de UN_202620_MLIT_MCLA_001.
  --validar           comprueba el Markdown y muestra un resumen; no escribe nada.
  --validar-xml RUTA  comprueba un rubrics_d2l.xml (o un ZIP que lo contenga).
  --sin-tercios       no avisa cuando los valores se apartan de la escalera por
                      tercios del peso (100 %, 67 %, 33 %, 0 %).
  --total             suma esperada de los valores de "Excelente" (por defecto 5,0).

La validación distingue errores (impiden generar el paquete) de avisos (se
muestran, pero no impiden nada). Código de salida: 0 si no hay errores, 1 si
los hay.
  Errores: estructura, nombres, suma distinta del total, valores que suben de
           nivel a nivel, descriptores vacíos.
  Avisos:  peso distinto del valor de Excelente, Deficiente distinto de 0, dos
           niveles consecutivos con el mismo valor, valores fuera de la escalera
           por tercios, descriptores repetidos entre celdas, niveles globales
           inalcanzables (solo en XML).

Cada ejecución que genera un paquete crea un resource_code nuevo, para que la
rúbrica importada no se confunda con otra existente.
"""
import argparse, pathlib, re, sys, unicodedata, uuid, zipfile
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape, quoteattr

# Python 3.14 or later is required (only the standard library is used).
if sys.version_info < (3, 14):
    sys.exit("error: md2d2l.py necesita Python 3.14 o posterior")

__version__ = "1.0"

NUM = re.compile(r"\d+(?:[.,]\d+)?")
TOL = 0.011  # tolerancia de redondeo a dos decimales

DEFAULT_ATTRS = {
    "id": "1", "type": "1", "scoring_method": "3",
    "display_levels_in_des_order": "True", "state": "0", "visibility": "0",
    "uses_overall_score": "True", "has_manual_alignment": "False",
    "score_visible_to_assessed_users": "True", "enabled_feedback_copy": "False",
    "usage_restrictions": "Competency,ePortfolio",
}
DEFAULT_OVERALL = [("Nivel 1", 4, "0.000000000"), ("Nivel 2", 3, "5.000000000"),
                   ("Nivel 3", 2, "8.000000000"), ("Nivel 4", 1, "11.000000000")]

MANIFEST = """﻿<?xml version="1.0" encoding="UTF-8"?>
<manifest identifier="{ident}" xmlns:d2l_2p0="http://desire2learn.com/xsd/d2lcp_v2p0" xmlns:scorm_1p2="http://www.adlnet.org/xsd/adlcp_rootv1p2" xmlns:imsmd="http://www.imsglobal.org/xsd/imsmd_rootv1p2p1" xmlns="http://www.imsglobal.org/xsd/imscp_v1p1">
    <metadata>
        <imsmd:lom>
            <imsmd:general>
                <imsmd:title>
                    <imsmd:langstring xml:lang="es-CO">{title}</imsmd:langstring>
                </imsmd:title>
                <imsmd:language>es-CO</imsmd:language>
            </imsmd:general>
        </imsmd:lom>
    </metadata>
    <resources>
        <resource identifier="res_rubrics" type="webcontent" d2l_2p0:material_type="d2lrubrics" d2l_2p0:link_target="" href="rubrics_d2l.xml" title="" />
    </resources>
</manifest>"""


def die(msg):
    sys.exit(f"error: {msg}")


def num(cell):
    m = NUM.search(cell)
    if not m:
        die(f"celda sin número: {cell!r}")
    return float(m.group().replace(",", "."))


def clean(text):
    text = re.sub(r"\*\*(.+?)\*\*|\*(.+?)\*", lambda m: m.group(1) or m.group(2), text)
    text = text.replace("`", "")
    return re.sub(r"\s+", " ", text).strip()


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def fmt(x):
    return f"{x:.2f}".replace(".", ",")


# --------------------------------------------------------------------- Markdown

def parse(md):
    """Devuelve (niveles, [(nombre, valores, descriptores, peso), ...])."""
    lines = md.splitlines()
    values = []
    in_table = False
    for ln in lines:
        if re.match(r"\|\s*#\s*\|\s*Criterio", ln):
            in_table = True
            continue
        if in_table:
            if not ln.strip().startswith("|"):
                break
            c = cells(ln)
            if set(ln.strip()) <= set("|-: "):
                continue
            if not c[0].isdigit():
                continue
            if len(c) < 7:
                die(f"fila de la tabla de pesos con menos de 7 columnas: {ln!r}")
            values.append((clean(c[1]), [num(x) for x in c[3:7]], num(c[2])))
    if not values:
        die("no encontré la tabla de pesos (cabecera '| # | Criterio | Peso | ...')")
    crit = []
    cur = None
    for ln in lines:
        m = re.match(r"###\s+Criterio\s+(\d+)\s+[—-]\s+(.+)$", ln)
        if m:
            name = re.sub(r"\s*\(\d+(?:[.,]\d+)?\)\s*$", "", m.group(2)).strip()
            cur = {"n": int(m.group(1)), "name": clean(name), "rows": []}
            crit.append(cur)
            continue
        if cur is not None and ln.strip().startswith("|"):
            c = cells(ln)
            if len(c) == 2 and c[0] not in ("Nivel",) and not set(c[0]) <= set("-: "):
                cur["rows"].append((clean(c[0]), clean(c[1])))
        elif cur is not None and ln.startswith("## "):
            cur = None
    if len(crit) != len(values):
        die(f"la tabla tiene {len(values)} criterios y hay {len(crit)} secciones de descriptores")
    for (vname, *_), c in zip(values, crit):
        if vname != c["name"]:
            die(f"el nombre no coincide entre la tabla ({vname!r}) y la sección ({c['name']!r})")
        if len(c["rows"]) != 4:
            die(f"el criterio {c['n']} tiene {len(c['rows'])} descriptores, no 4")
    levels = [r[0] for r in crit[0]["rows"]]
    for c in crit:
        if [r[0] for r in c["rows"]] != levels:
            die(f"los niveles del criterio {c['n']} no coinciden con los del criterio 1")
    return levels, [(c["name"], v[1], [r[1] for r in c["rows"]], v[2]) for c, v in zip(crit, values)]


# ------------------------------------------------------------------ validación

def norm_text(s):
    s = unicodedata.normalize("NFKC", s)          # ligaduras como ﬁ -> fi
    s = re.sub(r"<[^>]+>", " ", s)                # leftover HTML tags
    return re.sub(r"\s+", " ", s).strip().lower()


def check(levels, criteria, total, thirds=True):
    """Devuelve (errores, avisos)."""
    errors, warns = [], []
    s = sum(c[1][0] for c in criteria)
    if abs(s - total) > 1e-9:
        errors.append(f"los valores de '{levels[0]}' suman {fmt(s)}, no {fmt(total)}")
    seen = {}
    for i, (name, vals, descs, peso) in enumerate(criteria, 1):
        tag = f"criterio {i} ({name})"
        if len(vals) != len(levels) or len(descs) != len(levels):
            errors.append(f"{tag}: no tiene un valor y un descriptor por nivel")
            continue
        if vals != sorted(vals, reverse=True):
            errors.append(f"{tag}: los valores no bajan de nivel en nivel: {', '.join(fmt(v) for v in vals)}")
        else:
            for a, b, la, lb in zip(vals, vals[1:], levels, levels[1:]):
                if a == b:
                    warns.append(f"{tag}: '{la}' y '{lb}' valen lo mismo ({fmt(a)})")
        for lv, d in zip(levels, descs):
            if not d.strip():
                errors.append(f"{tag}: descriptor vacío en '{lv}'")
            else:
                seen.setdefault(norm_text(d), []).append(f"criterio {i}, {lv}")
        if abs(vals[0] - peso) > 1e-9:
            warns.append(f"{tag}: el peso ({fmt(peso)}) no es el valor de '{levels[0]}' ({fmt(vals[0])})")
        if vals[-1] != 0:
            warns.append(f"{tag}: '{levels[-1]}' vale {fmt(vals[-1])}, no 0")
        if thirds and len(vals) == 4:
            exp = [peso, round(peso * 2 / 3, 2), round(peso / 3, 2), 0.0]
            for lv, v, e in list(zip(levels, vals, exp))[:-1]:  # el último nivel ya lo cubre el aviso de "no 0"
                if abs(v - e) > TOL:
                    warns.append(f"{tag}: '{lv}' vale {fmt(v)}; la escalera por tercios daría {fmt(e)}")
    for where in seen.values():
        if len(where) > 1:
            warns.append("descriptor repetido en: " + "; ".join(where))
    return errors, warns


def report(levels, criteria, errors, warns):
    w = max(len(c[0]) for c in criteria)
    print(f"{'Criterio':<{w}}  " + "  ".join(f"{lv[:10]:>10}" for lv in levels))
    for name, vals, _, _ in criteria:
        print(f"{name:<{w}}  " + "  ".join(f"{fmt(v):>10}" for v in vals))
    print(f"{'Total posible':<{w}}  " + "  ".join(f"{fmt(sum(c[1][i] for c in criteria)):>10}" for i in range(len(levels))))
    for e in errors:
        print(f"ERROR: {e}")
    for x in warns:
        print(f"aviso: {x}")
    print(f"{len(criteria)} criterios; errores: {len(errors)}; avisos: {len(warns)}")


def load_xml_rubrics(path):
    p = pathlib.Path(path)
    if not p.is_file():
        die(f"no encuentro el archivo: {p}")
    if zipfile.is_zipfile(p):
        with zipfile.ZipFile(p) as z:
            names = [n for n in z.namelist() if n.endswith("rubrics_d2l.xml")]
            if not names:
                die(f"el ZIP no contiene rubrics_d2l.xml: {p}")
            data = z.read(names[0]).decode("utf-8-sig")
    else:
        data = p.read_text(encoding="utf-8-sig")
    try:
        root = ET.fromstring(data)
    except ET.ParseError as e:
        die(f"el XML no está bien formado: {e}")
    out = []
    for r in root.iter("rubric"):
        lv_el = sorted(r.iter("level"), key=lambda x: int(x.get("sort_order", "0")))
        levels = [x.get("name") for x in lv_el]
        order = {x.get("level_id"): i for i, x in enumerate(lv_el)}
        crit = []
        for c in r.iter("criterion"):
            vals = [None] * len(levels)
            descs = [""] * len(levels)
            for cell in c.iter("cell"):
                i = order.get(cell.get("level_id"))
                if i is None:
                    die(f"celda con level_id desconocido en {c.get('name')!r}")
                vals[i] = float(cell.get("cell_value"))
                t = cell.find("description/text")
                descs[i] = (t.text or "") if t is not None else ""
            if None in vals:
                die(f"el criterio {c.get('name')!r} no tiene una celda por nivel")
            crit.append((re.sub(r"\s+", " ", c.get("name", "")).strip(), vals, descs, vals[0]))
        ov = [float(o.get("range_start_value")) for o in r.iter("overall_level")]
        out.append((r.get("name"), levels, crit, ov))
    if not out:
        die("no hay ninguna <rubric> en el XML")
    return out


def validate_xml(path, total, thirds):
    bad = False
    for name, levels, crit, ov in load_xml_rubrics(path):
        print(f"Rúbrica: {name}")
        s = sum(c[1][0] for c in crit)
        errors, warns = check(levels, crit, s, thirds)  # total = actual sum; a wrong total is reported below
        if abs(s - total) > 1e-9:
            warns.insert(0, f"los valores de '{levels[0]}' suman {fmt(s)}, no {fmt(total)}")
        if ov and max(ov) > s + 1e-9:
            warns.append(f"niveles globales inalcanzables: empiezan en {', '.join(fmt(x) for x in sorted(ov))} y el máximo es {fmt(s)}")
        report(levels, crit, errors, warns)
        print()
        bad = bad or bool(errors)
    return 1 if bad else 0


# ---------------------------------------------------------- package generation

def template_parts(path):
    root = ET.parse(path).getroot().find("rubric")
    attrs = dict(root.attrib)
    overall = ET.tostring(root.find("overall_level_set"), encoding="unicode")
    return attrs, overall


def default_overall():
    s = "<overall_level_set><overall_levels>"
    for name, order, start in DEFAULT_OVERALL:
        s += (f'<overall_level name="{name}" sort_order="{order}" range_start_value="{start}">'
              '<description text_type="text"><text /></description>'
              '<feedback text_type="text"><text /></feedback></overall_level>')
    return s + "</overall_levels></overall_level_set>"


def build(levels, criteria, name, attrs, overall):
    attrs = dict(attrs)
    attrs["name"] = name
    attrs["resource_code"] = f"{str(uuid.uuid4()).upper()}-{uuid.uuid4().int % 9000000 + 1000000}"
    ids = [9100001 + i for i in range(len(levels))]
    p = ['<rubrics schemaversion="v2011">',
         "<rubric " + " ".join(f"{k}={quoteattr(v)}" for k, v in attrs.items()) + ">",
         '<description text_type="text"><text /></description>',
         '<criteria_groups><criteria_group name="Criterios" sort_order="1"><level_set><levels>']
    for i, (n, lid) in enumerate(zip(levels, ids), 1):
        p.append(f"<level name={quoteattr(n)} sort_order=\"{i}\" level_id=\"{lid}\" />")
    p.append("</levels></level_set><criteria>")
    for ci, (cname, vals, descs, _) in enumerate(criteria, 1):
        p.append(f"<criterion name={quoteattr(cname)} sort_order=\"{ci}\"><cells>")
        for lid, v, d in zip(ids, vals, descs):
            p.append(f'<cell level_id="{lid}" cell_value="{v:.9f}">'
                     f'<description text_type="text/html"><text>{escape(f"<p>{escape(d)}</p>")}</text></description>'
                     '<feedback text_type="text"><text /></feedback></cell>')
        p.append("</cells></criterion>")
    p.append("</criteria></criteria_group></criteria_groups>")
    p.append(overall)
    p.append("</rubric></rubrics>")
    return "﻿<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n" + "".join(p)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("md", type=pathlib.Path, nargs="?")
    ap.add_argument("--version", action="version", version=f"md2d2l {__version__}")
    ap.add_argument("-n", "--name", help="nombre de la rúbrica en Brightspace")
    ap.add_argument("-o", "--out", type=pathlib.Path)
    ap.add_argument("-t", "--template", type=pathlib.Path)
    ap.add_argument("--validar", action="store_true", help="valida el Markdown sin escribir archivos")
    ap.add_argument("--validar-xml", metavar="RUTA", help="valida un rubrics_d2l.xml o un ZIP que lo contenga")
    ap.add_argument("--sin-tercios", action="store_true")
    ap.add_argument("--total", type=float, default=5.0)
    ap.add_argument("--course", default="EL RELATO MARCO EN LA LITERATURA MEDIEVAL-UNIFICADO (MCLA4022_1-MLIT4564_1)")
    ap.add_argument("--zip-name", default="Rubrica_D2L.zip")
    a = ap.parse_args()
    thirds = not a.sin_tercios

    if a.validar_xml:
        sys.exit(validate_xml(a.validar_xml, a.total, thirds))

    if a.md is None:
        die("falta el archivo Markdown (o usa --validar-xml RUTA)")
    if not a.md.is_file():
        die(f"no encuentro el archivo Markdown: {a.md}")
    levels, criteria = parse(a.md.read_text(encoding="utf-8"))
    errors, warns = check(levels, criteria, a.total, thirds)

    if a.validar:
        report(levels, criteria, errors, warns)
        print("No se escribió ningún archivo.")
        sys.exit(1 if errors else 0)

    if not a.name or not a.out:
        die("para generar el paquete hacen falta -n NOMBRE y -o CARPETA (o usa --validar)")
    if a.template and not a.template.is_file():
        die(f"no encuentro la plantilla: {a.template} (se busca desde la carpeta actual: {pathlib.Path.cwd()}). "
            "Extráela del ZIP de exportación o quita la opción -t")
    if errors:
        report(levels, criteria, errors, warns)
        die("la rúbrica tiene errores; no se generó el paquete")
    for x in warns:
        print(f"aviso: {x}")

    attrs, overall = template_parts(a.template) if a.template else (DEFAULT_ATTRS, default_overall())
    xml = build(levels, criteria, a.name, attrs, overall)
    ET.fromstring(xml.lstrip("﻿").encode("utf-8"))  # well-formedness check

    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "rubrics_d2l.xml").write_text(xml, encoding="utf-8")
    manifest = MANIFEST.format(ident="D2L_RUBRIC_IMPORT", title=escape(a.course))
    (a.out / "imsmanifest.xml").write_text(manifest, encoding="utf-8")
    with zipfile.ZipFile(a.out / a.zip_name, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(a.out / "imsmanifest.xml", "imsmanifest.xml")
        z.write(a.out / "rubrics_d2l.xml", "rubrics_d2l.xml")
    total = sum(c[1][0] for c in criteria)
    print(f"{len(criteria)} criterios, total {total:.2f}, niveles {levels}")
    print(f"escrito: {a.out / a.zip_name}")


if __name__ == "__main__":
    main()
