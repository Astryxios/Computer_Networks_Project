import os

from transport_stub import Transport

os.environ["TRANSPORT_LOSS"] = "0.1"
os.environ["TRANSPORT_DELAY"] = "0"

host = Transport()
client = Transport()

try:
    host.bind(5001)
    peer = client.connect("127.0.0.1", 5001)

    sent = 40
    received = []

    print("Sending 40 messages with 10% packet loss...")

    for i in range(sent):
        client.send(peer, f"Message {i + 1}".encode())

    while True:
        result = host.recv(timeout=0.5)

        if result is None:
            break

        _, data = result
        received.append(data.decode())
        print("Received:", data.decode())

    lost = sent - len(received)

    print("\n--- Test Results ---")
    print("Messages sent:", sent)
    print("Messages received:", len(received))
    print("Messages lost:", lost)
    print(f"Actual packet loss: {lost / sent * 100:.1f}%")

finally:
    client.close()
    host.close()