import json
from pathlib import Path
from app import core, storage
import httpx
import os

IPFS_PEER = os.getenv("IPFS_PEER")
REPLICA_URL = os.getenv("REPLICA_URL")
QUEUE_FILE = Path("replication_queue.json")

def load_queue():
    if not QUEUE_FILE.exists():
        return []
    with open(QUEUE_FILE, "r", encoding="utf-8") as file:
        return json.load(file)

def save_queue(queue):
    with open(QUEUE_FILE, "w", encoding="utf-8") as file:
        json.dump(queue, file, ensure_ascii=False, indent=4)

def add_to_queue(kind, cid):
    queue = load_queue()
    for task in queue:
        if task["kind"] == kind and task["cid"] == cid:
            return
    queue.append({
        "kind": kind,
        "cid": cid
    })

    save_queue(queue)

def upload_file(file_path):
    file = Path(file_path)
    data = file.read_bytes()
    chunks = core.split_chunks(data)
    chunk_hranilishe = []
    for chunk in chunks:
        cid = core.calculate_cid(chunk)
        storage.save("blocks", cid, chunk)
        replicate_block(cid, chunk)
        chunk_hranilishe.append(cid)
    manifest = core.create_manifest(
        file.name,
        len(data),
        chunk_hranilishe
    )
    manifest_cid = core.calculate_cid(manifest)
    storage.save("manifests", manifest_cid, manifest)
    replicate_manifest(manifest_cid, manifest)

    return manifest_cid

def download_file(manifest_cid, output_path):
    manifest = get_manifest(manifest_cid)
    manifest = json.loads(manifest)
    data = core.assemble(manifest, get_block)
    Path(output_path).write_bytes(data)
    return output_path

def get_manifest(cid):
    manifest = storage.load("manifests", cid)
    if manifest is None:
        if IPFS_PEER is None:
            raise FileNotFoundError("Манифест не найден")
        response = httpx.get(f"{IPFS_PEER}/manifests/{cid}")
        if response.status_code == 404:
            raise FileNotFoundError("Манифест не найден")

        response.raise_for_status()
        manifest = response.content

    if core.calculate_cid(manifest) != cid:
        raise ValueError("Манифест повреждён")
    storage.save("manifests", cid, manifest)

    return manifest

def get_block(cid):
    block = storage.load("blocks", cid)
    if block is not None:
        return block
    if IPFS_PEER is None:
        raise FileNotFoundError("Блок не найден")
    response = httpx.get(f"{IPFS_PEER}/blocks/{cid}")

    if response.status_code == 404:
        raise FileNotFoundError("Блок не найден")
    response.raise_for_status()
    block = response.content

    if core.calculate_cid(block) != cid:
        raise ValueError("Блок повреждён")
    storage.save("blocks", cid, block)

    return block

def replicate_block(cid, block):
    if REPLICA_URL is None:
        return
    try:
        response = httpx.post(
            f"{REPLICA_URL}/blocks/{cid}",
            content=block
        )
        response.raise_for_status()
    except httpx.HTTPError as e:
        print(f"Не удалось отправить блок {cid}: {e}")
        add_to_queue("blocks", cid)

def replicate_manifest(cid, manifest):
    if REPLICA_URL is None:
        return
    try:
        response = httpx.post(
            f"{REPLICA_URL}/manifests/{cid}",
            content=manifest
        )
        response.raise_for_status()
    except httpx.HTTPError as e:
        print(f"Не удалось отправить манифест {cid}: {e}")
        add_to_queue("manifests", cid)

def retry_replication():
    queue = load_queue()
    remaining = []

    for task in queue:
        kind = task["kind"]
        cid = task["cid"]
        data = storage.load(kind, cid)
        if data is None:
            continue
        try:
            response = httpx.post(
                f"{REPLICA_URL}/{kind}/{cid}",
                content=data
            )
            response.raise_for_status()
            print(f"Успешно отправлено: {kind}/{cid}")
        except httpx.HTTPError as e:
            print(f"Повторная отправка не удалась: {cid}: {e}")
            remaining.append(task)
    save_queue(remaining)
