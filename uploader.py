import cv2

camera = cv2.VideoCapture(0)

if not camera.isOpened():
    print("Камера не найдена!")
else:
    success, frame = camera.read()
    if success:
        print("Кадр успешно получен!")
        print("Размер кадра:", frame.shape)
    else:
        print("Не удалось получить кадр")
camera.release()