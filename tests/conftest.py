import os
import socket

import pytest

# Run Qt without a visible window (also works on CI machines without a screen).
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture
def no_sockets(monkeypatch):
    """Fail the test if anything tries to use the network."""

    def refuse(*args, **kwargs):
        raise AssertionError("network access attempted")

    monkeypatch.setattr(socket, "socket", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)
