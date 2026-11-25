
import sys
import shutil


class CanvasUI:

    WIDTH = 36
    HEIGHT = 20

    COLORS = [
        40,  # Black
        41,  # Red
        42,  # Green
        43,  # Yellow
        44,  # Blue
        45,  # Magenta
        46,  # Cyan
        47   # White
    ]

    def write(self, text):
        sys.stdout.write(text)
        sys.stdout.flush()

    def start(self):
        size = shutil.get_terminal_size()

        if size.columns < 80 or size.lines < 24:
            raise RuntimeError(
                "Terminal must be at least 80 x 24."
            )

        self.write("\x1b[2J\x1b[H\x1b[?25l")

    def draw_cell(self, x, y, color, cursor=False):
        row = y + 1
        col = x * 2 + 1

        background = self.COLORS[color]
        position = f"\x1b[{row};{col}H"

        if cursor:
            cell = f"\x1b[{background}m\x1b[97m[]"
        else:
            cell = f"\x1b[{background}m  "

        self.write(position + cell + "\x1b[0m")

    def draw_canvas(self, canvas, cursor_x, cursor_y):
        for y in range(self.HEIGHT):
            for x in range(self.WIDTH):
                self.draw_cell(
                    x,
                    y,
                    canvas[y][x],
                    x == cursor_x and y == cursor_y
                )

    def draw_controls(self, selected_color):
        controls = (
            "WASD: Move | 0-7: Color | "
            "P: Paint | Q: Quit"
        )

        background = self.COLORS[selected_color]

        self.write(
            "\x1b[21;1H\x1b[2K"
            + controls
            + f" | Color: \x1b[{background}m  \x1b[0m"
        )

    def draw_stats(self, stats):
        status = (
            f"RTT: {stats['rtt_ms']:.1f} ms | "
            f"Resent: {stats['resent']} | "
            f"Dropped: {stats['dropped']}"
        )

        self.write("\x1b[22;1H\x1b[2K" + status)

    def restore(self):
        self.write(
            "\x1b[0m\x1b[?25h\x1b[24;1H\n"
        )


if __name__ == "__main__":
    ui = CanvasUI()

    canvas = [[0] * 36 for _ in range(20)]

    for color in range(8):
        for y in range(4, 10):
            for x in range(color * 4, color * 4 + 4):
                canvas[y][x] = color

    try:
        ui.start()
        ui.draw_canvas(canvas, 0, 0)
        ui.draw_controls(5)

        ui.draw_stats({
            "rtt_ms": 0.0,
            "resent": 0,
            "dropped": 0
        })

        input("\x1b[23;1HPress Enter to exit.")

    finally:
        ui.restore()
