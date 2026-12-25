"""Protocol-level acceptance test for the Geo-Terminal.

Starts the terminal in loopback-server mode and talks to it with an independent
Python implementation of the V2.1 frame codec.  This checks both directions:
the terminal's 0x0200 encoding and its decoding/ACK of a platform command.
"""
from __future__ import annotations

import socket
import struct
import time

from app_harness import ROOT, GeoApp

FLAG = 0x7E
ESC = 0x7D
DIGITS = "091111222201"


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def bcd(digits: str) -> bytes:
    if len(digits) == 11:
        digits = "0" + digits
    assert len(digits) == 12 and digits.isdigit()
    return bytes(int(digits[i : i + 2], 16) for i in range(0, 12, 2))


def prot_frame(msg_id: int, seq: int, body: bytes = b"", identity: str = DIGITS) -> bytes:
    raw = struct.pack(">HH", msg_id, len(body))
    raw += bcd(identity) + bcd(identity)
    raw += struct.pack(">H", seq)
    raw += b"\x00\x00\x00\x00"
    raw += body
    checksum = 0
    for b in raw:
        checksum ^= b
    raw += bytes([checksum])
    escaped = bytearray()
    for b in raw:
        if b == FLAG:
            escaped += bytes([ESC, 0x02])
        elif b == ESC:
            escaped += bytes([ESC, 0x01])
        else:
            escaped.append(b)
    return bytes([FLAG]) + bytes(escaped) + bytes([FLAG])


def unescape(raw: bytes) -> bytes:
    out = bytearray()
    i = 0
    while i < len(raw):
        if raw[i] == ESC:
            assert i + 1 < len(raw), "dangling escape"
            if raw[i + 1] == 0x01:
                out.append(ESC)
            elif raw[i + 1] == 0x02:
                out.append(FLAG)
            else:
                raise AssertionError(f"bad escape 0x{raw[i + 1]:02X}")
            i += 2
        else:
            out.append(raw[i])
            i += 1
    return bytes(out)


def decode(frame: bytes) -> tuple[int, int, bytes]:
    assert frame[0] == FLAG and frame[-1] == FLAG
    raw = unescape(frame[1:-1])
    assert len(raw) >= 23
    msg_id, attr = struct.unpack(">HH", raw[:4])
    body_len = attr & 0x03FF
    assert (attr & 0xFC00) == 0
    assert len(raw) == 22 + body_len + 1
    checksum = 0
    for b in raw[:-1]:
        checksum ^= b
    assert checksum == raw[-1], f"checksum 0x{checksum:02X} != 0x{raw[-1]:02X}"
    # identity fields are BCD; enough to prove the header is intact
    assert raw[4:16] == bcd(DIGITS) * 2
    seq = struct.unpack(">H", raw[16:18])[0]
    return msg_id, seq, raw[22:-1]


class Stream:
    def __init__(self, sock: socket.socket):
        self.sock = sock
        self.buf = bytearray()

    def next_frame(self, timeout: float = 5.0) -> bytes:
        deadline = time.time() + timeout
        while time.time() < deadline:
            start = self.buf.find(b"\x7e")
            if start >= 0:
                end = self.buf.find(b"\x7e", start + 1)
                if end >= 0:
                    frame = bytes(self.buf[start : end + 1])
                    del self.buf[: end + 1]
                    return frame
                if start:
                    del self.buf[:start]
            self.sock.settimeout(0.2)
            try:
                chunk = self.sock.recv(4096)
            except socket.timeout:
                continue
            if not chunk:
                raise AssertionError("peer closed the connection")
            self.buf += chunk
        raise AssertionError("timed out waiting for a frame")


def connect(port: int) -> socket.socket:
    deadline = time.time() + 5
    while True:
        try:
            return socket.create_connection(("127.0.0.1", port), timeout=1)
        except OSError:
            if time.time() > deadline:
                raise
            time.sleep(0.1)


def main() -> None:
    port = find_free_port()
    device = GeoApp(
        [
            "--role", "device", "--net", "server", "--port", str(port),
            "--hal", "sim", "--gps", "sim", "--pos-interval-ms", "600",
            "--heartbeat-interval-ms", "600",
        ],
        "protocol-device",
    )
    sock = None
    try:
        device.wait_for("程序已启动", 8)
        sock = connect(port)
        stream = Stream(sock)

        msg_id, seq, body = decode(stream.next_frame())
        assert msg_id == 0x0200, f"expected 0x0200, got 0x{msg_id:04X}"
        assert seq > 0
        assert len(body) >= 28, "position body too short"
        alarm, status, lat, lon, alt, speed, direction = struct.unpack(
            ">IIiiHHH", body[:22]
        )
        assert alarm == 0, f"unexpected alarm bits 0x{alarm:08X}"
        assert abs(lat / 1_000_000 - 38.04) < 0.2
        assert abs(lon / 1_000_000 - 114.5) < 0.3
        assert alt > 0 and speed >= 0
        assert all((b >> 4) <= 9 and (b & 0x0F) <= 9 for b in body[22:28]), "bad BCD time"

        # Parse the extended items: 0x01/4 mileage and 0xE1/2 temperature.
        items = {}
        p = 28
        while p < len(body):
            assert p + 2 <= len(body)
            item_id, item_len = body[p], body[p + 1]
            assert p + 2 + item_len <= len(body)
            items[item_id] = body[p + 2 : p + 2 + item_len]
            p += 2 + item_len
        assert p == len(body), "bad extended item length"
        assert set(items) == {0x01, 0xE1}, f"extended items: {set(items)}"
        mileage = struct.unpack(">I", items[0x01])[0]
        temp = struct.unpack(">h", items[0xE1])[0]
        assert mileage >= 0
        assert temp == 450

        # Platform acknowledges the terminal's general response message.
        stream.sock.sendall(prot_frame(0x8001, 600, struct.pack(">HHB", seq, 0x0200, 0)))
        device.wait_for("平台通用应答: resp_seq=" + str(seq), 5)

        # A crafted 0x8811 command must be parsed, applied and ACKed with 0x0001.
        stream.sock.sendall(prot_frame(0x8811, 777, b"\x01"))
        deadline = time.time() + 5
        while True:
            frame = stream.next_frame(max(0.1, deadline - time.time()))
            msg_id, rseq, rbody = decode(frame)
            if msg_id == 0x0001:
                break
        assert rseq > 0
        resp_seq, resp_id, result = struct.unpack(">HHB", rbody[:5])
        assert (resp_seq, resp_id, result) == (777, 0x8811, 0)
        device.wait_for("平台控制: 箱门报警=开", 5)

        print("PASS test_protocol: 0x0200 encode + 0x8811 decode/ACK")
    finally:
        results = ROOT / "results"
        results.mkdir(exist_ok=True)
        device.save(results / "protocol_device.log")
        if sock is not None:
            sock.close()
        device.stop()


if __name__ == "__main__":
    main()
