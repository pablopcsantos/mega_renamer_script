# MEGA Renamer

*Otros idiomas: [Português](README.md) · [English](README-en.md)*

---

[Script de Python](mega_renamer.py) para renombrar archivos por lotes en MEGA. Permite añadir o quitar prefijos y sufijos, sustituir texto y eliminar caracteres por posición. En los archivos, estas operaciones conservan la última extensión.

## Primeros pasos

Instala [Python 3](https://www.python.org/downloads/) y [MEGAcmd](https://mega.io/cmd). Los comandos `mega-*` deben estar en el PATH. En MEGAcmdShell, ejecuta `login tu@ejemplo.com` e introduce la contraseña cuando se te solicite. Abre una terminal en la carpeta que contiene el script. En Linux y macOS, usa `python3` si es necesario.

```sh
python mega_renamer.py /Fotos --count -r
python mega_renamer.py /Fotos --add-prefix IMG_ --ext .jpg --dry-run
```

El primer comando cuenta los archivos de la carpeta remota y sus subcarpetas. El segundo simula la adición de un prefijo a los archivos JPG de la carpeta indicada. Revisa la lista antes de quitar `--dry-run` y confirmar los cambios de nombre.

Para evitar duplicar identificadores en lotes mixtos, usa `--exclude-prefix` y/o `--exclude-suffix`. Puedes repetir cada opción para varios valores. Se omite **todo el archivo** si su nombre **original** (sin extensión) comienza o termina con **cualquiera** de los textos indicados. La comparación distingue mayúsculas y minúsculas, salvo que uses `--ignore-case`.

```sh
python mega_renamer.py /Fotos --add-prefix nuevo_ --exclude-prefix IMG_ --exclude-prefix antiguo_ --dry-run
python mega_renamer.py /Fotos --add-suffix _2026 --exclude-suffix _2025 --exclude-suffix _final --dry-run
```

`--add-prefix` y `--add-suffix` ya evitan repetir **su propio** marcador; los nuevos filtros protegen nombres con **otros** marcadores. Las exclusiones también se aplican al recuento filtrado con `--count`.

Usa `--recursive` para recorrer las subcarpetas y `--include-folders` para renombrar también las carpetas. Por defecto, el script omite los elementos cuyo nombre provocaría un conflicto. Con `--on-conflict number`, añade el primer número disponible. Consulta todas las opciones con `python mega_renamer.py --help`.

## Tutorial

Descarga el archivo HTML en el idioma que prefieras y ábrelo en el navegador. El índice, el selector de tema y los botones para copiar comandos funcionan directamente en el archivo.

[Português](tutorial_mega_renamer.html) · [Español](tutorial_mega_renamer-es.html) · [English](tutorial_mega_renamer-en.html)

## 👤 Autoría y desarrollo

Pablo Phillipe Cândido dos Santos desarrolló este utilitario de línea de comandos de forma independiente para organizar archivos en MEGA. Permite simular y aplicar cambios de nombre por lotes mediante MEGAcmd.

Las herramientas de inteligencia artificial generativa sirvieron de apoyo durante el desarrollo. El autor es responsable de la concepción, la implementación, la integración y la verificación del proyecto.

[Currículo Lattes](http://lattes.cnpq.br/9500873674712528)
