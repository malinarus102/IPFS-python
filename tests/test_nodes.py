import json
from app.api import app
from fastapi.testclient import TestClient
from app import storage, service

def fake_storage(monkeypatch):
    node1_data = {"blocks": {}, "manifests": {}}
    node2_data = {"blocks": {}, "manifests": {}}
    current_data = {"value": node1_data}

    def fake_save(kind, cid, data):
        current_data["value"][kind][cid] = data
    def fake_load(kind, cid):
        return current_data["value"][kind].get(cid)
    monkeypatch.setattr(storage, "save", fake_save)
    monkeypatch.setattr(storage, "load", fake_load)

    return node1_data, node2_data, current_data

def test1(monkeypatch):
    node1_data, node2_data, current_data = fake_storage(monkeypatch)
    node1 = TestClient(app)
    node2 = TestClient(app)
    current_data["value"] = node1_data

    upload_response = node1.put(
        "/files",
        files={"file": ("test.txt", b"Hello world", "text/plain")}
    )
    assert upload_response.status_code == 200
    cid = upload_response.json()["cid"]
    current_data["value"] = node2_data
    monkeypatch.setattr(service, "IPFS_PEER", "http://node1")

    def request_node1(url, *args, **kwargs):
        old_data = current_data["value"]
        try:
            current_data["value"] = node1_data
            path = url.replace("http://node1", "")
            return node1.get(path)
        finally:
            current_data["value"] = old_data

    monkeypatch.setattr(service.httpx, "get", request_node1)
    download_response = node2.get(f"/files/{cid}")

    assert download_response.status_code == 200
    assert download_response.content == b"Hello world"
    manifest = json.loads(node2_data["manifests"][cid])

    for block_cid in manifest["chunk_cid"]:
        assert block_cid in node2_data["blocks"]
    monkeypatch.setattr(service, "IPFS_PEER", None)
    offline_response = node2.get(f"/files/{cid}")

    assert offline_response.status_code == 200
    assert offline_response.content == b"Hello world"

def test2(monkeypatch):
    node1_data, node2_data, current_data = fake_storage(monkeypatch)

    node1 = TestClient(app)
    node2 = TestClient(app)

    current_data["value"] = node1_data
    monkeypatch.setattr(
        service, "REPLICA_URL", "http://node2", raising=False
    )
    def send_to_node2(url, *args, **kwargs):
        old_data = current_data["value"]
        try:
            current_data["value"] = node2_data
            path = url.replace("http://node2", "")
            return node2.post(
                path,
                content=kwargs.get("content")
            )
        finally:
            current_data["value"] = old_data
    monkeypatch.setattr(service.httpx, "post", send_to_node2)
    upload_response = node1.put(
        "/files",
        files={"file": ("test.txt", b"Hello replication!", "text/plain")}
    )

    assert upload_response.status_code == 200
    cid = upload_response.json()["cid"]

    assert cid in node2_data["manifests"]
    manifest = json.loads(node2_data["manifests"][cid])
    for block_cid in manifest["chunk_cid"]:
        assert block_cid in node2_data["blocks"]

def test3(monkeypatch):
    node1_data, node2_data, current_data = fake_storage(monkeypatch)
    current_data["value"] = node1_data

    cid = "abc123"
    corrupted_data = b"this is corrupted data"
    response = TestClient(app).post(
        f"/blocks/{cid}",
        content=corrupted_data
    )
    assert response.status_code == 400
    assert storage.load("blocks", cid) is None