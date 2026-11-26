How md2d2l was made
===================

md2d2l is a small command-line program that converts a rubric written in
Markdown into a package that Brightspace (D2L), the learning platform of
the Universidad de los Andes, can import. Nicolas Vaughan made it on 26
November 2026, for the rubric of the final version of the papers in his
seminar *El relato marco en la literatura medieval*. The rubric already
existed as a Markdown document, corrected after the first version of the
papers had been graded, and copying it by hand into the rubric editor of
Brightspace, cell by cell, was slow and invited errors. Here I explain how
it was made, in four stages.

md2d2l is free software, under the GNU General Public License, version 3
or later. It uses no library outside Python's standard library, which is
under the Python Software Foundation License.

Nicolas Vaughan is Associate Professor of Literature at the School of Arts
and Humanities of the Universidad de los Andes, Bogotá, Colombia.

1. A first version
------------------

Brightspace has no documented format for importing a single rubric, but it
exports and imports whole course components as IMS content packages. So
the starting point was an export of the course itself: a ZIP whose
`imsmanifest.xml` names a resource of type `d2lrubrics`, and whose
`rubrics_d2l.xml` holds the rubric of the first version of the papers.
The program copies that structure. It writes a manifest with only that
resource, and a `rubrics_d2l.xml` with one rubric, one group of criteria,
the four levels and one cell for each criterion and level, with its value
and its descriptor as HTML.

The Markdown was read as it was, without asking for a new format: a table
of weights with a column for each level, and then a section `### Criterio
N — Name (weight)` with a table of descriptors for each criterion. The
values imported are those of the level columns, not values computed from
the weight, so that the rounding stays in the hands of whoever writes the
rubric. The program stops when the names in the table and in the sections
differ, when a criterion does not have four descriptors, or when the levels
change from one criterion to another.

Two details came from the export. The attributes of the rubric and its
overall levels can be copied from an exported `rubrics_d2l.xml`, given as
template, so that the XML is the one that instance already accepts; without
a template, the values of the course export are used. And each run makes a
new `resource_code`, so that the import is not taken for the rubric
already in the course.

2. Checking rubrics
-------------------

The export showed that the rubric of the first version, as it was in
Brightspace, had faults: two values of one criterion out of proportion, a
value of 0,05 where 0,08 was meant, and a cell that repeated the
descriptor of another criterion. None of them was visible in the editor
without reading every cell. So the program learned to check rubrics, both
the Markdown (`--validar`) and an XML or a ZIP (`--validar-xml`), and to
tell errors, which stop the package, from warnings, which are only shown.
Errors are a wrong total, values that go up from one level to the next and
empty descriptors; warnings are a weight that is not the value of the top
level, a bottom level that is not 0, two equal levels, values off the
ladder of thirds (100 %, 67 %, 33 %, 0 %) and repeated descriptors. The
comparison of descriptors ignores HTML tags and ligatures, because the
export had a "ﬁ" ligature where the Markdown had "fi". For XML there is
one more warning: the overall levels of the course start at 0, 5, 8 and 11
points, and with a total of 5 the last three can never be reached.

3. Documentation
----------------

The instructions were written first in Spanish, in an Org file: the format
of the Markdown, the options, the checks, how to get a template from a
course export without unpacking it whole (the export also carries the
students' papers), how to import the package, and the frequent errors.
Then came an English version of the same text, the README and these two
descriptions.

4. Publication
--------------

To publish it, the program was given a license (GPL-3.0-or-later), a
check that refuses Python versions older than 3.14, and a set of tests. The
course export is not in the repository, nor are the generated packages;
only the exported `rubrics_d2l.xml` of the first rubric is kept, as a test
fixture. The code is at <https://github.com/nivaca/md2d2l> and at
<https://codeberg.org/nivaca/md2d2l>.

Testing
-------

The program has 18 tests, in three files, run in parallel by
`tools/test.py`, one process per file. Six check the reading of the
Markdown: the example rubric, the total row that is ignored, the removal of
bold and italics, and the errors for a name that differs, a missing table
and a missing descriptor. Seven check the validation: the example has no
errors or warnings, a wrong total and rising values are errors, equal
levels, a bottom level above 0 and values off the ladder are warnings, and
the known faults of the course export are found. Five run the program as a
user would: they make a package with a template and read it back, check
that it validates, that each run has a new `resource_code`, that a rubric
with errors makes no package and that `--validar` writes nothing.

Besides, the structure of the package was compared with that of the
course export, and the course export was checked with `--validar-xml`, which
found its known faults. The import of the package into Brightspace has not
yet been tried. The program has 6 files of code and tests, around 630
lines, of which `md2d2l.py` has some 390.
