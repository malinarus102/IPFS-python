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
        cv2.waitKey(0)
        cv2.destroyAllWindows()

        cv2.imwrite("photo.jpg", frame)
        print("Фотография сохранена!")
    else:
        print("Не удалось получить кадр")
camera.release()