from app import service

def test_add_to_queue(tmp_path, monkeypatch):
    queue_file = tmp_path / "queue.json"

    monkeypatch.setattr(service, "QUEUE_FILE", queue_file)
    service.save_queue([])

    service.add_to_queue("blocks", "abc123")
    service.add_to_queue("blocks", "abc123")
    service.add_to_queue("manifests", "abc123")

    queue = service.load_queue()
    assert len(queue) == 2
    assert queue[0] == {
        "kind": "blocks",
        "cid": "abc123"
    }
    assert queue[1] == {
        "kind": "manifests",
        "cid": "abc123"
    }

def test_save_load(tmp_path, monkeypatch):
    queue_file = tmp_path / "queue.json"
    monkeypatch.setattr(service, "QUEUE_FILE", queue_file)

    queue = [
        {"kind": "blocks", "cid": "abc123"},
        {"kind": "manifests", "cid": "def456"}
    ]
    service.save_queue(queue)
    loaded_queue = service.load_queue()
    assert loaded_queue == queue

def test_retry_replication(tmp_path, monkeypatch):
    queue_file = tmp_path / "queue.json"
    monkeypatch.setattr(service, "QUEUE_FILE", queue_file)
    monkeypatch.setattr(service, "REPLICA_URL", "http://node2")

    block = b"Hello IPFS"
    cid = service.core.calculate_cid(block)

    fake_data = {"blocks": {cid: block}, "manifests": {}}
    monkeypatch.setattr(
        service.storage,
        "load",
        lambda kind, cid: fake_data[kind].get(cid)
    )
    service.save_queue([
        {"kind": "blocks", "cid": cid}
    ])

    class FakeResponse:
        def raise_for_status(self):
            pass
    def fake_post(url, content):
        assert url == f"http://node2/blocks/{cid}"
        assert content == block
        return FakeResponse()
    monkeypatch.setattr(service.httpx, "post", fake_post)
    service.retry_replication()
    assert service.load_queue() == []

def test_retry_replication_fail(tmp_path, monkeypatch):
    queue_file = tmp_path / "queue.json"
    monkeypatch.setattr(service, "QUEUE_FILE", queue_file)
    monkeypatch.setattr(service, "REPLICA_URL", "http://node2")

    block = b"Hello IPFS"
    cid = service.core.calculate_cid(block)

    fake_data = {"blocks": {cid: block}, "manifests": {}}
    monkeypatch.setattr(
        service.storage,
        "load",
        lambda kind, cid: fake_data[kind].get(cid)
    )
    task = {"kind": "blocks", "cid": cid}
    service.save_queue([task])

    def fake_post(url, content):
        raise service.httpx.ConnectError("Node is unavailable")

    monkeypatch.setattr(service.httpx, "post", fake_post)
    service.retry_replication()
    assert service.load_queue() == [task]

def test_queue_restart(tmp_path, monkeypatch):
    queue_file = tmp_path / "queue.json"
    monkeypatch.setattr(service, "QUEUE_FILE", queue_file)

    tasks = [
        {"kind": "blocks", "cid": "abc123"},
        {"kind": "manifests", "cid": "def456"}
    ]
    service.save_queue(tasks)
    loaded_queue = service.load_queue()

    assert loaded_queue == tasks