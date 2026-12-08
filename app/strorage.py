from pathlib import Path
import os

data = Path("/data")

def save(kind, cid, Data):
    folder = data / kind
    folder.mkdir(parents=True, exist_ok=True)
    file = folder / cid
    file.write_bytes(Data)

def load(kind, cid):
    file = data / kind / cid
    if file.exists():
        return file.read_bytes()
    return None