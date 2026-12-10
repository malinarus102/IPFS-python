import cv2

camera = cv2.VideoCapture(0)

if camera.isOpened():
    print("Камера найдена!")
else:
    print("Камера не найдена!")
camera.release()