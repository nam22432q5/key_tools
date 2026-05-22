import os
import uuid
import hashlib
import base64
import tkinter as tk
from tkinter import messagebox
from datetime import datetime

from Crypto.Cipher import AES
import firebase_admin
from firebase_admin import credentials, db

LOCAL_KEY_FILE = "local_license.dat"
SECRET = "KEYTOOLS_SECRET_2025_PRO_VERSION"

# =====================================
# KEY ẨN - NHÚNG SẴN VÀO CODE
# =====================================
EMBEDDED_KEY = "IWY69J46fU5JgxDV"  # <-- Thay bằng key thật trên Firebase

serviceAccountKey = {

}


# =====================================
# AES - giữ nguyên
# =====================================
def get_aes_key():
    return hashlib.sha256(SECRET.encode()).digest()

def encrypt_data(text):
    key = get_aes_key()
    cipher = AES.new(key, AES.MODE_EAX)
    ciphertext, tag = cipher.encrypt_and_digest(text.encode())
    return base64.b64encode(cipher.nonce + tag + ciphertext).decode()

def decrypt_data(raw):
    try:
        raw = base64.b64decode(raw)
        key = get_aes_key()
        nonce = raw[:16]
        tag = raw[16:32]
        ciphertext = raw[32:]
        cipher = AES.new(key, AES.MODE_EAX, nonce=nonce)
        text = cipher.decrypt_and_verify(ciphertext, tag)
        return text.decode()
    except:
        return None

# =====================================
# LOCAL HWID CACHE
# =====================================
def save_local_hwid(hwid):
    encrypted = encrypt_data(hwid)
    open(LOCAL_KEY_FILE, "w").write(encrypted)

def load_local_hwid():
    if not os.path.exists(LOCAL_KEY_FILE):
        return None
    try:
        raw = open(LOCAL_KEY_FILE, "r").read()
        return decrypt_data(raw)
    except:
        return None

# =====================================
# HWID - ĐỌC NHIỀU THÔNG SỐ MÁY
# =====================================
def get_hwid():
    """
    Kết hợp nhiều thông số phần cứng để tạo HWID khó giả mạo:
    - MAC address
    - Hostname
    - CPU info (nếu có)
    - Disk serial (nếu có)
    """
    parts = []

    # MAC address
    parts.append(str(uuid.getnode()))

    # Hostname
    import socket
    parts.append(socket.gethostname())

    # CPU info (Windows)
    try:
        import subprocess
        cpu = subprocess.check_output(
            "wmic cpu get ProcessorId", shell=True
        ).decode().split("\n")[1].strip()
        parts.append(cpu)
    except:
        pass

    # Disk serial (Windows)
    try:
        import subprocess
        disk = subprocess.check_output(
            "wmic diskdrive get SerialNumber", shell=True
        ).decode().split("\n")[1].strip()
        parts.append(disk)
    except:
        pass

    combined = "|".join(parts)
    return hashlib.sha256(combined.encode()).hexdigest()

# =====================================
# FIREBASE INIT
# =====================================
def init_firebase():
    if not firebase_admin._apps:
        cred = credentials.Certificate(serviceAccountKey)
        firebase_admin.initialize_app(cred, {
            "databaseURL": "https://key-tools-default-rtdb.firebaseio.com/"
        })

# =====================================
# KIỂM TRA KEY + HWID TRÊN FIREBASE
# =====================================
def check_key_firebase(key, hwid):
    ref = db.reference(f"licenses/{key}")
    data = ref.get()

    if not data:
        return (False, "KEY không tồn tại!")

    if data.get("role") != "user":
        return (False, "KEY không hợp lệ!")

    if data.get("status") != "active":
        return (False, "Phần mềm đã bị khóa!")

    exp = data.get("expires", "").strip()[:10]
    try:
        exp_date = datetime.strptime(exp, "%Y-%m-%d")
    except:
        return (False, "Ngày hết hạn không hợp lệ!")

    if exp_date < datetime.now():
        return (False, "Phần mềm đã hết hạn!")

    stored_hwid = data.get("hwid", "")

    if stored_hwid == "":
        # Lần đầu chạy -> ghi HWID của máy này vào Firebase
        db.reference(f"licenses/{key}/hwid").set(hwid)
    else:
        if stored_hwid != hwid:
            return (False, "Phần mềm chỉ chạy được trên máy đã đăng ký!")

    return (True, data)

# =====================================
# THÔNG BÁO LỖI VÀ THOÁT
# =====================================
def show_error_and_exit(msg):
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror("Không thể khởi động", msg)
    root.destroy()
    exit(1)

# =====================================
# VERIFY LICENSE (HÀM CHÍNH - KHÔNG CẦN NHẬP KEY)
# =====================================
# =====================================
# VERIFY LICENSE - KHÔNG CÓ FILE LOCAL
# =====================================
def verify_license():
    try:
        init_firebase()
    except Exception as e:
        show_error_and_exit(f"Không thể kết nối máy chủ!\n{e}")
        return False

    hwid = get_hwid()

    ok, result = check_key_firebase(EMBEDDED_KEY, hwid)

    if not ok:
        show_error_and_exit(result)
        return False

    return True