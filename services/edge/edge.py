"""Inbound edge: forwards a fixed set of published ports to services on the internal network.

The internal network has no route out, and Docker cannot publish a port from a
container that sits only on such a network. This forwarder is the one bridge:
it accepts connections on the ports in ROUTES and relays bytes to fixed internal
targets. It opens no other connection.

ROUTES: "listen_port=host:port,..."  Standard library only.
"""
import asyncio
import os

ROUTES = dict(r.split("=", 1) for r in os.environ["ROUTES"].split(","))


async def pipe(reader, writer):
    try:
        while data := await reader.read(65536):
            writer.write(data)
            await writer.drain()
    except (ConnectionError, asyncio.CancelledError):
        pass
    finally:
        writer.close()


def handler(target):
    host, port = target.rsplit(":", 1)

    async def handle(cr, cw):
        try:
            ur, uw = await asyncio.open_connection(host, int(port))
        except OSError:
            cw.close()
            return
        await asyncio.gather(pipe(cr, uw), pipe(ur, cw))
    return handle


async def main():
    servers = [await asyncio.start_server(handler(t), "0.0.0.0", int(p)) for p, t in ROUTES.items()]
    await asyncio.gather(*(s.serve_forever() for s in servers))


if __name__ == "__main__":
    asyncio.run(main())
