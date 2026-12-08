from fastapi import FastAPI, UploadFile, File, HTTPException
from pathlib import Path
import tempfile

from app.service import upload_file, download_file
app = FastAPI

@app.get("/upload")
def upload(file: UploadFile):
    data = file.read()

    temp = tempfile.NamedTemporaryFile()
    temp.write(await file.read())
    temp_path = Path(temp.name)

    cid = upload_file(temp_path)
    return cid

@app.get("/download")
def download(cid: int):
    try:
        path = "temp_file"
        download_file(cid, path)
        data = open(path).read()
        return data
    except Exception:
        return {"error": "что-то не так"}
    except FileNotFoundError:
        return {"error": "нет файла"}