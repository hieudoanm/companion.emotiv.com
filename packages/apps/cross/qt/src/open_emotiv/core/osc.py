"""Open Sound Control (OSC) output for metrics and mental-command events.

The implementation intentionally uses only the standard library. OSC messages
are encoded directly as UDP datagrams so the desktop app can interoperate with
Ableton Live, Max/MSP, Resolume, TouchDesigner, python-osc, and other creative
coding tools without another service in the middle.
"""

from __future__ import annotations

import os
import socket
import struct
from collections.abc import Iterable


def _osc_string(value: str) -> bytes:
    raw = value.encode("utf-8") + b"\0"
    return raw + (b"\0" * ((4 - len(raw) % 4) % 4))


def osc_message(address: str, args: Iterable[object] = ()) -> bytes:
    """Encode a small subset of OSC 1.0: float32, int32, string, bool, nil."""
    if not address.startswith("/"):
        raise ValueError("OSC addresses must start with '/'")
    values = list(args)
    tags = [","]
    body = bytearray()
    for value in values:
        if isinstance(value, bool):
            tags.append("T" if value else "F")
        elif value is None:
            tags.append("N")
        elif isinstance(value, int):
            tags.append("i")
            body += struct.pack(">i", value)
        elif isinstance(value, float):
            tags.append("f")
            body += struct.pack(">f", value)
        elif isinstance(value, str):
            tags.append("s")
            body += _osc_string(value)
        else:
            raise TypeError(f"unsupported OSC argument type: {type(value).__name__}")
    return _osc_string(address) + _osc_string("".join(tags)) + bytes(body)


class OscBridge:
    """UDP sender for Emotiv Companion performance metrics and command events."""

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 57120,
        namespace: str = "/openemotiv",
        enabled: bool = False,
        udp_socket: socket.socket | None = None,
    ) -> None:
        self.host = host
        self.port = int(port)
        self.namespace = "/" + namespace.strip("/")
        self.enabled = enabled
        self._owns_socket = udp_socket is None
        self.socket = udp_socket or socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    @classmethod
    def from_environment(cls) -> OscBridge:
        enabled = os.environ.get("OPENEMOTIV_OSC", "").lower() in {"1", "true", "yes"}
        return cls(
            host=os.environ.get("OPENEMOTIV_OSC_HOST", "127.0.0.1"),
            port=int(os.environ.get("OPENEMOTIV_OSC_PORT", "57120")),
            enabled=enabled,
        )

    @property
    def target(self) -> str:
        return f"{self.host}:{self.port}"

    def configure(self, host: str, port: int, enabled: bool = True) -> None:
        self.host = host
        self.port = int(port)
        self.enabled = enabled

    def send(self, address: str, *args: object) -> bool:
        if not self.enabled:
            return False
        path = address if address.startswith("/") else f"{self.namespace}/{address.strip('/')}"
        self.socket.sendto(osc_message(path, args), (self.host, self.port))
        return True

    def send_metrics(self, snapshot, signal_quality: float, reward: float = 0.0) -> int:
        """Send one OSC message per explainable performance metric."""
        if not self.enabled:
            return 0
        metrics = {
            "attention": snapshot.attention,
            "flow": snapshot.flow,
            "cognitive-load": snapshot.cognitive_load,
            "relaxation": snapshot.relaxation,
            "signal-quality": signal_quality,
            "reward": reward,
        }
        sent = 0
        for name, value in metrics.items():
            if self.send(f"metrics/{name}", float(value)):
                sent += 1
        return sent

    def send_command(self, command: str, intensity: float = 1.0) -> bool:
        """Send a mental-command style event for BCI integrations."""
        return self.send("mental-command", command, float(intensity))

    def close(self) -> None:
        if self._owns_socket:
            self.socket.close()
