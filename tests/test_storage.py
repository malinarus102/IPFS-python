import pytest
import app.storage as storage

def test_save_and_load():
    data = b"Hello!"
    cid = "test123"
    storage.save("blocks", cid, data)
    result = storage.load("blocks", cid)
    assert result == data

def test_load_missing_data():
    result = storage.load("blocks", "unknown_cid")
    assert result is None

def test_save_manifest():
    data = b'{"filename": "test.txt"}'
    cid = "test_manifest_456"
    storage.save("manifests", cid, data)
    result = storage.load("manifests", cid)
    assert result == data

def test_invalid_storage_type():
    with pytest.raises(ValueError):
        storage.save("unknown", "test123", b"Hello")
