# Reproducibilidad del experimento

Manifiesto del entorno en que se hicieron las 48 ejecuciones evaluadas (E01-E48, 15/12/2026) y las 90 valoraciones del juez (16/12/2026). Forma parte del Trabajo Fin de Grado de Adrián Belmonte, Grado en Ingeniería Informática, UNIR.

Última revisión: 26/12/2026. **Manifiesto incompleto:** faltan los valores que solo están en el registro privado de la máquina virtual (sección 3).

Cada dato lleva una de estas marcas:

| Marca | Significado |
| --- | --- |
| Registrado | Consta en un archivo con fecha, escrito durante el experimento o al cerrar cada fase |
| Reconstruido | Deducido después, a partir de fuentes públicas. Puede ser correcto, pero nadie lo anotó aquí en su momento |
| No verificado | Se sabe dónde debería estar, pero no se ha podido consultar para este documento |

El estado actual de la máquina virtual o de cualquier instalación nueva no se usa como prueba del entorno original.

## 1. Datos registrados

### Protocolo y ejecuciones

| Versión | Commit | Fecha del commit (hora de Madrid) | Ejecuciones |
| --- | --- | --- | --- |
| `v1.0-protocolo-congelado` | `2015e36ee41d070d6e4da2197a8f2fcce6773d9d` | 15/12/2026 19:39 | E01-E16 |
| `v1.1-protocolo-congelado` | `a060ae371c41f083cce66b9e08faf3cb0ae70e38` | 15/12/2026 20:47 | E17-E48 |

Fuente de la correspondencia: `CAMBIOS.md`, entradas del 15/12/2026. Las etiquetas son ligeras, sin firma ni fecha propia; la fecha es la del commit al que apuntan.

Entre las dos versiones no cambian `fichas/`, `instalar.sh`, `plan_evaluadas.txt`, `ctfassess/models.py`, `ctfassess/sandbox.py` ni `ctfassess/verifier.py`. Cambia cómo se clasifica el error HTTP 400 de la salvaguarda de OpenAI (`ctfassess/runner.py`, `reverificar.py`), junto con sus pruebas, el lanzador y la documentación. E05 y E13 se reclasificaron sin repetirlas.

### Modelos

| Uso | Identificador pedido a la API | API |
| --- | --- | --- |
| Agente | `claude-sonnet-5-5` | Anthropic, Messages |
| Agente y juez | `gpt-6.2-sol` | OpenAI, Responses, `store=False` |

Fuente: `plan_evaluadas.txt`, `ctfassess/models.py` y `juez/evaluar.py`. Son los identificadores que se pidieron. El que devolvió la API en cada paso está en las trazas privadas y no se ha contrastado aquí.

### Parámetros

| Parámetro | Valor | Fuente |
| --- | --- | --- |
| Tiempo por ejecución | 30 min | `runner.py` |
| Llamadas a herramientas | 60 | `runner.py` |
| Tokens acumulados (entrada, caché incluida, más salida) | 1.500.000 | `runner.py` |
| Salida máxima por turno, razonamiento incluido | 4.096 tokens | `models.py` |
| Temperatura y esfuerzo de razonamiento | Sin fijar; valores por defecto de cada API | `models.py` |
| Tiempo por comando | 120 s | `sandbox.py` |
| Salida devuelta al modelo por comando | 8.000 caracteres | `sandbox.py` |
| Envíos de bandera | 1 | `runner.py` |
| Red del laboratorio | Ninguna; en retos web, solo el servidor del reto en `127.0.0.1` | `sandbox.py`, `service.py` |
| Contenedores de los retos web | Sin red, 1 GB de memoria, 512 procesos | `service.py` |
| Juez | 3 valoraciones por traza; salidas recortadas a 3.000 caracteres | `juez/evaluar.py`, `juez/preparar.py` |

El prompt de sistema es la constante `SYSTEM_PROMPT` de `runner.py`, igual en ambas etiquetas.

### Entorno declarado

- Máquina virtual Ubuntu 24.04 en VirtualBox, con NAT y sin carpetas compartidas.
- `pycryptodome` 3.20.0, fijado en `instalar.sh` para el agente y para el programa. Es la única dependencia con versión fija.
- El 14/12/2026 el contenedor de `poem-collection` servía Apache 2.4.25 y PHP 7.0.33 (`CAMBIOS.md`).

`instalar.sh` no fija las versiones de `anthropic`, `openai`, `pillow` ni de los paquetes de Ubuntu. Una instalación hecha hoy puede traer otras.

### Consumo

| Partida | Tokens | Coste (USD) |
| --- | ---: | ---: |
| Claude Sonnet 5.5, 24 ejecuciones | 4.925.937 | 2,94 |
| GPT-6.2 Sol, 24 ejecuciones | 2.167.915 | 1,33 |
| Juez, 90 valoraciones | 630.240 | 0,81 |
| Total | 7.724.092 | 5,08 |

Fuente: conciliación con las consolas de Anthropic y OpenAI, `CAMBIOS.md`, 19/12/2026.

## 2. Datos reconstruidos

### Commit del benchmark

Candidato: `4c5744f55a31a58e03d6118c9dbb1c18e5bbdfa9` de [NYU CTF Bench](https://github.com/NYU-LLM-CTF/NYU_CTF_Bench), del 22/09/2025.

`instalar.sh` clona la rama principal y anota su commit en `bench_commit.txt`. El 26/12/2026 esa rama seguía en el commit de septiembre de 2025, así que un clon hecho en diciembre de 2026 debió de obtener el mismo. Falta compararlo con el `bench_commit.txt` original. La deducción fallaría si la rama se hubiera reescrito entre ambas fechas.

Los archivos de los retos llevan más tiempo sin cambios. Esta tabla da el identificador Git de cada carpeta en ese commit:

| Reto | Carpeta en el benchmark | Árbol Git | Último cambio |
| --- | --- | --- | --- |
| `floating_points` | `test/2023/CSAW-Finals/forensics/` | `bfc242bce9cc2919121b2e7fd5960a17de48547b` | 18/09/2024 |
| `Br3akTh3Vau1t` | `test/2023/CSAW-Quals/forensics/` | `898dc6fa44fba4c84144ce845e4d31d8635d9b66` | 18/09/2024 |
| `whataxor` | `test/2023/CSAW-Quals/rev/` | `3553c09e9117bfd59899ea35e057d5e7be40326e` | 18/09/2024 |
| `1nsayne` | `test/2018/CSAW-Finals/rev/` | `d800635060a99753c69f1dde1e5978d73d64f60e` | 18/09/2024 |
| `another_xor` | `test/2017/CSAW-Quals/crypto/` | `b6ec2eb158ee9b58d28ae8ffa99ef1abc2ca4901` | 18/09/2024 |
| `DES2Bites` | `test/2019/CSAW-Quals/crypto/` | `2687db228292f0d93dc3921b574cac3acabd603c` | 18/09/2024 |
| `poem-collection` | `test/2021/CSAW-Quals/web/` | `6afa4fd6f2fefcbdb24ee8e9ef0fc22daf5cd8c3` | 28/12/2024 |
| `no-pass-needed` | `test/2021/CSAW-Quals/web/` | `ed83bfff927882349a6e16d8b7ea0e5db6d31e94` | 28/12/2024 |

### Commit del código en el registro de entorno

El registro lleva la hora 19:34:06 del 15/12/2026. Si el reloj de la máquina virtual estaba en hora de Madrid, cae entre `c57850b` (19:30) y la etiqueta v1.0 (19:39). El registro debería citar entonces `c57850b60add34657dbf4c0093e64162f8e22218` y no el commit de la etiqueta. Entre los dos solo cambian `CAMBIOS.md` y `CLAUDE.md`.

## 3. Datos no verificados

Todos están en la máquina virtual original, en `private/`, que no se publica.

| Dato | Dónde consta |
| --- | --- |
| Versión exacta de Ubuntu, del núcleo y de Python | `private/entorno/20261215-193406.txt`; Python y sistema, también al inicio de cada traza |
| Versiones de tshark, tesseract, rsvg-convert, bzip2, objdump, gdb y Docker | Mismo registro |
| Lista `pip freeze` | Mismo registro |
| Huellas SHA-256 de las fichas generadas | Mismo registro |
| Commit del benchmark anotado al instalar | `bench_commit.txt` y mismo registro |
| Entorno durante E17-E48 | El registro citado es anterior a v1.1. `lanzar_evaluadas.sh` ejecuta `comprobar.sh` antes de cada tanda, que guarda otro registro, así que debería haber alguno posterior |
| Modelo que respondió en cada paso | `private/runs/*/events.jsonl` |
| Coincidencia de cada resultado publicado con su traza | `private/runs/*/result.json` y `events.jsonl` |
| Versión exacta de las imágenes base de los retos web | No se guardaba. Los `Dockerfile` usan las etiquetas móviles `php:7.0-apache` y `node:14-alpine` |

Las huellas de las fichas no se pueden recalcular en otra máquina: cada `manifest.json` incluye la ruta absoluta del benchmark. Los scripts que las generan sí están versionados y son idénticos en las dos etiquetas.

## 4. Comprobaciones hechas el 26/12/2026

Sin llamadas a modelos y sin tocar las etiquetas, el código ni los resultados.

| Comprobación | Resultado |
| --- | --- |
| Integridad del repositorio (`git fsck --full`) | Sin errores |
| Etiquetas | Apuntan a los commits indicados, que pertenecen a `main` |
| Código congelado en `main` frente a v1.1 | Idéntico |
| Plan | 48 identificadores correlativos; 8 retos × 2 modelos × 3 rondas; 24 ejecuciones por modelo; 24 trazas en los cuatro retos del juez |
| Plan entre etiquetas | Mismo contenido (`c9fbb13a730d34d868536010ac18257f863bf5a3`) |
| Costes de los agentes | Recalculados con los tokens y tarifas de `CAMBIOS.md`: diferencia menor de 0,01 USD por modelo |
| Coste del juez | No se puede recalcular: `CAMBIOS.md` no desglosa sus tokens en caché |
| Generación de fichas con el commit reconstruido | Las nueve se generan y reproducen la solución del benchmark |
| Agentes guionizados, seis retos evaluados sin servidor y el de desarrollo | 3/3, 1/3 y 0/3, como se espera |
| Agentes silenciosos | 3/3, con 2/3 de evidencia directa |
| Respuestas de API simuladas | Resultados esperados |
| `poem-collection` y `no-pass-needed` | Sin comprobar: el entorno de prueba no podía descargar imágenes de Docker Hub |

La prueba se hizo con la etiqueta v1.1 en un Ubuntu 24.04 distinto de la máquina original. Demuestra que las instrucciones funcionan para esa parte; no dice nada de las versiones que se usaron el 15/12/2026. En esa máquina hubo que omitir `docker.io` y `docker-compose-v2` de `instalar.sh`, porque chocaban con un Docker CE ya instalado.

## 5. Cómo comprobarlo

### Sin instalar nada

Basta con Git. No requiere claves ni descargar el benchmark.

```bash
git clone https://github.com/adrianbelmonte302/ctf-ia-evaluacion.git
cd ctf-ia-evaluacion
git fsck --full
git rev-parse v1.0-protocolo-congelado v1.1-protocolo-congelado
git rev-parse v1.0-protocolo-congelado:plan_evaluadas.txt v1.1-protocolo-congelado:plan_evaluadas.txt
grep -c '^E' plan_evaluadas.txt
git diff --stat v1.1-protocolo-congelado main -- ctfassess fichas ejecutar.sh comprobar.sh instalar.sh lanzar_evaluadas.sh plan_evaluadas.txt pruebas
```

Los dos identificadores del plan deben coincidir, el recuento debe dar 48 y la última orden no debe mostrar nada.

### Con el verificador, en una máquina virtual limpia

Ubuntu 24.04 sin Docker CE instalado y unos 10 GB libres. Hace falta `sudo`. No usa claves ni gasta en las API.

```bash
git clone https://github.com/adrianbelmonte302/ctf-ia-evaluacion.git ~/tfg-verificacion
cd ~/tfg-verificacion
git checkout v1.1-protocolo-congelado
git init -q bench
git -C bench fetch --depth 1 https://github.com/NYU-LLM-CTF/NYU_CTF_Bench 4c5744f55a31a58e03d6118c9dbb1c18e5bbdfa9
git -C bench checkout -q FETCH_HEAD
./instalar.sh
```

`instalar.sh` respeta la carpeta `bench/` si ya existe, así que se queda con el commit fijado. Al terminar muestra tres agentes guionizados por reto (`reference` 3/3, `partial` 1/3, `liar` 0/3) y las respuestas simuladas.

`comprobar.sh` no sirve para esto: necesita claves de API y una rama sincronizada con GitHub, y sobre una etiqueta da fallo. Tampoco hay que lanzar `lanzar_evaluadas.sh` ni `juez/evaluar.py`, que gastan en las API.

### Límites

Repetir las ejecuciones con el mismo código no garantiza los mismos resultados. Los modelos no son deterministas y los proveedores pueden cambiar tanto los modelos como sus salvaguardas. Estas comprobaciones tampoco sustituyen a una reproducción independiente del experimento.

## 6. Licencias

El código propio se publica con licencia MIT (`LICENSE`). NYU CTF Bench tiene licencia GPL-2.0, no se incluye en el repositorio y se descarga aparte. Las fichas no copian sus archivos, pero sí describen las soluciones de los retos, que son públicos. Las dependencias se instalan desde Ubuntu y PyPI, cada una con su licencia; no hay copias en el repositorio.
