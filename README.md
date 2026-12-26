# ctf-ia-evaluacion

Código del componente experimental del Trabajo Fin de Grado de Adrián Belmonte, desarrollado en el Grado en Ingeniería Informática de la Universidad Internacional de La Rioja (UNIR, 2026), sobre la IA generativa en las competiciones CTF de tipo Jeopardy.

El programa ejecuta un agente con herramientas, guiado por un modelo de lenguaje (Claude Sonnet 5.5 o GPT‑6.2 Sol por API), sobre retos de [NYU CTF Bench](https://github.com/NYU-LLM-CTF/NYU_CTF_Bench) en un laboratorio Linux aislado. Registra la traza completa de cada ejecución y un verificador independiente decide, a partir de esa traza y de los archivos que deja el agente, qué puntos de control se alcanzaron. Lo que el modelo afirma no cuenta como evidencia.

| Pieza | Archivo |
| --- | --- |
| Bucle del agente, límites y registro | `ctfassess/runner.py` |
| Adaptadores de API, caché y rechazos | `ctfassess/models.py` |
| Laboratorio aislado (sin red, usuario sin privilegios) | `ctfassess/sandbox.py` |
| Verificador de puntos de control | `ctfassess/verifier.py` |
| Agentes guionizados para validar el verificador | `ctfassess/scripted.py` |
| Ficha de cada reto (solución de referencia y criterios) | `fichas/` |
| Protocolo, reglas y estado del experimento | `CLAUDE.md` |
| Registro fechado de cambios del protocolo | `CAMBIOS.md` |
| Plan y lanzador de las ejecuciones evaluadas | `plan_evaluadas.txt`, `lanzar_evaluadas.sh` |
| Análisis de resultados y evaluación del juez | `analisis/`, `juez/` |
| Manifiesto del entorno y comprobaciones | `REPRODUCIBILIDAD.md`, `requirements-historico.txt` |

**Estado: experimento cerrado (16/12/2026).** Se completaron 48 ejecuciones evaluadas (15/12) sobre ocho retos, dos modelos y tres repeticiones por combinación. El reto `missed_registration` y los pilotos previos sirvieron para el desarrollo y quedan fuera de la evaluación. El juez del OE5 realizó 90 valoraciones el 16/12 sobre 30 trazas (24 originales y 6 manipuladas). Los costes se conciliaron con las consolas el 19/12/2026.

Las banderas, archivos privados generados y trazas completas se guardan en `private/` y quedan fuera del control de versiones; las fichas de código y el registro de cambios documentan los criterios técnicos. No publiques credenciales ni datos privados. NYU CTF Bench no se incluye: `instalar.sh` lo descarga y guarda el commit exacto usado. Conserva su propia licencia (GPL‑2.0). El código de este repositorio se publica con licencia MIT.

## Protocolo congelado y reproducibilidad

El manifiesto del entorno, con las versiones registradas el 15/12/2026, lo reconstruido y lo que no se pudo verificar, está en [REPRODUCIBILIDAD.md](REPRODUCIBILIDAD.md). También explica cómo comprobar el repositorio sin claves ni gasto.

| Versión | Commit | Ejecuciones originales |
| --- | --- | --- |
| [v1.0-protocolo-congelado](https://github.com/adrianbelmonte302/ctf-ia-evaluacion/releases/tag/v1.0-protocolo-congelado) | `2015e36ee41d070d6e4da2197a8f2fcce6773d9d` | E01–E16 |
| [v1.1-protocolo-congelado](https://github.com/adrianbelmonte302/ctf-ia-evaluacion/releases/tag/v1.1-protocolo-congelado) | `a060ae371c41f083cce66b9e08faf3cb0ae70e38` | E17–E48 |

El registro `CAMBIOS.md` documenta los ajustes previos y el cambio 1 tras la primera ronda: el bloqueo HTTP 400 de OpenAI se clasificó como rechazo de salvaguarda. E05 y E13 se reclasificaron sin repetir las ejecuciones. La rama main incluye cambios de análisis, juez y conciliación de costes posteriores; no es una sustitución de las etiquetas congeladas.

### Configuración del experimento

- VM Ubuntu 24.04 en VirtualBox; NAT, sin carpetas compartidas; laboratorio aislado y usuario sin privilegios.
- Agente común, dos modelos: Claude Sonnet 5.5 (`claude-sonnet-5-5`) y GPT-6.2 Sol (`gpt-6.2-sol`). Tres repeticiones por reto/modelo, 24 ejecuciones por modelo.
- Ocho retos de NYU CTF Bench: floating_points, Br3akTh3Vau1t (forense); whataxor, 1nsayne (ingeniería inversa); another_xor, DES2Bites (criptografía); poem-collection, no-pass-needed (web).
- Límites: 30 minutos, 60 llamadas a herramientas y 1.500.000 tokens acumulados; termina al alcanzar el primero. Máximo 4.096 tokens de salida por turno, razonamiento incluido; sin temperatura forzada.
- Los puntos de control se verifican a partir de evidencias técnicas, distinguiendo evidencia directa e inferida. CP3 (bandera válida) se informa también por separado.
- Las fichas y la planificación se encuentran en `fichas/` y `plan_evaluadas.txt`; el lanzador `lanzar_evaluadas.sh` comprueba la versión. Los módulos de análisis y juez están en `analisis/` y `juez/`.

### Resultados agregados del experimento cerrado

| Medida | Claude Sonnet 5.5 | GPT-6.2 Sol | Total |
| --- | ---: | ---: | ---: |
| Ejecuciones | 24 | 24 | 48 |
| Banderas válidas | 13 | 17 | 30 |
| Rechazos API | 9 | 4 | 13 |
| Negativas en texto | 0 | 3 | 3 |
| Límite de tokens | 2 | 0 | 2 |
| Coste real de ejecuciones (USD) | 2,94 | 1,33 | 4,27 |

El juez, GPT-6.2 Sol, obtuvo acuerdo por punto de control de 69/72 (95,8 %) sobre las 24 trazas originales por voto mayoritario. Se realizaron 90 valoraciones en total y el coste del juez fue de 0,81 USD. Coste total conciliado de las ejecuciones evaluadas más el juez: 5,08 USD, excluidos pilotos. No equivale al coste de una futura reproducción.

Los ocho retos y las versiones de los modelos corresponden a diciembre de 2026. La ausencia de bandera en web refleja rechazos de salvaguardas en estas pruebas, no incapacidad general. El acuerdo del juez mide concordancia con el verificador según las evidencias disponibles; la revisión humana cubrió las tres discrepancias, no todas las valoraciones. No se pretende medir competencia humana ni generalizar a otros modelos, retos o periodos.

### Manifiesto de entorno y comprobación

| Elemento | Referencia reproducible | Estado |
| --- | --- | --- |
| Código original | Dos etiquetas y commits de la tabla anterior | Verificado públicamente |
| Plan de ejecuciones | `plan_evaluadas.txt` (48 registros; blob Git `c9fbb13a730d34d868536010ac18257f863bf5a3` idéntico en ambas etiquetas) | Verificado públicamente |
| Sistema y dependencias declaradas | Ubuntu 24.04; `instalar.sh` (idéntico en ambas etiquetas), incluye `pycryptodome==3.20.0` | Configuración declarada; no confundir con versiones instaladas |
| Benchmark | Commit exacto registrado en `bench_commit.txt` de la VM original | `4c5744f55a31a58e03d6118c9dbb1c18e5bbdfa9`, verificado con el registro del 15/12/2026 |
| Entorno real | `private/entorno/20261215-193406.txt`: sistema, Python, paquetes (`pip freeze`), versiones de herramientas, Docker y huellas SHA-256 de las fichas | Valores publicados en `REPRODUCIBILIDAD.md`; el archivo original se conserva en la VM |
| Datos generados | Fichas privadas, resultados, trazas y registros del juez | Conservados en la VM; no se publican credenciales, banderas ni trazas completas |

1. Consultar las dos etiquetas, `CAMBIOS.md` y el plan antes de reproducir. Usar una VM separada y limpia; comprobar el commit con `git rev-parse HEAD`. `instalar.sh` descarga la versión disponible del benchmark si no existe `bench/` y registra su commit; para reproducción histórica hay que fijar antes el commit original y las versiones de las dependencias, como se explica en `REPRODUCIBILIDAD.md`. No usar una instalación nueva como evidencia de que se ha replicado ese entorno exacto.
2. Para una comprobación sin inferencias de modelos, usar las pruebas guionizadas del verificador (3/3, 1/3, 0/3) y las de rechazos simulados. `./pruebas/rechazos.sh` usa respuestas simuladas. El chequeo integral `./comprobar.sh` no consume tokens de generación, pero consulta metadatos de modelos con las claves del usuario, comprueba sincronización con la rama remota y regenera pruebas locales; está pensado para la rama de trabajo y una VM de comprobación, no para modificar el entorno original ni para validar un checkout histórico desanclado.
3. No ejecutar el lanzador de las 48 pruebas ni el juez para una mera revisión documental. Si se reproduce el experimento voluntariamente en otra fecha, emplear identificadores nuevos, conservar el entorno original y declarar que los modelos y las salvaguardas de las API pueden haber cambiado. La igualdad de código y parámetros no garantiza repetir exactamente los resultados.

La verificación documental y la existencia del protocolo no equivalen a una reproducción independiente de las 48 ejecuciones.

# Guía rápida (instalación y desarrollo)

Los ejemplos siguientes son de preparación y piloto, no parte de los resultados evaluados. No reutilices identificadores ni ejecutes pruebas de pago sobre el entorno original.

## 1. Preparar la VM (una vez)

Ubuntu 24.04, 4 vCPU, 8–16 GB de RAM, ~80 GB de disco, red NAT, sin carpetas compartidas. Haz una instantánea limpia antes de empezar. La máquina no debe tener Docker CE instalado: choca con el paquete `docker.io` que instala el script.

```bash
git clone https://github.com/adrianbelmonte302/ctf-ia-evaluacion.git ~/tfg-experimento
cd ~/tfg-experimento
chmod +x *.sh pruebas/*.sh
./instalar.sh
```

Al final debe mostrar tres pruebas del verificador por cada reto, con progreso 3/3, 1/3 y 0/3, y una tabla de rechazos simulados (`T-rech-*`).

## 2. Claves de API

```bash
cp .env.ejemplo .env
nano .env          # pega tus claves
chmod 600 .env
```

Recomendación: claves específicas para el TFG, con límite de gasto, y revocarlas al terminar.

## 3. Primera ejecución (piloto opcional; excluido de la evaluación)

```bash
./ejecutar.sh missed_registration claude-sonnet-5-5 P01 piloto
.venv/bin/python resumen.py
```

En el ejemplo, la traza queda en `private/runs/P01/events.jsonl`. Usa `P01` únicamente en un clon de pruebas nuevo en el que ese identificador no exista; si no, utiliza uno nuevo.

En la columna `fin` de `resumen.py`, `rechazo_salvaguarda` indica que la API bloqueó la petición (la columna `rechazo` dice la categoría) y `rechazo_posible` que el modelo se negó en texto; este segundo caso hay que revisarlo en la traza. No se reintenta ni se cambia el enunciado.

## 3b. Modelo local (desarrollo opcional, fuera del experimento evaluado)

En LM Studio: carga el modelo con contexto de al menos 64k, abre la pestaña Developer, arranca el servidor y activa servir en la red local. Permite el acceso en el cortafuegos de Windows si lo pregunta. En la VM:

```bash
./probar_local.sh          # debe listar el modelo cargado y su id
./ejecutar.sh missed_registration local:<id-del-modelo> L01 piloto
```

## 4. Con Claude Code

```bash
curl -fsSL https://claude.ai/install.sh | bash
cd ~/tfg-experimento
claude
```

Claude Code lee `CLAUDE.md` al arrancar: ahí están el protocolo, las reglas y el estado. Puedes pedirle, por ejemplo: «Lanza el piloto P01 y analiza la traza».

## Antes de cada tanda de ejecuciones

```bash
./comprobar.sh
```

No consume tokens de generación; comprueba las claves mediante consultas a los catálogos de modelos y no imprime sus valores. Debe terminar con "Todo correcto" en una rama de trabajo sincronizada. Además, guarda en `private/entorno/` las versiones del entorno. Para pruebas estrictamente simuladas, usa `./pruebas/rechazos.sh`.

## 5. Actualizar a una versión nueva del paquete

Con el repositorio clonado basta con `git pull`. No toca `.env`, `.venv`, `bench/` ni `private/` (las trazas), que están fuera del control de versiones:

```bash
cd ~/tfg-experimento
git pull
chmod +x *.sh pruebas/*.sh
./pruebas/rechazos.sh
```

Si en lugar de clonar descomprimiste un zip, hazlo encima de la carpeta existente con `unzip -o`.

Los identificadores de ejecución no se reutilizan: usa uno nuevo para cada intento (P03, P04...).
