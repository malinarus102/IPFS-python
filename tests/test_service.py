import app.storage as storage
from app.service import upload_file, download_file


def test_upload_and_download(tmp_path):
    storage.DATA = tmp_path / "data"

    original_file = tmp_path / "test.txt"
    restored_file = tmp_path / "restored.txt"

    original_file.write_bytes(b"Hello IPFS!")

    cid = upload_file(original_file)

    download_file(cid, restored_file)

    assert original_file.read_bytes() == restored_file.read_bytes()