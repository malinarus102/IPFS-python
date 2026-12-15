import cv2
import httpx
import hashlib
from pathlib import Path
NODE_URL = "http://localhost:8000"


def main():
    camera = cv2.VideoCapture(0)

    if not camera.isOpened():
        raise RuntimeError("Не удалось открыть веб-камеру")

    print("Камера открыта. Нажми ПРОБЕЛ, чтобы сделать фото.")
    print("Нажми ESC, чтобы выйти.")
    photo = None
    while True:
        success, frame = camera.read()
        if not success:
            break
        cv2.imshow("IPFS Camera", frame)
        key = cv2.waitKey(1) & 0xFF
        if key == 32:
            photo = frame.copy()
            break
        if key == 27:
            break
    camera.release()
    cv2.destroyAllWindows()
    if photo is None:
        print("Фотография не сделана.")
        return
    photo_path = Path("camera_photo.jpg")
    cv2.imwrite(str(photo_path), photo)
    print(f"Фото сохранено: {photo_path}")

    with photo_path.open("rb") as file:
        response = httpx.put(
            f"{NODE_URL}/files",
            files={
                "file": (
                    photo_path.name,
                    file,
                    "image/jpeg"
                )
            },
            timeout=60
        )

    response.raise_for_status()
    cid = response.json()["cid"]

    print(f"Фото загружено в IPFS. CID: {cid}")
    download_response = httpx.get(
        f"{NODE_URL}/files/{cid}",
        timeout=60
    )
    download_response.raise_for_status()
    downloaded = download_response.content
    original = photo_path.read_bytes()
    original_hash = hashlib.sha256(original).hexdigest()
    downloaded_hash = hashlib.sha256(downloaded).hexdigest()

    assert original_hash == downloaded_hash, "Файлы не совпадают!"

    Path("downloaded_photo.jpg").write_bytes(downloaded)
    print("Фотография успешно скачана!")
    print("Хеши совпадают!")
    print("Тест камеры пройден!")

if __name__ == "__main__":
    main()
