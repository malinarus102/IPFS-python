from pathlib import Path
from app import core, storage

def upload_file(file_path):
    file = Path(file_path)
    data = file.read_bytes()
    chunks = core.split_chunks(data)
    chunk_hranilishe = []
    for chunk in chunks:
        cid = core.calculate_cid(chunk)
        storage.save("blocks", cid, chunk)

    chunk_hranilishe.append(cid)
    manifest = core.create_manifest(
        file.name,
        len(data),
        chunk_hranilishe
    )
    manifest_cid = core.calculate_cid(manifest)
    storage.save("manifests", manifest_cid, manifest)

    return manifest_cid

def download_file(manifest_cid, output_path):
    manifest = storage.load("manifests", manifest_cid)
