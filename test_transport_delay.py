import os
import time

from transport_stub import Transport

os.environ["TRANSPORT_LOSS"] = "0"
os.environ["TRANSPORT_DELAY"] = "100"

host = Transport()
client = Transport()

try:
    host.bind(5002)
    peer = client.connect("127.0.0.1", 5002)

    print("Testing 100 ms one-way delay...")

    start = time.monotonic()

    client.send(peer, b"PING")

    client.recv(timeout=0.15)

    result = host.recv(timeout=1)

    if result is None:
        raise RuntimeError("Host did not receive PING")

    host_peer, data = result

    print("Host received:", data.decode())

    host.send(host_peer, b"PONG")

    host.recv(timeout=0.15)

    result = client.recv(timeout=1)

    if result is None:
        raise RuntimeError("Client did not receive PONG")

    elapsed = (time.monotonic() - start) * 1000

    print("Client received:", result[1].decode())

    print("\n--- Test Results ---")
    print("Configured one-way delay: 100 ms")
    print("Expected minimum RTT: 200 ms")
    print(f"Elapsed test time: {elapsed:.1f} ms")
    print("Stub statistics:", client.stats(peer))

finally:
    client.close()
    host.close()