from fastapi import FastAPI, UploadFile, File, HTTPException
from pathlib import Path
import tempfile
from fastapi.responses import Response
from app.service import upload_file, download_file
app = FastAPI()

@app.get("/")
def home():
    return {"message": "Mini IPFS is running!"}

@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    data = await file.read()
    with tempfile.NamedTemporaryFile(delete=False) as temp:
        temp.write(data)
        temp_path = Path(temp.name)
    cid = upload_file(temp_path)
    temp_path.unlink()

    return {"cid": cid}

@app.get("/download/{cid}")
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
