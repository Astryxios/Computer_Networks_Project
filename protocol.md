
# Shared Canvas Protocol
Version: 1.0

## Overview
A multiplayer terminal-based drawing application.
The host maintains the shared canvas and distributes
cell updates to connected clients.

## Canvas
- Width: 36 columns
- Height: 20 rows
- Coordinates: x = 0-35, y = 0-19
- Colors: 0-7
- Default color: 0

## Message Format
Messages use UTF-8 encoding and pipe-separated fields.
Each message must not exceed 1024 bytes.

## Message Types

JOIN|1
- Client requests to join using protocol version 1.

STATE|colors
- Host sends the complete canvas as 720 color digits.
- Cells are encoded in row-major order.

PAINT|x|y|color
- Client requests to paint a cell.

UPDATE|x|y|color
- Host broadcasts an accepted cell update to all
  joined clients, including the sender.

LEAVE
- Client requests to leave the session.

ERROR|code
- Host reports an invalid request.

## Validation
- Reject invalid coordinates and colors.
- Reject malformed messages.
- Reject unsupported protocol versions.
- Duplicate JOIN requests resend the current STATE.
- Ignore PAINT messages from clients that have left
  or have not joined.

## Synchronization
- The host maintains the authoritative canvas.
- New clients receive the complete canvas.
- Clients redraw only changed cells after initialization.
- Updates are processed in transport delivery order.

## Transport
Communication uses the Transport interface.
The application does not directly access UDP sockets.

## Connection Statistics
Display RTT, retransmissions, and dropped packets
using Transport.stats(peer).

## Disconnects
Remove disconnected peers from the active session.
Clients restore terminal settings before exiting.
