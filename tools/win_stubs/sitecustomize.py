"""Contournement Windows limité à la paire de sockets de la boucle asyncio.

pytest-socket bloque socket.socket, mais asyncio sur Windows utilise
socket.socketpair() pour son self-pipe, ce qui échoue car Python retombe sur
AF_INET. On capture la vraie classe socket avant le blocage et on ne recrée que
cette paire locale. Les connexions réseau des tests restent bloquées.
"""

from __future__ import annotations

import socket as _socket

_REAL_SOCKET = _socket.socket
_REAL_SOCKETPAIR = _socket.socketpair


def _socketpair(family=None, type=_socket.SOCK_STREAM, proto=0):
    if family is None:
        family = _socket.AF_INET if not hasattr(_socket, "AF_UNIX") else _socket.AF_UNIX
    if family != _socket.AF_INET:
        return _REAL_SOCKETPAIR(family, type, proto)

    listener = _REAL_SOCKET(_socket.AF_INET, _socket.SOCK_STREAM, proto)
    try:
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        client = _REAL_SOCKET(_socket.AF_INET, _socket.SOCK_STREAM, proto)
        client.setblocking(False)
        try:
            client.connect(listener.getsockname())
        except BlockingIOError:
            pass
        fd, _ = listener._accept()
        server = _REAL_SOCKET(listener.family, listener.type, listener.proto, fileno=fd)
        return server, client
    finally:
        listener.close()


_socket.socketpair = _socketpair
