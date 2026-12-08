from pathlib import Path
import os

DATA = Path(os.getenv("DATA_DIR", "data"))

def save(kind, cid, data):
    folder = DATA / kind
    folder.mkdir(parents=True, exist_ok=True)
    file = folder / cid
    file.write_bytes(data)

def load(kind, cid):
    file = DATA / kind / cid
    if file.exists():
        return file.read_bytes()
    return None