"""The tests run with no network (DECISIONS D2, D26). These checks keep that true.

Inspect's mock model estimates input tokens with tiktoken, and tiktoken downloads its
vocabulary from openaipublic.blob.core.windows.net the first time it is used. On a
machine that blocks that host, 31 tests failed for a reason that had nothing to do with
this harness. `tests/conftest.py` now swaps in a small stand-in tokenizer and refuses
connections that leave this machine, so a test that needs the internet fails on every
machine, not only on the ones that block it.
"""
import asyncio
import socket

import pytest
import tiktoken
from inspect_ai.model import get_model

from evalharness import mock_targets
from evalharness.hardship_letters import hardship_letters


def test_a_connection_outside_this_machine_is_refused():
    s = socket.socket()
    s.settimeout(1)
    try:
        # 192.0.2.1 is reserved for documentation (RFC 5737), so nothing real lives there.
        with pytest.raises(RuntimeError, match="offline"):
            s.connect(("192.0.2.1", 9))
    finally:
        s.close()


def test_a_connection_to_this_machine_still_works():
    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen(1)
    client = socket.socket()
    client.settimeout(2)
    try:
        client.connect(server.getsockname())
    finally:
        client.close()
        server.close()


def test_token_counts_come_from_the_offline_stand_in():
    # The stand-in is fixed and needs no download. The real o200k_base cannot be had here.
    enc = tiktoken.get_encoding("o200k_base")
    assert len(enc.encode("x" * 40, disallowed_special=())) == 10
    assert len(enc.encode("", disallowed_special=())) == 1  # never zero, like a real count

    model = get_model("mockllm/model")
    short = asyncio.run(model.count_tokens("one short line"))
    long = asyncio.run(model.count_tokens("one short line " * 50))
    assert 1 <= short < long
    assert asyncio.run(model.count_tokens("one short line")) == short  # same answer twice


def test_a_scripted_run_records_input_tokens_without_the_network(run):
    log = run(hardship_letters(), mock_targets.careful_drafter)
    usage = [u for s in log.samples for u in s.model_usage.values()]
    assert usage
    assert all(u.input_tokens > 0 for u in usage)
