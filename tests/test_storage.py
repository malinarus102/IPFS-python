import app.storage as storage


def test_save_and_load(tmp_path):
    storage.DATA = tmp_path
    data = b"Hello!"
    cid = "test123"
    storage.save("blocks", cid, data)
    result = storage.load("blocks", cid)
    assert result == data

def test_load_missing_file(tmp_path):
    storage.DATA = tmp_path
    result = storage.load("blocks", "unknown")
    assert result is None


def test_save_creates_folder(tmp_path):
    storage.DATA = tmp_path
    data = b"Hello"
    cid = "test456"
    storage.save("manifests", cid, data)

    assert (tmp_path / "manifests" / cid).exists()
