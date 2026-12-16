from fastapi import FastAPI, UploadFile, File, HTTPException, Request
from pathlib import Path
import tempfile
import asyncio
from fastapi.responses import Response
from app.service import upload_file, download_file, retry_replication
from app import storage, service
from app.core import calculate_cid
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(replication_worker())
    yield
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass

app = FastAPI(lifespan=lifespan)

replication_task = None
async def replication_worker():
    while True:
        if service.IPFS_PEER:
            await asyncio.to_thread(retry_replication)
        await asyncio.sleep(30)

@app.get("/")
def home():
    return {"message": "Mini IPFS is running!"}

@app.put("/files")
async def upload(file: UploadFile = File(...)):
    data = await file.read()
    with tempfile.NamedTemporaryFile(delete=False) as temp:
        temp.write(data)
        temp_path = Path(temp.name)
    cid = upload_file(temp_path)
    temp_path.unlink()

    return {"cid": cid}

@app.get("/files/{cid}")
def download(cid: str):
    try:
        path = Path("temp_file")
        download_file(cid, path)
        data = path.read_bytes()
        path.unlink()

        return Response(
            content=data,
            media_type="application/octet-stream",
            headers={
                "Content-Disposition": 'attachment; filename="downloaded_file"'
            }
        )

    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Нет файла")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/blocks/{cid}")
def get_block(cid: str):
    data = storage.load("blocks", cid)
    if data is None:
        raise HTTPException(status_code=404, detail="Не найдено")
    return Response(
        content=data,
        media_type="application/octet-stream"
    )

@app.get("/manifests/{cid}")
def get_manifest(cid: str):
    data = storage.load("manifests", cid)

    if data is None:
        raise HTTPException(status_code=404, detail="Манифест не найден")
    return Response(
        content=data,
        media_type="application/octet-stream"
    )

@app.post("/blocks/{cid}")
async def receive_block(cid: str, request: Request):
    data = await request.body()
    if calculate_cid(data) != cid:
        raise HTTPException(status_code=400, detail="Неверный CID")
    storage.save("blocks", cid, data)
    return {"message": "Block saved", "cid": cid}

@app.post("/manifests/{cid}")
async def receive_manifest(cid: str, request: Request):
    data = await request.body()
    calculated_cid = calculate_cid(data)

    if calculated_cid != cid:
        raise HTTPException(
            status_code=400,
            detail="Неверный CID манифеста"
        )
    storage.save("manifests", cid, data)
    return {"message": "Manifest saved", "cid": cid}

@app.post("/retry-replication")
def retry():
    if not service.IPFS_PEER:
        raise HTTPException(
            status_code=400,
            detail="Адрес напарника не настроен (IPFS_PEER)"
        )
    retry_replication()
    return {"message": "Повторная репликация завершена"}