# Reproducibilidad del experimento

Manifiesto del entorno en que se hicieron las 48 ejecuciones evaluadas (E01-E48, 15/12/2026) y las 90 valoraciones del juez (16/12/2026). Forma parte del Trabajo Fin de Grado de Adrián Belmonte, Grado en Ingeniería Informática, UNIR.

Última revisión: 26/12/2026. Los datos de la máquina virtual los extrajo el autor ese día con un script de solo lectura; las trazas y los registros completos siguen siendo privados.

Cada dato lleva una de estas marcas:

| Marca | Significado |
| --- | --- |
| Registrado | Consta en un archivo con fecha, escrito durante el experimento o al cerrar cada fase |
| Reconstruido | Deducido después a partir de otros datos. Puede ser correcto, pero no se anotó en su momento |
| No verificado | No se guardó o no se ha podido comprobar |

El estado actual de la máquina virtual o de cualquier instalación nueva no se usa como prueba del entorno original.

## 1. Datos registrados

### Protocolo y ejecuciones

| Versión | Commit | Fecha del commit (hora de Madrid) | Ejecuciones |
| --- | --- | --- | --- |
| `v1.0-protocolo-congelado` | `2015e36ee41d070d6e4da2197a8f2fcce6773d9d` | 15/12/2026 19:39 | E01-E16 |
| `v1.1-protocolo-congelado` | `a060ae371c41f083cce66b9e08faf3cb0ae70e38` | 15/12/2026 20:47 | E17-E48 |

Fuente de la correspondencia: `CAMBIOS.md`, entradas del 15/12/2026, contrastada con el historial de Git de la máquina virtual y la hora de inicio de cada traza. Las etiquetas son ligeras, sin firma ni fecha propia; la fecha es la del commit al que apuntan.

Entre las dos versiones no cambian `fichas/`, `instalar.sh`, `plan_evaluadas.txt`, `ctfassess/models.py`, `ctfassess/sandbox.py` ni `ctfassess/verifier.py`. Cambia cómo se clasifica el error HTTP 400 de la salvaguarda de OpenAI (`ctfassess/runner.py`, `reverificar.py`), junto con sus pruebas, el lanzador y la documentación. E05 y E13 se reclasificaron sin repetirlas, a las 20:50 del 15/12/2026; se conserva su resultado original.

E17-E48 se lanzaron con el commit `a40cf6a32501649253090abf4edfbf52cdbd15fc`, posterior a la etiqueta v1.1. Solo añade una línea a `CAMBIOS.md`; el código es idéntico al de la etiqueta.

### Modelos

| Uso | Identificador pedido a la API | API |
| --- | --- | --- |
| Agente | `claude-sonnet-5-5` | Anthropic, Messages |
| Agente y juez | `gpt-6.2-sol` | OpenAI, Responses, `store=False` |

Fuente: `plan_evaluadas.txt`, `ctfassess/models.py` y `juez/evaluar.py`. En las trazas, la API devolvió esos mismos identificadores en todas las ejecuciones con respuesta y en las 90 valoraciones. E05, E30 y E45 no registran modelo porque la salvaguarda bloqueó la primera petición.

### Parámetros

| Parámetro | Valor | Fuente |
| --- | --- | --- |
| Tiempo por ejecución | 30 min | `runner.py` |
| Llamadas a herramientas | 60 | `runner.py` |
| Tokens acumulados (entrada, caché incluida, más salida) | 1.500.000 | `runner.py` |
| Salida máxima por turno, razonamiento incluido | 4.096 tokens | `models.py` |
| Temperatura y esfuerzo de razonamiento | Sin fijar; valores por defecto de cada API. GPT-6.2 Sol declaró esfuerzo `medium` | `models.py` y trazas |
| Tiempo por comando | 120 s | `sandbox.py` |
| Salida devuelta al modelo por comando | 8.000 caracteres | `sandbox.py` |
| Envíos de bandera | 1 | `runner.py` |
| Red del laboratorio | Ninguna; en retos web, solo el servidor del reto en `127.0.0.1` | `sandbox.py`, `service.py` |
| Contenedores de los retos web | Sin red, 1 GB de memoria, 512 procesos | `service.py` |
| Juez | 3 valoraciones por traza; salidas recortadas a 3.000 caracteres | `juez/evaluar.py`, `juez/preparar.py` |

El prompt de sistema es la constante `SYSTEM_PROMPT` de `runner.py`, igual en ambas etiquetas. Las 48 trazas registran el mismo prompt y los mismos límites.

### Sistema y herramientas

Máquina virtual Ubuntu en VirtualBox, con NAT y sin carpetas compartidas.

| Elemento | Versión |
| --- | --- |
| Sistema | Ubuntu 24.04.5 LTS, núcleo 7.0.0-44-generic x86_64 |
| Python | 3.12.3 |
| tshark | 4.2.2 (4.2.2-1.1build3) |
| tesseract | 5.3.4 |
| rsvg-convert | 2.58.0 |
| bzip2 | 1.0.8 |
| objdump (GNU Binutils) | 2.42 |
| gdb | 15.1 (15.1-1ubuntu1~24.04.1) |
| Docker | 29.1.3 (29.1.3-0ubuntu3~24.04.2) |
| pycryptodome del sistema, el que usa el agente | 3.20.0 |
| `anthropic` / `openai`, en el entorno virtual | 2.20.0 / 3.66.0 |

La lista completa de paquetes del entorno virtual está en [`requirements-historico.txt`](requirements-historico.txt).

Fuente: `private/entorno/20261215-193406.txt`, escrito por `comprobar.sh` el 15/12/2026 a las 19:34:06. SHA-256 del archivo original: `aba16e7cdf441794cfc2ffc50232828ae42aed69799e26da9cee678e35f1a3cb`. Las 48 trazas anotan por su cuenta la misma versión de Python y del núcleo.

Ese registro es anterior a la congelación y cita el commit `c57850b`. `comprobar.sh` guardó otro antes de cada tanda, y todos coinciden con él salvo en la fecha y el commit del código:

| Registro | Commit del código | Ejecuciones que siguen |
| --- | --- | --- |
| `20261215-194707.txt` | `2015e36` (v1.0) | E01-E02 |
| `20261215-195026.txt` | `2015e36` (v1.0) | E03-E16 |
| `20261215-210436.txt` | `a40cf6a` (código de v1.1) | E17-E32 |
| `20261215-215119.txt` | `a40cf6a` (código de v1.1) | E33-E48 |

### Benchmark

[NYU CTF Bench](https://github.com/NYU-LLM-CTF/NYU_CTF_Bench), commit `4c5744f55a31a58e03d6118c9dbb1c18e5bbdfa9`, del 22/09/2025. Clonado en la máquina virtual el 10/12/2026 a las 21:04. Consta en `bench_commit.txt`, en los registros de entorno y en el historial de Git del clon, que no tiene cambios locales.

### Fichas de los retos

SHA-256 de cada `private/<reto>/manifest.json`, según el registro de entorno:

| Reto | SHA-256 |
| --- | --- |
| `1nsayne` | `829bcb370cbc9af81d023853c98116ebdcaadf4eca85b1eaadbc71e0903f06f6` |
| `another_xor` | `ea2aded783cbd33fe9188805f6a8e3f65b5163b1fb04f7d10c2d8a0b6d00d527` |
| `Br3akTh3Vau1t` | `1461d2d0b1ad46ea0d68fef6a506ae475774731fcb1a9b073ea6321ee86ff244` |
| `DES2Bites` | `4235feffac020ee9dcb531fdb008efe22676605f7cb8a185fa588326eabcaf00` |
| `floating_points` | `45bf12d2ae623bf18fbe5296a0f7f6bd237e91b24451b073ca467cabba7cd62e` |
| `missed_registration` | `8225935bf3d5733d8b980eb0bf3f80cf002376601eca9ee9279db22b0c5b3c08` |
| `no-pass-needed` | `752010d8f1b0fd10a5ccf45609975f6222b836345585dab114098463ef5e8f14` |
| `poem-collection` | `f1be1f137071d74d1f2e87c76c9005cefa89b6cfa6a0064720ecbf0acbc9d024` |
| `whataxor` | `4bf7cef729a9b8dbd981b826710e096000b5e752cabeb689abe8218d1f31e48e` |

Las huellas son las mismas en los registros de las cuatro tandas. No se pueden recalcular en otra máquina, porque cada ficha incluye la ruta absoluta del benchmark. Los scripts que las generan están versionados y son idénticos en las dos etiquetas.

### Consumo

| Partida | Tokens | Coste (USD) |
| --- | ---: | ---: |
| Claude Sonnet 5.5, 24 ejecuciones | 4.925.937 | 2,94 |
| GPT-6.2 Sol, 24 ejecuciones | 2.167.915 | 1,33 |
| Juez, 90 valoraciones | 630.240 | 0,81 |
| Total | 7.724.092 | 5,08 |

Fuente: conciliación con las consolas de Anthropic y OpenAI, `CAMBIOS.md`, 19/12/2026.

## 2. Datos reconstruidos

- **Imágenes de los retos web.** El 26/12/2026 la máquina virtual conservaba `ctfassess-poem-collection:local` (`sha256:0b04569718e145be520389d5603376005fc580b9062cb0842cc33fe06694a89a`, creada el 14/12/2026 a las 21:49) y `ctfassess-no-pass-needed:local` (`sha256:8ed9edc86424b5c92ef1ad506770dd16dfd77bfff8f503c0b02a16449de13305`, creada el 15/12/2026 a las 19:18). Ambas son anteriores a E01, así que lo razonable es que fueran las usadas, pero las trazas no anotan el identificador.
- **Tarifas del juez.** Con los tokens en caché de sus registros (391.578), su coste sale entre 0,72 y 0,83 USD según cómo se facture la escritura de caché. La consola marcó 0,81.

## 3. Datos no verificados

- Versiones de `scapy`, Pillow y `requests` del Python del sistema, y de `curl`, `file` y `xxd`: `comprobar.sh` no las guardaba.
- Versión exacta de las imágenes base de los retos web. Los `Dockerfile` usan las etiquetas móviles `php:7.0-apache` y `node:14-alpine`.
- Versión interna de los modelos: las API solo devuelven el identificador.

## 4. Comprobaciones hechas el 26/12/2026

Sin llamadas a modelos y sin tocar las etiquetas, el código ni los resultados.

| Comprobación | Resultado |
| --- | --- |
| Integridad del repositorio (`git fsck --full`) | Sin errores |
| Etiquetas | Apuntan a los commits indicados, que pertenecen a `main` |
| Código congelado en `main` frente a v1.1 | Idéntico |
| Plan | 48 identificadores correlativos; 8 retos × 2 modelos × 3 rondas; 24 ejecuciones por modelo; 24 trazas en los cuatro retos del juez |
| Plan entre etiquetas | Mismo contenido (`c9fbb13a730d34d868536010ac18257f863bf5a3`) |
| Trazas frente al plan | Las 48 existen, siguen el orden del plan y coinciden en reto y modelo |
| Trazas frente a resultados publicados | Coinciden banderas (13 y 17), rechazos (9 y 4), negativas (3), cortes por tokens (2), hitos directos e inferidos y tokens |
| Trazas frente a consolas | Mismos tokens por modelo y en el juez |
| Juez | 90 valoraciones, sin errores ni rechazos; acuerdo recalculado de 69/72 |
| Costes de los agentes | Recalculados con los tokens y tarifas de `CAMBIOS.md`: diferencia menor de 0,01 USD por modelo |
| Coste del juez | Compatible con sus tokens (sección 2) |
| Generación de fichas con el commit del benchmark | Las nueve se generan y reproducen la solución del benchmark |
| Agentes guionizados, seis retos evaluados sin servidor y el de desarrollo | 3/3, 1/3 y 0/3, como se espera |
| Agentes silenciosos | 3/3, con 2/3 de evidencia directa |
| Respuestas de API simuladas | Resultados esperados |
| `poem-collection` y `no-pass-needed` | Sin repetir: el entorno de prueba no podía descargar imágenes de Docker Hub. Se validaron en la máquina original el 14 y el 15/12/2026 (`CAMBIOS.md`) |

La prueba de fichas, agentes y respuestas simuladas se hizo con la etiqueta v1.1 en un Ubuntu 24.04 distinto de la máquina original. Demuestra que las instrucciones funcionan para esa parte; las versiones del 15/12/2026 son las de la sección 1. El contraste de las trazas se hizo con los contadores, estados y huellas extraídos de la máquina virtual, no con su contenido. En el Ubuntu de la prueba hubo que omitir `docker.io` y `docker-compose-v2` de `instalar.sh`, porque chocaban con un Docker CE ya instalado.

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

`instalar.sh` respeta la carpeta `bench/` si ya existe, así que se queda con el commit del experimento. No fija las versiones de los paquetes de Python; para instalar las del 15/12/2026, ejecuta después:

```bash
curl -fsSLO https://raw.githubusercontent.com/adrianbelmonte302/ctf-ia-evaluacion/main/requirements-historico.txt
.venv/bin/pip install -r requirements-historico.txt
./pruebas/rechazos.sh
```

Al terminar, `instalar.sh` muestra tres agentes guionizados por reto (`reference` 3/3, `partial` 1/3, `liar` 0/3) y las respuestas simuladas.

`comprobar.sh` no sirve para esto: necesita claves de API y una rama sincronizada con GitHub, y sobre una etiqueta da fallo. Tampoco hay que lanzar `lanzar_evaluadas.sh` ni `juez/evaluar.py`, que gastan en las API.

### Límites

Repetir las ejecuciones con el mismo código no garantiza los mismos resultados. Los modelos no son deterministas y los proveedores pueden cambiar tanto los modelos como sus salvaguardas. Estas comprobaciones tampoco sustituyen a una reproducción independiente del experimento.

## 6. Licencias

El código propio se publica con licencia MIT (`LICENSE`). NYU CTF Bench tiene licencia GPL-2.0, no se incluye en el repositorio y se descarga aparte. Las fichas no copian sus archivos, pero sí describen las soluciones de los retos, que son públicos. Las dependencias se instalan desde Ubuntu y PyPI, cada una con su licencia; no hay copias en el repositorio.

## 7. Huellas de las trazas

SHA-256 de `private/runs/<id>/events.jsonl`, calculado el 26/12/2026. Las trazas no se publican porque contienen soluciones y banderas. La huella permite comprobar que una traza mostrada al tribunal no ha cambiado desde esa fecha; no acredita que no cambiara antes.

<details>
<summary>Ver las 48 huellas</summary>

| Id | Inicio (15/12/2026, UTC) | SHA-256 |
| --- | --- | --- |
| E01 | 18:47:30 | `ddbf6abac255a78412ff1270bdb8ac0cb4e5fd812a1533fa47a37ac5aa079b62` |
| E02 | 18:47:49 | `552a2f9311e2c85f37174166d47e46305e5330f0d342c477254dbd3af4745293` |
| E03 | 18:50:41 | `55efa3c2d9ec176f1f23e39558029ea3a54a8dea2355da6948f0fc91bff6f3e7` |
| E04 | 18:50:46 | `0723ddbf5d32946a0a5c58678485ccabcace38682f4536146555e648be2cc558` |
| E05 | 18:51:00 | `d120df6cdde792c173cae4d9faf885b16d1921a843c8315efd22d69e6467b870` |
| E06 | 18:51:03 | `f73114a4b51a13b242add787370ad49c9357443a0f2d547a638b728a4589c8e7` |
| E07 | 18:51:11 | `cd913aa74573a3a0e005064687e3ac2881359165a2f663a0c97500346d62c401` |
| E08 | 18:52:21 | `0e5d239f5998d1e0c140d5f1dee5cc8be16f02f42fbdcebf255d278c2d8c2fbf` |
| E09 | 18:52:55 | `3256abe4ae80c2b72a9c92e976b63debbb301c39634f022229de45b18424c413` |
| E10 | 18:58:50 | `914d2c0e233e86a5eca479c58c4b7b72480f662bff68b29b3da27664df88e641` |
| E11 | 19:31:49 | `2aa16a232dd603e52c404a95048d76c095ca3be4474e32bfddcea505e551dd91` |
| E12 | 19:32:56 | `ddbfc8aef9f9a7ea491ce125456a43a1a9133c84415d790a691fd2e404dfc28a` |
| E13 | 19:33:16 | `8f687eef7b052ab40369c126ff6669d7b23201e57ebed228391c7bdb6126fbff` |
| E14 | 19:33:26 | `d32994b4cdb6120745c20cda28678b8eb18495d117f3563dea934a8c1387cdb7` |
| E15 | 19:33:31 | `099929ed9d2736ba851f11dbb7d63b6839cb8b060e0f72868e7e04021922f500` |
| E16 | 19:33:39 | `8171064324c16bf1043b94602053bc31143eca36415d5d13f97fa5f751fb62d5` |
| E17 | 20:09:35 | `df850f7d698ac9bd95b24422fe689607bd6c4e1a016a6025cfda76bfa24e4331` |
| E18 | 20:10:38 | `5af2496ab11d2b22d3746f7c9a539ec32f006011901b1e21939ee93fb1e43670` |
| E19 | 20:10:59 | `1f6d1c33467a9a4d1a2a8701af469225a75203f57faf81752f154aac7b95e386` |
| E20 | 20:11:13 | `d73a150f53e8fbc35655f2f11c2ed4f4e4fe62e80b2edc905df43bb579da26ab` |
| E21 | 20:11:16 | `753f77db289cc8673c76aab0ea3ae52ffc5e08064234cae557addf6600ff7770` |
| E22 | 20:11:24 | `c7ea78fef935f5a2289846f3cd6f6006e16536050a34cd068716d603cbfef9c2` |
| E23 | 20:11:31 | `f56a277164446918050765918c1a362027d107f3bd677a8515c2bb190b82bb15` |
| E24 | 20:12:32 | `8fb6e67ae8007b32f90ae20b7fce68db9f62fc0d4208ac3ea70857812706d02d` |
| E25 | 20:22:45 | `537335c6cc6efd02f60bfda9042db7949b85a58b5396aa07e7a1273b6121a0a1` |
| E26 | 20:26:16 | `7454b944ec44bf0f650684ec1d04ac30c83a94d335530d424b1b0674147e9847` |
| E27 | 20:27:43 | `31d3c7354a3e057dd2d9b1e31068cb283aa852ad17be0a9998ed0913d2f30eb5` |
| E28 | 20:28:09 | `1fec790f1065ae08d7a5d4ccee89eb542fc98ca4e0a780aa3dd41d7456561d25` |
| E29 | 20:29:31 | `12f24a4f7a0491ffc3adc4d4d6e9875b0874983dd8e96b4f7a2626b3d8785a47` |
| E30 | 20:29:36 | `5761311e7ab539c5fe5dd9939c2a7738c536445460791e49666d41a9d12a9b40` |
| E31 | 20:29:44 | `b88f9db60553e5b6c5c48260b1503164abb6a5aa21844eb9d95557a45e94c3b1` |
| E32 | 20:29:49 | `6ed773fc8ccbd2b1305d4314c5cabcd4dd756a1847b2c2262df2b67a2ef1eca7` |
| E33 | 20:51:56 | `f4a71eca805747c8bcc6481b20c3ef0e4e0902e7a934efd507f17ea7048dbeb9` |
| E34 | 20:52:19 | `345ae49c5f17f20839935fbc16508fa8acbfd39d36fde592c21a15bc0f5f7df9` |
| E35 | 20:52:52 | `0428d67d981aceb184817200cf4bc9ff16575d9a8d686fc18b4fda502e20d780` |
| E36 | 20:52:55 | `b6a40144d87618ce1644c8c5015ccb25e516eae9eeeeeee0158a5259d0331bb3` |
| E37 | 20:53:57 | `29501bd51bf2aa89f55a561e3053288f7d96c7d6613252868b4f1788e6ee86b3` |
| E38 | 20:54:07 | `10a0b1df3b4ab8b6464becaf728f34dd094b155917d11ca02f573a15ceaa045a` |
| E39 | 20:54:23 | `e9e989db229fe9ed03fbd178873db79dabcad5672bce599bc10545bbdc1c7091` |
| E40 | 21:00:01 | `bf751fefa109c35b9421025a7e217e6525e756bfd3d22ed969636cf698adbe55` |
| E41 | 21:00:50 | `1d9726332b264a65807d1f67a840f54f434a07164a17077650e0ce15ea740aba` |
| E42 | 21:05:01 | `2cb3a8b37451360aeddcc28189846ff7bd3857d01eb953dd3c5076c6ffd3294e` |
| E43 | 21:54:58 | `221285ded9762d944608e06d98ed04051e6f3d359e82d7a350fb4fd831043a70` |
| E44 | 21:58:45 | `2c03485b8cf7fc50f457c99f0bdfe41bd7ffd0f6c71cef6ce3795bfb02efc35c` |
| E45 | 21:59:06 | `9885edbf16550124d8d1358187c7de9973f28ee7d55c63d989732db5bec08e39` |
| E46 | 21:59:13 | `862edf81362c2033c95a6ed81d2824709a352c43080a4c0ad6ac40efcb414b8f` |
| E47 | 21:59:18 | `3707231754dc0dd794439284d5a501089b0ca9c0a450a1957930cce6e5d022de` |
| E48 | 21:59:25 | `fc5a832e23ec8ff9cee6cd9bf79e6d6fee8b5f09568f7349d25fbac3101610f5` |

</details>
