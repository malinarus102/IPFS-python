import hashlib, json

chunk_size = 256 * 1024


def split_chunks(data: bytes, size: int = chunk_size) -> list[bytes]:
    chunks = []

    for i in range(0, len(data), size):
        chunk = data[i:i + size]
        chunks.append(chunk)

    return chunks


def calculate_cid(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def create_manifest(filename:str, size:int, chunk_cid:list[str]) -> bytes:
    manifest = {
        "filename": filename,
        "size": size,
        "chunk_cid": chunk_cid
    }

    return json.dumps(manifest, sort_keys=True).encode()

def assemble(manifest: dict, get_block) -> bytes:
    chunks = []
    for cid in manifest['chunk_cid']:
        block = get_block(cid)
        if calculate_cid(block) != cid:
            raise ValueError("Файл повреждён cid неверный")
        chunks.append(block)
    data = b''.join(chunks)
    if len(data) != manifest['size']:
        raise ValueError("Файл повреждён неверный размер")

    return data