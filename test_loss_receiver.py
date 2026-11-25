from transport_stub import Transport

transport = Transport()
received = []

try:
    transport.bind(5003)

    print("Receiver listening on port 5003...")
    print("Waiting for messages...")

    while True:
        timeout = 60 if not received else 2
        result = transport.recv(timeout=timeout)

        if result is None:
            break

        peer, data = result
        received.append(data.decode())
        print("Received:", data.decode())

    print("\n--- Receiver Results ---")
    print("Expected messages: 40")
    print("Messages received:", len(received))
    print("Messages lost:", 40 - len(received))
    print(f"Packet loss: {(40 - len(received)) / 40 * 100:.1f}%")

finally:
    transport.close()