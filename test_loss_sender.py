import os

from transport_stub import Transport

os.environ["TRANSPORT_LOSS"] = "0.1"
os.environ["TRANSPORT_DELAY"] = "0"

transport = Transport()

try:
    peer = transport.connect("127.0.0.1", 5003)

    print("Sending 40 messages...")

    for i in range(40):
        message = f"Message {i + 1}"
        transport.send(peer, message.encode())
        print("Sent:", message)

    print("\nFinished sending 40 messages.")

finally:
    transport.close()