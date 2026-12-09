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