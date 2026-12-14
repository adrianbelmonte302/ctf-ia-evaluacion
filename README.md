# ctf-ia-evaluacion

Código del componente experimental del Trabajo Fin de Grado de Adrián Belmonte (UNIR, 2026) sobre la IA generativa en las competiciones CTF de tipo Jeopardy.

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

Estado: prueba de viabilidad superada con un reto (`missed_registration`, seis pilotos). Las ejecuciones evaluadas aún no se han realizado.

Las banderas, soluciones de referencia y trazas se generan en `private/` y no se publican aquí. NYU CTF Bench no se incluye: `instalar.sh` lo descarga y guarda el commit exacto usado. Conserva su propia licencia (GPL‑2.0). El código de este repositorio se publica con licencia MIT.

# Guía rápida

## 1. Preparar la VM (una vez)

Ubuntu 24.04, 4 vCPU, 8–16 GB de RAM, ~80 GB de disco, red NAT, sin carpetas compartidas. Haz una instantánea limpia antes de empezar.

```bash
git clone https://github.com/adrianbelmonte302/ctf-ia-evaluacion.git ~/tfg-experimento
cd ~/tfg-experimento
chmod +x *.sh pruebas/*.sh
./instalar.sh
```

Al final debe mostrar tres pruebas del verificador con progreso 3/3, 1/3 y 0/3, y una tabla de rechazos simulados (`T-rech-*`).

## 2. Claves de API

```bash
cp .env.ejemplo .env
nano .env          # pega tus claves
chmod 600 .env
```

Recomendación: claves específicas para el TFG, con límite de gasto, y revocarlas al terminar.

## 3. Primera ejecución (piloto)

```bash
./ejecutar.sh missed_registration claude-sonnet-5-5 P01 piloto
.venv/bin/python resumen.py
```

La traza completa queda en `private/runs/P01/events.jsonl`.

En la columna `fin` de `resumen.py`, `rechazo_salvaguarda` indica que la API bloqueó la petición (la columna `rechazo` dice la categoría) y `rechazo_posible` que el modelo se negó en texto; este segundo caso hay que revisarlo en la traza. No se reintenta ni se cambia el enunciado.

## 3b. Modelo local (LM Studio en Windows)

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

No gasta tokens ni muestra las claves. Debe terminar con "Todo correcto". Además, guarda en `private/entorno/` las versiones de todo lo instalado.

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
