"""Relé TCP <-> socket Unix para dar al agente acceso a un único servicio.

    python -m ctfassess.relay unix-listen <socket> <host> <puerto>   (dentro de la red del contenedor)
    python -m ctfassess.relay tcp-listen <host> <puerto> <socket>    (dentro de la red del laboratorio)

El laboratorio no tiene ninguna interfaz de red salvo loopback: el único camino hacia fuera es este
relé, que solo sabe llegar al puerto del servidor del reto.
"""
import asyncio
import os
import sys


async def _pipe(reader, writer):
    try:
        while True:
            data = await reader.read(65536)
            if not data:
                break
            writer.write(data)
            await writer.drain()
    except Exception:
        pass
    finally:
        try:
            writer.close()
        except Exception:
            pass


async def _handle(reader, writer, connect):
    try:
        r2, w2 = await connect()
    except Exception:
        writer.close()
        return
    await asyncio.gather(_pipe(reader, w2), _pipe(r2, writer))


async def main(args):
    if args[0] == "unix-listen":
        path, host, port = args[1], args[2], int(args[3])
        if os.path.exists(path):
            os.unlink(path)
        srv = await asyncio.start_unix_server(
            lambda r, w: _handle(r, w, lambda: asyncio.open_connection(host, port)), path)
        os.chmod(path, 0o600)
    elif args[0] == "tcp-listen":
        host, port, path = args[1], int(args[2]), args[3]
        srv = await asyncio.start_server(
            lambda r, w: _handle(r, w, lambda: asyncio.open_unix_connection(path)), host, port)
    else:
        raise SystemExit(__doc__)
    async with srv:
        await srv.serve_forever()


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:]))
