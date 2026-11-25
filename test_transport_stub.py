
from transport_stub import Transport


def test_transport():
    host = Transport()
    client = Transport()

    try:
        host.bind(5000)

        host_peer = client.connect("127.0.0.1", 5000)

        # Test client-to-host communication
        client.send(host_peer, b"JOIN|1")

        received = host.recv(timeout=1)

        assert received is not None, "Host received nothing"

        client_peer, data = received

        assert data == b"JOIN|1"

        print("PASS: Client sent JOIN to host")

        # Test host-to-client communication
        host.send(client_peer, b"STATE|" + b"0" * 720)

        received = client.recv(timeout=1)

        assert received is not None, "Client received nothing"

        peer, data = received

        assert data == b"STATE|" + b"0" * 720

        print("PASS: Host sent canvas state to client")

        # Test painting request
        client.send(host_peer, b"PAINT|1|2|5")

        received = host.recv(timeout=1)

        assert received is not None
        assert received[1] == b"PAINT|1|2|5"

        print("PASS: Host received paint request")

        # Test canvas update
        host.send(client_peer, b"UPDATE|1|2|5")

        received = client.recv(timeout=1)

        assert received is not None
        assert received[1] == b"UPDATE|1|2|5"

        print("PASS: Client received canvas update")

        # Test timeout
        assert client.recv(timeout=0.05) is None

        print("PASS: Receive timeout works")

        print("\nAll transport communication tests passed!")

    finally:
        client.close()
        host.close()


if __name__ == "__main__":
    test_transport()
