
import os
import requests
from datetime import datetime

# Cau hinh Telegram
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

def gui_canh_bao(loai_vi_pham, duong_dan_anh=None):

    if not BOT_TOKEN or not CHAT_ID:
        print("Chua cau hinh Telegram Token/Chat ID")
        return False

    thoi_gian = datetime.now().strftime(
        "%d/%m/%Y %H:%M:%S"
    )

    noi_dung = (
        "CANH BAO AN TOAN LAO DONG\n\n"
        f"Vi pham: {loai_vi_pham}\n"
        f"Thoi gian: {thoi_gian}\n"
        "Nguon: Camera Raspberry Pi\n\n"
        "Vui long kiem tra khu vuc giam sat!"
    )

    try:
        if duong_dan_anh and os.path.isfile(duong_dan_anh):

            url = (
                f"https://api.telegram.org/"
                f"bot{BOT_TOKEN}/sendPhoto"
            )

            with open(duong_dan_anh, "rb") as anh:
                response = requests.post(
                    url,
                    data={
                        "chat_id": CHAT_ID,
                        "caption": noi_dung
                    },
                    files={"photo": anh},
                    timeout=15
                )

        else:
            url = (
                f"https://api.telegram.org/"
                f"bot{BOT_TOKEN}/sendMessage"
            )

            response = requests.post(
                url,
                data={
                    "chat_id": CHAT_ID,
                    "text": noi_dung
                },
                timeout=15
            )

        response.raise_for_status()

        ket_qua = response.json()

        if ket_qua.get("ok"):
            print("Da gui canh bao Telegram!")
            return True

        print("Telegram loi:", ket_qua)
        return False

    except requests.RequestException as e:
        print("Loi gui Telegram:", e)
        return False


if __name__ == "__main__":
    gui_canh_bao("KIEM TRA HE THONG")
