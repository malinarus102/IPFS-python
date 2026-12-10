import pytest
import app.storage as storage
from app import service
from app.service import upload_file, download_file


def test_upload_and_download(tmp_path):
    storage.DATA = tmp_path / "data"

    original_file = tmp_path / "test.txt"
    restored_file = tmp_path / "restored.txt"

    original_file.write_bytes(b"Hello IPFS!")

    cid = upload_file(original_file)

    download_file(cid, restored_file)

    assert original_file.read_bytes() == restored_file.read_bytes()

def test_manifest_corrupted(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DATA", tmp_path)
    cid = "abc123"
    storage.save("manifests", cid, b"corrupted data")

    with pytest.raises(ValueError, match="Манифест повреждён"):
        service.get_manifest(cid)

def test_corrupted_manifest_peer(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DATA", tmp_path)
    monkeypatch.setattr(service, "IPFS_PEER", "http://fake-node")

    class FakeResponse:
        status_code = 200
        content = b"corrupted data"
        def raise_for_status(self):
            pass
    def fake_get(url):
        return FakeResponse()
    monkeypatch.setattr(service.httpx, "get", fake_get)
    cid = "abc123"

    with pytest.raises(ValueError, match="Манифест повреждён"):
        service.get_manifest(cid)

    assert storage.load("manifests", cid) is None