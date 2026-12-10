import json
from app.api import app
from fastapi.testclient import TestClient
from app import storage, service

def test1(tmp_path, monkeypatch):
    node1_data = tmp_path / "node1"
    node2_data = tmp_path / "node2"

    node1 = TestClient(app)
    node2 = TestClient(app)
    monkeypatch.setattr(storage, "DATA", node1_data)

    upload_response = node1.put(
        "/files",
        files={"file": ("test.txt", b"Hello world", "text/plain")}
    )
    assert upload_response.status_code == 200
    cid = upload_response.json()["cid"]

    monkeypatch.setattr(storage, "DATA", node2_data)
    monkeypatch.setattr(service, "IPFS_PEER", "http://node1")

    def request_node1(url, *args, **kwargs):
        old_data = storage.DATA
        try:
            storage.DATA = node1_data
            path = url.replace("http://node1", "")
            return node1.get(path)
        finally:
            storage.DATA = old_data

    monkeypatch.setattr(service.httpx, "get", request_node1)
    download_response = node2.get(f"/files/{cid}")

    assert download_response.status_code == 200
    assert download_response.content == b"Hello world"

    manifest_path = node2_data / "manifests" / cid
    assert manifest_path.exists()

    manifest = json.loads(manifest_path.read_bytes())

    for block_cid in manifest["chunk_cid"]:
        assert (node2_data / "blocks" / block_cid).exists()

    monkeypatch.setattr(service, "IPFS_PEER", None)
    offline_response = node2.get(f"/files/{cid}")

    assert offline_response.status_code == 200
    assert offline_response.content == b"Hello world"

def test2(tmp_path, monkeypatch):
    node1_data = tmp_path / "node1"
    node2_data = tmp_path / "node2"

    node1 = TestClient(app)
    node2 = TestClient(app)

    monkeypatch.setattr(storage, "DATA", node1_data)
    monkeypatch.setattr(
        service, "REPLICA_URL", "http://node2", raising=False
    )
    def send_to_node2(url, *args, **kwargs):
        old_data = storage.DATA

        try:
            storage.DATA = node2_data
            path = url.replace("http://node2", "")
            return node2.post(
                path,
                content=kwargs.get("content")
            )
        finally:
            storage.DATA = old_data
    monkeypatch.setattr(service.httpx, "post", send_to_node2)
    upload_response = node1.put(
        "/files",
        files={"file": ("test.txt", b"Hello replication!", "text/plain")}
    )

    assert upload_response.status_code == 200
    cid = upload_response.json()["cid"]

    manifest_path = node2_data / "manifests" / cid
    assert manifest_path.exists()
    manifest = json.loads(manifest_path.read_bytes())

    for block_cid in manifest["chunk_cid"]:
        block_path = node2_data / "blocks" / block_cid
        assert block_path.exists()

def test3(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DATA", tmp_path)

    cid = "abc123"
    corrupted_data = b"this is corrupted data"

    response = TestClient(app).post(
        f"/blocks/{cid}",
        content=corrupted_data
    )
    assert response.status_code == 400
    assert storage.load("blocks", cid) is None