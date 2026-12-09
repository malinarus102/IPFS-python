import pytest
from app import core
from app.core import (
    split_chunks,
    calculate_cid,
    create_manifest,
    assemble
)


def test_split_chunks():
    data = b"abcdefgh"

    chunks = split_chunks(data, 3)

    assert chunks == [b"abc", b"def", b"gh"]


def test_compute_cid():
    data = b"hello"

    cid = calculate_cid(data)

    assert cid == calculate_cid(b"hello")
    assert cid != calculate_cid(b"world")


def test_build_manifest():
    manifest = create_manifest("test.txt", 5, ["abc", "def"])

    assert b'"filename": "test.txt"' in manifest
    assert b'"size": 5' in manifest
    assert b'"chunk_cid": ["abc", "def"]' in manifest

def test_assemble():
    block1 = b"Hello "
    block2 = b"World!"

    cid1 = calculate_cid(block1)
    cid2 = calculate_cid(block2)

    blocks = {
        cid1: block1,
        cid2: block2
    }

    manifest = {
        "chunk_cid": [cid1, cid2],
        "size": len(block1) + len(block2)
    }

    result = assemble(manifest, blocks.get)

    assert result == b"Hello World!"

def test_assemble_corrupted_block():
    original = b"Hello"
    cid = calculate_cid(original)

    manifest = {
        "chunk_cid": [cid]
    }

    def get_block(cid):
        return b"Wrong data"

    try:
        assemble(manifest, get_block)
        assert False, "Ожидалась ошибка"
    except ValueError:
        pass

def test_assemble_wrong_file_size():
    manifest = {
        "filename": "test.txt",
        "size": 100,
        "chunk_cid": []
    }

    with pytest.raises(ValueError, match="неверный размер"):
        core.assemble(manifest, lambda cid: None)