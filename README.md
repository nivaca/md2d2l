md2d2l
======

`md2d2l.py` turns a rubric written in Markdown into a package that
Brightspace (D2L) can import as a rubric: a ZIP with `imsmanifest.xml` and
`rubrics_d2l.xml`, and nothing else. It also checks rubrics, both the
Markdown and an XML or ZIP exported from Brightspace, for the usual faults:
weights that do not add up, values that go up from one level to the next,
empty or repeated descriptors, values off the ladder of thirds.

The program's messages and options are in Spanish, as are the words it
expects in the Markdown (`Criterio`, `Nivel`).

Requirements
------------

Python 3.14 or later, and nothing else: the script uses only the standard
library, and needs no internet connection.

Use
---

```fish
python3 -I md2d2l.py rubrica-ejemplo.md --validar
python3 -I md2d2l.py rubrica-ejemplo.md -n "Ponencia (versión final)" -o salida -t plantilla/rubrics_d2l.xml
python3 -I md2d2l.py --validar-xml salida/Rubrica_D2L.zip
```

The full instructions (the format of the Markdown, the options, the checks,
how to import the package) are in
[md2d2l-instructions.org](md2d2l-instructions.org), in English, and in
[md2d2l-instrucciones.org](md2d2l-instrucciones.org), in Spanish.
[rubrica-ejemplo.md](rubrica-ejemplo.md) is a complete example.

Tests
-----

```fish
python3 tools/test.py
```

Author and license
------------------

Nicolas Vaughan (<nicolasvaughan@proton.me>), 2026.

md2d2l is free software, under the GNU General Public License, version 3 or
later (GPL-3.0-or-later). See [LICENSE](LICENSE).
