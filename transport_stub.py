
import socket
import os
import random
import time
from collections import deque


class Transport:

    def __init__(self):
        self.sock = socket.socket(
            socket.AF_INET, socket.SOCK_DGRAM
        )
        self.connections = {}
        self.next_peer = 1
        self.pending = deque()

        self.loss = float(
            os.getenv("TRANSPORT_LOSS", "0")
        )
        self.delay = float(
            os.getenv("TRANSPORT_DELAY", "0")
        )

    def bind(self, port):
        self.sock.bind(("0.0.0.0", port))

    def connect(self, host, port):
        address = (socket.gethostbyname(host), port)
        return self.register_peer(address)

    def register_peer(self, address):
        for peer, saved_address in self.connections.items():
            if saved_address == address:
                return peer

        peer = self.next_peer
        self.next_peer += 1
        self.connections[peer] = address
        return peer

    def flush_pending(self):
        now = time.monotonic()

        while self.pending and self.pending[0][0] <= now:
            _, address, data = self.pending.popleft()
            self.sock.sendto(data, address)

    def send(self, peer, data):
        if len(data) > 1024:
            raise ValueError("Message exceeds 1024 bytes")

        address = self.connections[peer]

        if random.random() >= self.loss:
            due = time.monotonic() + self.delay / 1000
            self.pending.append((due, address, data))

        self.flush_pending()

    def recv(self, timeout=None):
        deadline = (
            None if timeout is None
            else time.monotonic() + timeout
        )

        while True:
            self.flush_pending()

            remaining = (
                None if deadline is None
                else max(0, deadline - time.monotonic())
            )

            wait = remaining

            if self.pending:
                until_send = max(
                    0, self.pending[0][0] - time.monotonic()
                )
                wait = (
                    until_send if wait is None
                    else min(wait, until_send)
                )

            self.sock.settimeout(wait)

            try:
                data, address = self.sock.recvfrom(65535)
                peer = self.register_peer(address)
                return peer, data

            except (socket.timeout, BlockingIOError):
                self.flush_pending()

                if deadline is not None:
                    if time.monotonic() >= deadline:
                        return None

    def peers(self):
        return list(self.connections.keys())

    def close(self, peer=None):
        if peer is None:
            self.connections.clear()
            self.pending.clear()
            self.sock.close()
        else:
            address = self.connections.pop(peer, None)
            self.pending = deque(
                item for item in self.pending
                if item[1] != address
            )

    def stats(self, peer):
        return {
            "rtt_ms": self.delay * 2,
            "sent": 0,
            "received": 0,
            "resent": 0,
            "dropped": 0
        }


if __name__ == "__main__":
    transport = Transport()
    transport.bind(0)

    print("Transport stub initialized successfully.")
    print("Connected peers:", transport.peers())
    print("Statistics:", transport.stats(None))

    transport.close()
    print("Transport closed successfully.")
