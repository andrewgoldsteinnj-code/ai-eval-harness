import socket

import pytest
from inspect_ai import eval as inspect_eval
from inspect_ai.model import get_model

THIS_MACHINE = {"127.0.0.1", "::1", "localhost"}


class OfflineEncoding:
    """Stand-in for tiktoken's o200k_base: one token for every 4 characters, never zero.

    Inspect's mock model estimates input tokens with tiktoken, and tiktoken downloads its
    vocabulary from openaipublic.blob.core.windows.net on first use. These tests check the
    harness, not a tokenizer, so they use this instead and run the same with or without a
    network (DECISIONS D26). Counts from it are estimates: compare them, never assert them.
    """

    def encode(self, text, **_):
        return [0] * max(1, -(-len(text) // 4))


@pytest.fixture(autouse=True)
def offline_tokenizer(monkeypatch):
    try:
        import tiktoken
    except ImportError:  # nothing to download if the package is not there
        return
    monkeypatch.setattr(tiktoken, "get_encoding", lambda name: OfflineEncoding())


@pytest.fixture(autouse=True)
def no_outside_network(monkeypatch):
    """Refuse any connection that leaves this machine, so a test that needs the internet
    fails everywhere and not only where the host is blocked. Loopback and Unix sockets work."""
    real_connect = socket.socket.connect

    def connect(self, address):
        host = address[0] if isinstance(address, tuple) else None
        if host is not None and host not in THIS_MACHINE:
            raise RuntimeError(f"tests run offline (DECISIONS D26): refused a connection to {host}")
        return real_connect(self, address)

    monkeypatch.setattr(socket.socket, "connect", connect)


@pytest.fixture
def run(tmp_path):
    """Run a task against a scripted mock model. No network, no API key, no cost."""

    def _run(task, mock):
        [log] = inspect_eval(
            task,
            model=get_model("mockllm/model", custom_outputs=mock),
            log_dir=str(tmp_path),
            display="none",
        )
        assert log.status == "success", log.error
        return log

    return _run
