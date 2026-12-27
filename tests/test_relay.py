import json
from concurrent.futures import ProcessPoolExecutor

import pytest

from panepeer.core import Relay


def writer(root, n):
    client = Relay(str(n), root)
    client.call("register", name=f"sender{n}")
    for i in range(8):
        client.call("send", to="reader", message=f"{n}/{i}")


def claim(root, n, key):
    client = Relay(str(n), root)
    client.call("register", name=f"claim{n}")
    try:
        client.call("task_claim", id=key)
        return n
    except ValueError as e:
        assert "taken" in str(e)
        return None


def test_concurrent_writers_and_reader(tmp_path):
    reader = Relay("in", tmp_path)
    reader.call("register", name="reader")
    seen = set()
    with ProcessPoolExecutor(4) as pool:
        futures = [pool.submit(writer, tmp_path, n) for n in range(6)]
        while True:
            batch = reader.call("inbox")
            if not batch and all(f.done() for f in futures):
                for future in futures:
                    future.result()
                if not reader.call("inbox"):
                    break
            for item in batch:
                assert item["message"] not in seen
                seen.add(item["message"])
                reader.call("ack", id=item["id"])
    assert seen == {f"{n}/{i}" for n in range(6) for i in range(8)}
    assert len((tmp_path / "mail-reader.jsonl").read_bytes().splitlines()) == 96


def test_race(tmp_path):
    client = Relay("author", tmp_path)
    client.call("register", name="author")
    key = client.call("task_add", title="Check docs")["id"]
    with ProcessPoolExecutor(4) as pool:
        winners = [
            n for n in pool.map(claim, [tmp_path] * 8, range(8), [key] * 8) if n is not None
        ]
    assert len(winners) == 1
    with pytest.raises(ValueError):
        client.call("task_done", id=key)
    Relay(str(winners[0]), tmp_path).call("task_done", id=key)
    assert client.call("task_list")[0]["status"] == "done"


def test_expiry(tmp_path):
    now = [0]
    a, b = [Relay(k, tmp_path, clock=lambda: now[0]) for k in "ab"]
    a.call("register", name="dev")
    with pytest.raises(ValueError):
        b.call("register", name="dev")
    now[0] = 250
    assert a.call("whoami")["name"] == "dev"
    now[0] = 310
    assert b.call("list") == ["dev"]
    now[0] = 551
    assert b.call("list") == []
    assert json.loads((tmp_path / "sessions.json").read_text()) == {}
    b.call("register", name="dev")
    assert a.call("whoami")["name"] is None


@pytest.mark.parametrize("name", ["", "../victim", "A", "a\n", "x" * 49, "c:d", "foo bar"])
def test_paths(tmp_path, name):
    with pytest.raises(ValueError):
        Relay("test", tmp_path).call("register", name=name)


def test_limits_and_broadcast(tmp_path):
    a, b, c = [Relay(k, tmp_path) for k in "abc"]
    for r, n in zip([a, b, c], "abc"):
        r.call("register", name=n)
    with pytest.raises(ValueError):
        a.call("broadcast", message="é" * 4097)
    assert a.call("broadcast", message="é" * 4096)["to"] == ["b", "c"]
    assert a.call("inbox") == []
    assert b.call("inbox") == c.call("inbox")
    for _ in range(29):
        a.call("broadcast", message="ok")
    with pytest.raises(ValueError, match="60"):
        a.call("send", to="c", message="hi")
