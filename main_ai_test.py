import cv2
import numpy as np
import time
from database import tao_database, luu_vi_pham
import os
from telegram_alert import gui_canh_bao
from threading import Thread
from ultralytics import YOLO
import paho.mqtt.client as mqtt

# ==================================================
# 1. CAU HINH HE THONG
# ==================================================

MQTT_BROKER = "broker.hivemq.com"
MQTT_PORT = 1883
MQTT_TOPIC_ALARM = "doan/anhtot/alarm"

MODEL_PATH = "best.pt"
CONF_THRESHOLD = 0.25
IMG_SIZE = 416

WINDOW_NAME = "HETHONG_GIAM_SAT_AIoT"

# Camera USB
CAMERA_SOURCE = 0

# ==================================================
# 2. KHOI TAO MO HINH YOLO
# ==================================================

model = YOLO(MODEL_PATH)
tao_database()

IMAGE_DIR = "/home/pi/AIoT/images"
os.makedirs(IMAGE_DIR, exist_ok=True)

print("Cac lop nhan dien:", model.names)

# ==================================================
# 3. KHOI TAO MQTT
# ==================================================

client = mqtt.Client()
mqtt_connected = False

def on_connect(client, userdata, flags, rc):
    global mqtt_connected
    mqtt_connected = (rc == 0)

    if mqtt_connected:
        print("Da ket noi MQTT Broker!")
    else:
        print("Ket noi MQTT that bai:", rc)

def on_disconnect(client, userdata, rc):
    global mqtt_connected
    mqtt_connected = False
    print("MQTT mat ket noi!")

client.on_connect = on_connect
client.on_disconnect = on_disconnect

try:
    client.connect(MQTT_BROKER, MQTT_PORT, 60)
    client.loop_start()
except Exception as e:
    print("Loi MQTT:", e)

# ==================================================
# 4. THIET LAP VUNG CAM BANG CHUOT
# ==================================================

points = []
ZONE_POLYGON = np.empty((0, 2), dtype=np.int32)

def mouse_callback(event, x, y, flags, param):
    global points, ZONE_POLYGON

    # Chuot trai: chon 4 diem
    if event == cv2.EVENT_LBUTTONDOWN:

        if len(points) < 4:
            points.append((x, y))
            print("Da chon diem:", x, y)

        if len(points) == 4:
            ZONE_POLYGON = np.array(
                points, dtype=np.int32
            )
            print("Da thiet lap vung cam!")

    # Chuot phai: xoa vung cam
    elif event == cv2.EVENT_RBUTTONDOWN:

        points = []
        ZONE_POLYGON = np.empty(
            (0, 2), dtype=np.int32
        )

        print("Da xoa vung cam!")

# ==================================================
# 5. HAM KIEM TRA DO BAO HO THUOC NGUOI
# ==================================================

def belongs_to_person(obj, person):
    x1, y1, x2, y2 = obj[:4]
    px1, py1, px2, py2 = person[:4]

    center_x = (x1 + x2) / 2
    center_y = (y1 + y2) / 2

    return (
        px1 <= center_x <= px2
        and py1 <= center_y <= py2
    )
# ==================================================
# 6. MO CAMERA
# ==================================================

cap = cv2.VideoCapture(
    CAMERA_SOURCE, cv2.CAP_V4L2
)

if not cap.isOpened():
    print("LOI: Khong mo duoc Camera!")
    client.loop_stop()
    raise SystemExit

cv2.namedWindow(WINDOW_NAME)
cv2.setMouseCallback(
    WINDOW_NAME, mouse_callback
)

print("Camera da san sang!")
print("Chuot trai: chon 4 goc vung cam")
print("Chuot phai: xoa vung cam")
print("Nhan Q de thoat")

# ==================================================
# 7. BIEN DIEU KHIEN CANH BAO
# ==================================================

last_alarm = None
last_send_time = 0
MQTT_INTERVAL = 5
last_save_time = 0
SAVE_INTERVAL = 10

# ==================================================
# 8. VONG LAP GIAM SAT
# ==================================================

try:
    while True:

        ret, frame = cap.read()

        if not ret:
            print("Khong doc duoc Camera!")
            break

        # ------------------------------------------
        # NHAN DIEN YOLO
        # ------------------------------------------

        results = model.predict(
            frame,
            conf=CONF_THRESHOLD,
            imgsz=IMG_SIZE,
            verbose=False
        )

        persons = []
        helmets = []
        vests = []

        for result in results:

            for box in result.boxes:

                x1, y1, x2, y2 = map(
                    int, box.xyxy[0]
                )

                cls_id = int(box.cls[0])
                class_name = model.names[cls_id]
                conf = float(box.conf[0])

                obj = (
                    x1, y1, x2, y2,
                    class_name, conf
                )

                if class_name == "person":
                    persons.append(obj)

                elif class_name in [
                    "helmet", "no-helmet"
                ]:
                    helmets.append(obj)

                elif class_name in [
                    "vest", "no-vest"
                ]:
                    vests.append(obj)
            # ------------------------------------------
        # KIEM TRA VI PHAM TUNG NGUOI
        # ------------------------------------------

        is_violation = False
        violation_messages = []

        for person in persons:

            px1, py1, px2, py2 = person[:4]

            foot_x = (px1 + px2) // 2
            foot_y = py2

            # Kiem tra vung cam
            in_zone = False

            if len(ZONE_POLYGON) >= 3:

                in_zone = cv2.pointPolygonTest(
                    ZONE_POLYGON,
                    (foot_x, foot_y),
                    False
                ) >= 0

            # Tim mu va ao thuoc nguoi
            person_helmets = [
                h for h in helmets
                if belongs_to_person(h, person)
            ]

            person_vests = [
                v for v in vests
                if belongs_to_person(v, person)
            ]

            has_helmet = any(
                h[4] == "helmet"
                for h in person_helmets
            )

            no_helmet = any(
                h[4] == "no-helmet"
                for h in person_helmets
            )

            has_vest = any(
                v[4] == "vest"
                for v in person_vests
            )

            no_vest = any(
                v[4] == "no-vest"
                for v in person_vests
            )

            errors = []

            if in_zone:
                errors.append("VUNG CAM")

            if no_helmet and not has_helmet:
                errors.append("THIEU MU")

            if no_vest and not has_vest:
                errors.append("THIEU AO")

            if len(errors) > 0:

                is_violation = True
                violation_messages.extend(errors)

                color = (0, 0, 255)

                label = " | ".join(errors)

            else:

                color = (0, 255, 0)
                label = "AN TOAN"

            # Ve khung nguoi
            cv2.rectangle(
                frame,
                (px1, py1),
                (px2, py2),
                color,
                2
            )

            cv2.putText(
                frame,
                label,
                (px1, max(py1 - 10, 20)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                color,
                2
            )

        # ------------------------------------------
        # HIEN THI NHAN MU VA AO
        # ------------------------------------------

        for obj in helmets + vests:

            x1, y1, x2, y2, name, conf = obj

            if name in ["no-helmet", "no-vest"]:
                color = (0, 165, 255)
            else:
                color = (0, 255, 0)

            cv2.rectangle(
                frame,
                (x1, y1),
                (x2, y2),
                color,
                1
            )

            cv2.putText(
                frame,
                f"{name} {conf:.2f}",
                (x1, max(y1 - 5, 15)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.4,
                color,
                1
            )
        # ------------------------------------------
        # VE VUNG CAM
        # ------------------------------------------

        zone_color = (
            (0, 0, 255)
            if is_violation
            else (0, 255, 255)
        )

        if len(points) >= 2:

            polygon = np.array(
                points, dtype=np.int32
            )

            cv2.polylines(
                frame,
                [polygon],
                len(points) == 4,
                zone_color,
                2
            )

        for x, y in points:

            cv2.circle(
                frame,
                (x, y),
                5,
                (255, 0, 0),
                -1
            )
        
        # ------------------------------------------
        # LUU VI PHAM VA ANH MINH CHUNG
        # ------------------------------------------

        current_time = time.time()

        if is_violation and current_time - last_save_time >= SAVE_INTERVAL:

            # Lay danh sach loai vi pham
            loai_vi_pham = ", ".join(
                sorted(set(violation_messages))
            )

            # Tao ten anh theo thoi gian
            ten_anh = time.strftime(
                "vi_pham_%Y%m%d_%H%M%S.jpg"
            )

            duong_dan_anh = os.path.join(
                IMAGE_DIR, ten_anh
            )

            # Luu anh camera co khung nhan dien
            saved = cv2.imwrite(duong_dan_anh, frame)

            if saved:
                luu_vi_pham(
                    loai_vi_pham,
                    "ON",
                    duong_dan_anh
                )

                last_save_time = current_time

                # Gui Telegram o luong rieng
                Thread(
                    target=gui_canh_bao,
                    args=(loai_vi_pham, duong_dan_anh),
                    daemon=True
                ).start()

                print("DA LUU VA GUI CANH BAO:", loai_vi_pham)
            else:
                print("LOI: Khong luu duoc anh minh chung")

        # ------------------------------------------
        # GUI CANH BAO MQTT
        # ------------------------------------------

        alarm = "ON" if is_violation else "OFF"

        current_time = time.time()

        if mqtt_connected:

            if (
                alarm != last_alarm
                or current_time - last_send_time
                >= MQTT_INTERVAL
            ):

                info = client.publish(
                    MQTT_TOPIC_ALARM,
                    alarm
                )

                if info.rc == mqtt.MQTT_ERR_SUCCESS:
                    last_alarm = alarm
                    last_send_time = current_time
                    print("MQTT:", alarm)

        # ------------------------------------------
        # HIEN THI TRANG THAI
        # ------------------------------------------

        status_color = (
            (0, 0, 255)
            if is_violation
            else (0, 255, 0)
        )

        cv2.putText(
            frame,
            "ALARM: " + alarm,
            (15, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            status_color,
            2
        )

        cv2.putText(
            frame,
            "LEFT: SELECT 4 POINTS | RIGHT: RESET",
            (15, frame.shape[0] - 15),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            (255, 255, 255),
            1
        )

        cv2.imshow(WINDOW_NAME, frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

finally:

    if mqtt_connected:
        client.publish(
            MQTT_TOPIC_ALARM, "OFF"
        )
        time.sleep(0.2)

    cap.release()
    cv2.destroyAllWindows()

    client.loop_stop()
    client.disconnect()

    print("Da dung he thong!")
