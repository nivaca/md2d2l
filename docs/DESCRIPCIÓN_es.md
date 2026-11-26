# md2d2l 1.0: descripción

## Análisis

md2d2l convierte una rúbrica escrita en Markdown en un paquete que Brightspace (D2L), la plataforma de cursos de la Universidad de los Andes, puede importar como rúbrica: un ZIP con dos archivos, `imsmanifest.xml` y `rubrics_d2l.xml`, que no toca nada más del curso. También valida rúbricas, tanto el Markdown como un XML o un ZIP exportado de Brightspace.

Fue desarrollado el 26 de noviembre de 2026 para la rúbrica de la versión final de las ponencias del seminario *El relato marco en la literatura medieval*. La rúbrica ya existía como documento Markdown, corregido después de calificar la primera versión, y pasarla a mano al editor de rúbricas de Brightspace, celda por celda, era lento y se prestaba a errores.

De ahí salieron los requisitos. El programa debía leer el Markdown tal como estaba, sin exigir un formato nuevo; importar los valores escritos en la tabla, no unos calculados, para que el redondeo lo decida quien escribe la rúbrica; producir un XML del mismo esquema que el que exporta el curso; y detenerse ante cualquier incoherencia antes de que llegue a Brightspace. La exportación del curso mostró, además, que la rúbrica de la primera versión tenía errores que el editor no deja ver sin leer cada celda (dos valores desproporcionados, un 0,05 donde iba 0,08, un descriptor repetido). Así que también hacía falta revisar rúbricas ya publicadas.

## Diseño

Es un solo archivo, `md2d2l.py`, dividido en tres partes. La lectura del Markdown (`parse`) busca la tabla de pesos, cuya cabecera empieza por `| # | Criterio |`, y luego una sección `### Criterio N — Nombre (peso)` por criterio, con su tabla de descriptores; devuelve los nombres de los niveles y, por criterio, su nombre, sus cuatro valores, sus cuatro descriptores y su peso. La validación (`check`) recibe esos datos, vengan del Markdown o de un XML (`load_xml_rubrics`), y devuelve dos listas: errores y avisos. La generación (`build`) escribe el XML y el manifiesto.

La decisión principal fue separar errores de avisos. Los errores (estructura, suma distinta del total, valores que suben de nivel a nivel, descriptores vacíos) impiden generar el paquete y dan código de salida 1. Los avisos (peso distinto del valor de "Excelente", "Deficiente" distinto de 0, dos niveles iguales, valores fuera de la escalera por tercios, descriptores repetidos, niveles globales inalcanzables) se muestran y nada más, porque una rúbrica puede tener buenas razones para apartarse de la norma.

La otra decisión fue tomar del propio curso lo que Brightspace espera. Con la opción `-t`, los atributos de la rúbrica y sus niveles globales se copian de un `rubrics_d2l.xml` exportado; sin ella, se usan los valores observados en la exportación del seminario. Cada ejecución crea un `resource_code` nuevo, para que la importación no se confunda con una rúbrica existente.

## Implementación

Está escrito en Python 3.14 o superior, solo con la biblioteca estándar (`argparse`, `re`, `xml.etree`, `zipfile`, `uuid`). Son 6 archivos, unas 630 líneas, de las que `md2d2l.py` tiene unas 390. La interfaz, los mensajes y las opciones (`--validar`, `--validar-xml`, `--sin-tercios`) están en español.

### Lectura de las tablas

Cada celda se lee por posición y se toma el primer número que contenga, con coma o punto decimal, de modo que `**5,0**` o `1,25 pts` sirven igual. Las filas cuya primera celda no es un número, como la del total, se descartan. El peso entre paréntesis al final del título de cada sección se quita del nombre, y el nombre debe coincidir letra por letra con el de la tabla. Negritas, cursivas y acentos graves se eliminan de los descriptores.

### Comparación de descriptores

Para encontrar descriptores repetidos, los textos se normalizan con NFKC, se les quitan las etiquetas HTML y se pasan a minúsculas. Hizo falta porque la exportación del curso traía la ligadura «ﬁ» donde el Markdown tenía «fi», y saltos `<br>` en medio de las frases.

### El XML

El XML se arma como texto, con los valores escapados (`quoteattr`, `escape`), porque el descriptor va dentro de `<text>` como HTML escapado, igual que en la exportación. Antes de escribirlo se vuelve a leer con `xml.etree`, y si no está bien formado el programa se detiene. Los archivos llevan la marca de orden de bytes al comienzo, como los que exporta Brightspace.

## Validación

Hay 18 pruebas automáticas, en tres archivos de `tests/`, que `tools/test.py` corre en paralelo, cada archivo en un proceso propio. Seis prueban la lectura del Markdown: la rúbrica de ejemplo, la fila del total, la limpieza del formato y los errores por nombre distinto, tabla ausente y descriptor que falta. Siete prueban la validación: el ejemplo no tiene errores ni avisos, la suma equivocada y los valores que suben son errores, los niveles iguales, el "Deficiente" mayor que 0 y los valores fuera de la escalera son avisos, y en la exportación del curso aparecen los errores conocidos. Cinco corren el programa como lo haría un usuario: generan un paquete con plantilla y lo leen de vuelta, lo validan, comprueban que cada ejecución tenga un `resource_code` nuevo, que una rúbrica con errores no produzca paquete y que `--validar` no escriba nada.

Aparte de las pruebas, la estructura del paquete se comparó con la de la exportación real del curso, y la exportación se revisó con `--validar-xml`, que encontró sus errores conocidos. La importación del paquete en Brightspace todavía no se ha probado.

## Plataforma

Solo se ha usado en Linux, pero no depende del sistema: debería funcionar donde haya Python 3.14 o superior, también en macOS y Windows. No necesita ningún paquete adicional ni conexión a internet; el paquete generado se sube a Brightspace a mano, desde el navegador. Para importarlo hace falta un curso de Brightspace en el que se tenga permiso de importar componentes.

## Ambiente

Fue desarrollado en Fedora Linux, con Python 3.15, en noviembre de 2026. El código está en <https://github.com/nivaca/md2d2l> y en <https://codeberg.org/nivaca/md2d2l>, bajo la GNU General Public License, versión 3 o posterior; el autor es Nicolas Vaughan (<nicolasvaughan@proton.me>).

No requiere instalación: basta con clonar el repositorio, o con guardar `md2d2l.py` en cualquier carpeta, y correrlo con `python3 -I md2d2l.py RUBRICA.md --validar` o `python3 -I md2d2l.py RUBRICA.md -n NOMBRE -o CARPETA -t plantilla/rubrics_d2l.xml`. El programa no guarda configuración; todo se le indica en la línea de órdenes. Las instrucciones completas están en `md2d2l-instrucciones.org` (en español) y en `md2d2l-instructions.org` (en inglés). Las exportaciones del curso y los paquetes generados se dejan fuera del repositorio, porque las exportaciones llevan también los trabajos de los estudiantes.
