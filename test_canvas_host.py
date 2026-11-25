
from transport_stub import Transport


def main():
    transport = Transport()
    transport.bind(5000)

    canvas = [0] * 720
    clients = set()

    print("Test canvas host running on port 5000.")
    print("Waiting for clients...")

    try:
        while True:
            received = transport.recv(timeout=0.05)

            if received is None:
                continue

            peer, data = received

            try:
                message = data.decode("utf-8")
            except UnicodeDecodeError:
                transport.send(peer, b"ERROR|INVALID_ENCODING")
                continue

            parts = message.split("|")

            if message == "JOIN|1":
                clients.add(peer)

                state = "".join(str(cell) for cell in canvas)

                transport.send(
                    peer,
                    f"STATE|{state}".encode("utf-8")
                )

                print(f"Client {peer} joined.")

            elif parts[0] == "PAINT":

                if peer not in clients:
                    continue

                try:
                    if len(parts) != 4:
                        raise ValueError

                    x = int(parts[1])
                    y = int(parts[2])
                    color = int(parts[3])

                    if not (
                        0 <= x < 36
                        and 0 <= y < 20
                        and 0 <= color <= 7
                    ):
                        raise ValueError

                except ValueError:
                    transport.send(peer, b"ERROR|INVALID_PAINT")
                    continue

                canvas[y * 36 + x] = color

                update = (
                    f"UPDATE|{x}|{y}|{color}"
                    .encode("utf-8")
                )

                for client in clients:
                    transport.send(client, update)

                print(
                    f"Client {peer} painted "
                    f"({x}, {y}) with color {color}"
                )

            elif message == "LEAVE":
                clients.discard(peer)
                transport.close(peer)

                print(f"Client {peer} left.")

            else:
                transport.send(peer, b"ERROR|INVALID_MESSAGE")

    finally:
        transport.close()


if __name__ == "__main__":
    main()
