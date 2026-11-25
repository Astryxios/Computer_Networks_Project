
import os
import sys
import argparse

from transport_stub import Transport
from canvas_ui import CanvasUI

if os.name == "nt":
    import msvcrt
else:
    import select
    import termios
    import tty


class CanvasClient:

    WIDTH = 36
    HEIGHT = 20

    def __init__(self):
        self.canvas = [
            [0] * self.WIDTH
            for _ in range(self.HEIGHT)
        ]

        self.cursor_x = 0
        self.cursor_y = 0
        self.selected_color = 1

        self.transport = Transport()
        self.host_peer = None

        self.ui = CanvasUI()
        self.ui_active = False
        self.last_stats = None

    def connect(self, host, port):
        self.host_peer = self.transport.connect(
            host, port
        )

        self.transport.send(
            self.host_peer, b"JOIN|1"
        )

        received = self.transport.recv(timeout=3)

        if received is None:
            print("Connection timed out.")
            return False

        peer, data = received

        if peer != self.host_peer:
            return False

        if not data.startswith(b"STATE|"):
            print("Invalid response from host.")
            return False

        return self.handle_message(data)

    def handle_message(self, data):
        try:
            message = data.decode("utf-8")
            parts = message.split("|")

            if parts[0] == "STATE":
                if len(parts) != 2:
                    return False

                state = parts[1]

                if len(state) != self.WIDTH * self.HEIGHT:
                    return False

                if any(c not in "01234567" for c in state):
                    return False

                for y in range(self.HEIGHT):
                    for x in range(self.WIDTH):
                        color = int(
                            state[y * self.WIDTH + x]
                        )

                        if self.canvas[y][x] != color:
                            self.canvas[y][x] = color

                            if self.ui_active:
                                self.redraw_cell(x, y)

                return True

            elif parts[0] == "UPDATE":
                if len(parts) != 4:
                    return False

                x = int(parts[1])
                y = int(parts[2])
                color = int(parts[3])

                if not (
                    0 <= x < self.WIDTH
                    and 0 <= y < self.HEIGHT
                    and 0 <= color <= 7
                ):
                    return False

                if self.canvas[y][x] != color:
                    self.canvas[y][x] = color

                    if self.ui_active:
                        self.redraw_cell(x, y)

                return True

        except (ValueError, UnicodeDecodeError):
            return False

        return False

    def redraw_cell(self, x, y):
        self.ui.draw_cell(
            x,
            y,
            self.canvas[y][x],
            x == self.cursor_x
            and y == self.cursor_y
        )

    def move_cursor(self, direction):
        old_x = self.cursor_x
        old_y = self.cursor_y

        if direction == "w":
            self.cursor_y = max(
                0, self.cursor_y - 1
            )

        elif direction == "s":
            self.cursor_y = min(
                self.HEIGHT - 1,
                self.cursor_y + 1
            )

        elif direction == "a":
            self.cursor_x = max(
                0, self.cursor_x - 1
            )

        elif direction == "d":
            self.cursor_x = min(
                self.WIDTH - 1,
                self.cursor_x + 1
            )

        if (old_x, old_y) != (
            self.cursor_x, self.cursor_y
        ):
            self.redraw_cell(old_x, old_y)

            self.redraw_cell(
                self.cursor_x,
                self.cursor_y
            )

    def select_color(self, color):
        if 0 <= color <= 7:
            if color != self.selected_color:
                self.selected_color = color
                self.ui.draw_controls(color)

    def paint(self):
        message = (
            f"PAINT|{self.cursor_x}|"
            f"{self.cursor_y}|{self.selected_color}"
        )

        self.transport.send(
            self.host_peer,
            message.encode("utf-8")
        )

    def read_key(self):
        if os.name == "nt":
            if msvcrt.kbhit():
                key = msvcrt.getwch()

                if key in ("\x00", "\xe0"):
                    msvcrt.getwch()
                    return None

                return key.lower()

        else:
            ready, _, _ = select.select(
                [sys.stdin], [], [], 0
            )

            if ready:
                return os.read(
                    sys.stdin.fileno(), 1
                ).decode(
                    "utf-8", errors="ignore"
                ).lower()

        return None

    def update_stats(self):
        stats = self.transport.stats(
            self.host_peer
        )

        current = (
            stats["rtt_ms"],
            stats["resent"],
            stats["dropped"]
        )

        if current != self.last_stats:
            self.ui.draw_stats(stats)
            self.last_stats = current

    def run(self, host, port):
        old_terminal = None
        connected = False

        try:
            if not sys.stdin.isatty():
                print("Run this program in a terminal.")
                return

            if not self.connect(host, port):
                return

            connected = True

            self.ui.start()
            self.ui_active = True

            if os.name != "nt":
                fd = sys.stdin.fileno()

                old_terminal = termios.tcgetattr(fd)
                tty.setraw(fd)

            self.ui.draw_canvas(
                self.canvas,
                self.cursor_x,
                self.cursor_y
            )

            self.ui.draw_controls(
                self.selected_color
            )

            self.update_stats()

            while True:
                key = self.read_key()

                if key in ("q", "\x03"):
                    break

                elif key in ("w", "a", "s", "d"):
                    self.move_cursor(key)

                elif key is not None and key in (
                    "0", "1", "2", "3",
                    "4", "5", "6", "7"
                ):
                    self.select_color(int(key))

                elif key == "p":
                    self.paint()

                received = self.transport.recv(
                    timeout=0.05
                )

                if received is not None:
                    peer, data = received

                    if peer == self.host_peer:
                        self.handle_message(data)

                if self.host_peer not in self.transport.peers():
                    break

                self.update_stats()

        finally:
            try:
                if connected:
                    if self.host_peer in self.transport.peers():
                        self.transport.send(
                            self.host_peer, b"LEAVE"
                        )
            finally:
                try:
                    self.transport.close()
                finally:
                    if old_terminal is not None:
                        termios.tcsetattr(
                            sys.stdin.fileno(),
                            termios.TCSADRAIN,
                            old_terminal
                        )

                    if self.ui_active:
                        self.ui.restore()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "host",
        nargs="?",
        default="127.0.0.1"
    )

    parser.add_argument(
        "port",
        nargs="?",
        type=int,
        default=5000
    )

    args = parser.parse_args()

    client = CanvasClient()
    client.run(args.host, args.port)
