import cv2
import time
import httpx
IPFS_URL = "http://127.0.0.1:8000"
camera = cv2.VideoCapture(0)

if not camera.isOpened():
    print("Камера не найдена!")
else:
    print("Ожидаем камеру...")
    time.sleep(2)

    success, frame = camera.read()
    if success:
        print("Кадр успешно получен!")

        cv2.imshow("My Camera", frame)
        cv2.waitKey(5000)
        cv2.destroyAllWindows()

        cv2.imwrite("photo.jpg", frame)
        print("Фотография сохранена!")
    else:
        print("Не удалось получить кадр")
camera.release()

def upload_photo():
    with open("photo.jpg", "rb") as photo:
        response = httpx.put(
            f"{IPFS_URL}/files",
            files={"file": ("photo.jpg", photo, "image/jpeg")}
        )

    response.raise_for_status()

    cid = response.json()["cid"]
    print("Фотография загружена в IPFS!")
    print("CID:", cid)
upload_photo()