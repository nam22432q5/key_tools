import tkinter as tk
from tkinter import messagebox, ttk
from tkcalendar import DateEntry  # Cần cài: pip install tkcalendar
import firebase_admin
from firebase_admin import credentials, db
import secrets
import string
from datetime import datetime, timedelta


# ==========================================================
#   FIREBASE INIT
# ==========================================================
cred = credentials.Certificate("serviceAccountKey.json")
firebase_admin.initialize_app(cred, {
    "databaseURL": "https://key-tools-default-rtdb.firebaseio.com/"
})


# ==========================================================
#   RANDOM KEY GENERATOR
# ==========================================================
def generate_key(length=16):
    chars = string.ascii_letters + string.digits
    return ''.join(secrets.choice(chars) for _ in range(length))


# ==========================================================
#   LOAD ALL KEYS
# ==========================================================
def load_keys():
    data = db.reference("licenses").get()
    return data if data else {}


class KeyManagerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🔑 KEY MANAGER PRO 2025")
        self.root.geometry("1280x850")
        self.root.minsize(1200, 700)
        self.root.configure(bg="#f0f0f0")
        
        self.selected_key = None
        self.selected_data = None
        
        self.setup_ui()
        self.refresh_table()
    
    def setup_ui(self):
        # Header
        header = tk.Frame(self.root, bg="#2c3e50", height=60)
        header.pack(fill=tk.X)
        header.pack_propagate(False)
        
        tk.Label(header, text="🔑 KEY MANAGER PRO", font=("Arial", 20, "bold"), 
                bg="#2c3e50", fg="white").pack(pady=15)
        
        # Main container
        main_container = tk.Frame(self.root, bg="#f0f0f0")
        main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Left panel - Table (60% width)
        left_panel = tk.Frame(main_container, bg="white", relief=tk.RAISED, bd=1)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        # Search bar
        search_frame = tk.Frame(left_panel, bg="white")
        search_frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(search_frame, text="🔍", font=("Arial", 14), bg="white").pack(side=tk.LEFT, padx=5)
        self.search_var = tk.StringVar()
        self.search_var.trace("w", lambda *args: self.filter_table())
        search_entry = tk.Entry(search_frame, textvariable=self.search_var, font=("Arial", 11))
        search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        
        tk.Button(search_frame, text="🔄", font=("Arial", 12), command=self.refresh_table,
                 bg="#3498db", fg="white", cursor="hand2", relief=tk.FLAT).pack(side=tk.RIGHT, padx=5)
        
        # Table
        table_frame = tk.Frame(left_panel, bg="white")
        table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        
        # Scrollbars
        vsb = ttk.Scrollbar(table_frame, orient="vertical")
        hsb = ttk.Scrollbar(table_frame, orient="horizontal")
        
        cols = ("Key", "User", "Role", "Status", "Expires", "HWID", "Created")
        self.table = ttk.Treeview(table_frame, columns=cols, show="headings",
                                  yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        vsb.config(command=self.table.yview)
        hsb.config(command=self.table.xview)
        
        # Column config
        col_widths = {"Key": 120, "User": 100, "Role": 70, "Status": 80, 
                     "Expires": 90, "HWID": 100, "Created": 130}
        
        for col in cols:
            self.table.heading(col, text=col, command=lambda c=col: self.sort_table(c))
            self.table.column(col, width=col_widths.get(col, 100))
        
        # Bind selection
        self.table.bind("<<TreeviewSelect>>", self.on_select)
        self.table.bind("<Double-1>", lambda e: self.show_key_details())
        
        # Pack table and scrollbars
        self.table.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        
        # Table tags for colors
        self.table.tag_configure("active", background="#d4edda")
        self.table.tag_configure("inactive", background="#f8d7da")
        
        # Right panel - Actions (Fixed width, scrollable)
        right_panel_container = tk.Frame(main_container, bg="#ecf0f1", width=380)
        right_panel_container.pack(side=tk.RIGHT, fill=tk.Y, padx=(5, 0))
        right_panel_container.pack_propagate(False)
        
        # Canvas for scrolling
        canvas = tk.Canvas(right_panel_container, bg="#ecf0f1", highlightthickness=0)
        scrollbar = ttk.Scrollbar(right_panel_container, orient="vertical", command=canvas.yview)
        
        right_panel = tk.Frame(canvas, bg="#ecf0f1")
        
        right_panel.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=right_panel, anchor="nw", width=360)
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Mouse wheel scrolling
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
        # Selected key info - FIXED HEIGHT
        info_frame = tk.LabelFrame(right_panel, text="📋 KEY ĐÃ CHỌN", font=("Arial", 11, "bold"),
                                   bg="#ecf0f1", fg="#2c3e50", padx=10, pady=10)
        info_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Fixed height container for info
        info_container = tk.Frame(info_frame, bg="#ecf0f1", height=100)
        info_container.pack(fill=tk.X)
        info_container.pack_propagate(False)
        
        self.info_label = tk.Label(info_container, text="Chưa chọn key nào", 
                                   font=("Arial", 9), bg="#ecf0f1", fg="#7f8c8d",
                                   justify=tk.LEFT, anchor="nw", wraplength=320)
        self.info_label.pack(fill=tk.BOTH, expand=True)
        
        # Create new key section
        create_frame = tk.LabelFrame(right_panel, text="➕ TẠO KEY MỚI", font=("Arial", 11, "bold"),
                                     bg="#ecf0f1", fg="#2c3e50", padx=10, pady=10)
        create_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.create_widgets(create_frame)
        
        # Action buttons section
        action_frame = tk.LabelFrame(right_panel, text="⚡ THAO TÁC", font=("Arial", 11, "bold"),
                                     bg="#ecf0f1", fg="#2c3e50", padx=10, pady=10)
        action_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.action_widgets(action_frame)
    
    def create_widgets(self, parent):
        # User
        tk.Label(parent, text="User:", bg="#ecf0f1", font=("Arial", 9)).grid(
            row=0, column=0, sticky="w", pady=4)
        self.entry_user = tk.Entry(parent, font=("Arial", 9), width=24)
        self.entry_user.grid(row=0, column=1, pady=4, padx=(5, 0))
        
        # Expires with DatePicker - FIX: Đặt mặc định 30 ngày từ hôm nay
        tk.Label(parent, text="Hạn sử dụng:", bg="#ecf0f1", font=("Arial", 9)).grid(
            row=1, column=0, sticky="w", pady=4)
        
        # Mặc định: 30 ngày từ hôm nay
        default_exp_date = datetime.now() + timedelta(days=30)
        
        self.date_exp = DateEntry(parent, font=("Arial", 9), width=22, 
                                  background='darkblue', foreground='white',
                                  borderwidth=2, date_pattern='yyyy-mm-dd',
                                  locale='en_US',
                                  year=default_exp_date.year,
                                  month=default_exp_date.month,
                                  day=default_exp_date.day)
        self.date_exp.grid(row=1, column=1, pady=4, padx=(5, 0))
        
        # Role
        tk.Label(parent, text="Role:", bg="#ecf0f1", font=("Arial", 9)).grid(
            row=2, column=0, sticky="w", pady=4)
        self.role_var = tk.StringVar(value="user")
        ttk.Combobox(parent, textvariable=self.role_var, values=["user", "admin"], 
                    width=21, font=("Arial", 9), state="readonly").grid(
                        row=2, column=1, pady=4, padx=(5, 0))
        
        # Auto generate
        self.auto_gen = tk.BooleanVar(value=True)
        tk.Checkbutton(parent, text="Tự động tạo mã key", variable=self.auto_gen,
                      bg="#ecf0f1", font=("Arial", 8)).grid(
                          row=3, column=0, columnspan=2, pady=4)
        
        # Create button
        tk.Button(parent, text="✨ Tạo Key Ngay", command=self.create_key,
                 bg="#27ae60", fg="white", font=("Arial", 10, "bold"),
                 cursor="hand2", relief=tk.FLAT, pady=6).grid(
                     row=4, column=0, columnspan=2, sticky="ew", pady=8)
    
    def action_widgets(self, parent):
        btn_config = {"font": ("Arial", 9), "cursor": "hand2", "relief": tk.FLAT, "pady": 6}
        
        # Update expiry with DatePicker - Tự do chọn ngày
        tk.Label(parent, text="Hạn mới:", bg="#ecf0f1", font=("Arial", 9)).grid(
            row=0, column=0, sticky="w", pady=4)
        
        # Mặc định: 30 ngày từ hôm nay (nhưng có thể tự do thay đổi)
        default_new_exp = datetime.now() + timedelta(days=30)
        
        self.date_new_exp = DateEntry(parent, font=("Arial", 9), width=16, 
                                      background='darkblue', foreground='white',
                                      borderwidth=2, date_pattern='yyyy-mm-dd',
                                      locale='en_US',
                                      year=default_new_exp.year,
                                      month=default_new_exp.month,
                                      day=default_new_exp.day)
        self.date_new_exp.grid(row=0, column=1, pady=4, padx=(5, 0))
        
        tk.Button(parent, text="📅 Cập nhật hạn", command=self.update_expiry,
                 bg="#3498db", fg="white", **btn_config).grid(
                     row=1, column=0, columnspan=2, sticky="ew", pady=4)
        
        tk.Button(parent, text="🔓 Kích hoạt", command=self.activate_key,
                 bg="#27ae60", fg="white", **btn_config).grid(
                     row=2, column=0, columnspan=2, sticky="ew", pady=4)
        
        tk.Button(parent, text="🔒 Khóa Key", command=self.deactivate_key,
                 bg="#e67e22", fg="white", **btn_config).grid(
                     row=3, column=0, columnspan=2, sticky="ew", pady=4)
        
        tk.Button(parent, text="🔄 Reset HWID", command=self.reset_hwid,
                 bg="#9b59b6", fg="white", **btn_config).grid(
                     row=4, column=0, columnspan=2, sticky="ew", pady=4)
        
        tk.Button(parent, text="🗑️ Xóa Key", command=self.delete_key,
                 bg="#e74c3c", fg="white", **btn_config).grid(
                     row=5, column=0, columnspan=2, sticky="ew", pady=4)
        
        tk.Button(parent, text="📊 Chi tiết", command=self.show_key_details,
                 bg="#34495e", fg="white", **btn_config).grid(
                     row=6, column=0, columnspan=2, sticky="ew", pady=4)
    
    def on_select(self, event):
        selection = self.table.selection()
        if selection:
            item = self.table.item(selection[0])
            values = item["values"]
            self.selected_key = values[0]
            
            # Load full data
            data = db.reference(f"licenses/{self.selected_key}").get()
            self.selected_data = data
            
            # Update info label with fixed format
            key_display = self.selected_key[:16] + "..." if len(self.selected_key) > 16 else self.selected_key
            info_text = f"🔑 Key: {key_display}\n"
            info_text += f"👤 User: {values[1]}\n"
            info_text += f"📝 Role: {values[2]}\n"
            info_text += f"🔐 Status: {values[3]}\n"
            info_text += f"📅 Expires: {values[4]}"
            
            self.info_label.config(text=info_text, fg="#2c3e50")
    
    def create_key(self):
        user = self.entry_user.get().strip()
        # FIX: Sử dụng get_date() và format đúng
        expires = self.date_exp.get_date().strftime("%Y-%m-%d")
        role = self.role_var.get()
        
        if not user:
            messagebox.showerror("Lỗi", "Vui lòng điền User!")
            return
        
        # Generate key
        key = generate_key()

        # Giờ VN
        vn_time = datetime.utcnow() + timedelta(hours=7)
        created_ts = int(vn_time.timestamp())

        # Save to Firebase
        db.reference(f"licenses/{key}").set({
            "user": user,
            "status": "active",
            "expires": expires,
            "role": role,
            "hwid": "",
            "created_at": created_ts
        })

        messagebox.showinfo("Thành công", f"✅ Tạo KEY thành công!\n\n{key}\n\nĐã copy vào clipboard.")
        self.root.clipboard_clear()
        self.root.clipboard_append(key)

        # Clear form
        self.entry_user.delete(0, tk.END)

        self.refresh_table()
    
    def delete_key(self):
        if not self.selected_key:
            messagebox.showwarning("Cảnh báo", "Vui lòng chọn một key từ bảng!")
            return
        
        if messagebox.askyesno("Xác nhận", f"Bạn có chắc muốn xóa key:\n{self.selected_key}?"):
            db.reference(f"licenses/{self.selected_key}").delete()
            messagebox.showinfo("Thành công", "✅ Đã xóa key!")
            self.selected_key = None
            self.info_label.config(text="Chưa chọn key nào", fg="#7f8c8d")
            self.refresh_table()
    
    def reset_hwid(self):
        if not self.selected_key:
            messagebox.showwarning("Cảnh báo", "Vui lòng chọn một key từ bảng!")
            return
        
        db.reference(f"licenses/{self.selected_key}/hwid").set("")
        messagebox.showinfo("Thành công", "✅ HWID đã được reset!")
        self.refresh_table()
        self.refresh_selected_key_info()
    
    def deactivate_key(self):
        if not self.selected_key:
            messagebox.showwarning("Cảnh báo", "Vui lòng chọn một key từ bảng!")
            return
        
        db.reference(f"licenses/{self.selected_key}/status").set("inactive")
        messagebox.showinfo("Thành công", "🔒 Đã khóa key!")
        self.refresh_table()
        self.refresh_selected_key_info()
    
    def activate_key(self):
        if not self.selected_key:
            messagebox.showwarning("Cảnh báo", "Vui lòng chọn một key từ bảng!")
            return
        
        db.reference(f"licenses/{self.selected_key}/status").set("active")
        messagebox.showinfo("Thành công", "🔓 Đã kích hoạt key!")
        self.refresh_table()
        self.refresh_selected_key_info()
    
    def refresh_selected_key_info(self):
        """Refresh thông tin của key đang được chọn"""
        if not self.selected_key:
            return
        
        # Load lại data mới từ Firebase
        data = db.reference(f"licenses/{self.selected_key}").get()
        if not data:
            self.info_label.config(text="Key không tồn tại", fg="#e74c3c")
            return
        
        self.selected_data = data
        
        # Update info label
        key_display = self.selected_key[:16] + "..." if len(self.selected_key) > 16 else self.selected_key
        info_text = f"🔑 Key: {key_display}\n"
        info_text += f"👤 User: {data.get('user', '')}\n"
        info_text += f"📝 Role: {data.get('role', '')}\n"
        info_text += f"🔐 Status: {data.get('status', '')}\n"
        info_text += f"📅 Expires: {data.get('expires', '')}"
        
        self.info_label.config(text=info_text, fg="#2c3e50")
    
    def update_expiry(self):
        if not self.selected_key:
            messagebox.showwarning("Cảnh báo", "Vui lòng chọn một key từ bảng!")
            return
        
        # FIX: Sử dụng get_date() thay vì get() để đảm bảo format đúng
        new_exp = self.date_new_exp.get_date().strftime("%Y-%m-%d")
        
        db.reference(f"licenses/{self.selected_key}/expires").set(new_exp)
        messagebox.showinfo("Thành công", f"✅ Đã cập nhật hạn sử dụng!\n\nHạn mới: {new_exp}")
        
        # Refresh table
        self.refresh_table()
        
        # Refresh thông tin key đã chọn
        self.refresh_selected_key_info()
    
    def show_key_details(self):
        if not self.selected_key or not self.selected_data:
            messagebox.showwarning("Cảnh báo", "Vui lòng chọn một key từ bảng!")
            return
        
        # Create popup window
        detail_win = tk.Toplevel(self.root)
        detail_win.title("Chi tiết Key")
        detail_win.geometry("550x450")
        detail_win.configure(bg="white")
        detail_win.resizable(False, False)
        
        tk.Label(detail_win, text="📊 CHI TIẾT KEY", font=("Arial", 16, "bold"),
                bg="white", fg="#2c3e50").pack(pady=20)
        
        info_frame = tk.Frame(detail_win, bg="white")
        info_frame.pack(fill=tk.BOTH, expand=True, padx=30)
        
        hwid_val = self.selected_data.get("hwid", "")
        hwid_display = hwid_val if hwid_val else "Chưa kích hoạt"
        
        created_timestamp = self.selected_data.get("created_at", 0)
        created_display = datetime.fromtimestamp(created_timestamp).strftime("%Y-%m-%d %H:%M:%S") if created_timestamp else "N/A"
        
        details = [
            ("🔑 Key:", self.selected_key),
            ("👤 User:", self.selected_data.get("user", "")),
            ("📝 Role:", self.selected_data.get("role", "")),
            ("🔐 Status:", self.selected_data.get("status", "")),
            ("📅 Expires:", self.selected_data.get("expires", "")),
            ("💻 HWID:", hwid_display),
            ("🕒 Created:", created_display)
        ]
        
        for i, (label, value) in enumerate(details):
            tk.Label(info_frame, text=label, font=("Arial", 11, "bold"),
                    bg="white", fg="#34495e", anchor="w").grid(
                        row=i, column=0, sticky="w", pady=10, padx=5)
            
            value_label = tk.Label(info_frame, text=value, font=("Arial", 10),
                    bg="white", fg="#2c3e50", anchor="w", wraplength=300)
            value_label.grid(row=i, column=1, sticky="w", pady=10, padx=20)
        
        btn_frame = tk.Frame(detail_win, bg="white")
        btn_frame.pack(pady=20)
        
        tk.Button(btn_frame, text="📋 Copy Key", command=lambda: self.copy_to_clipboard(self.selected_key),
                 bg="#3498db", fg="white", font=("Arial", 10), cursor="hand2",
                 padx=20, pady=8).pack(side=tk.LEFT, padx=5)
        
        tk.Button(btn_frame, text="❌ Đóng", command=detail_win.destroy,
                 bg="#95a5a6", fg="white", font=("Arial", 10), cursor="hand2",
                 padx=20, pady=8).pack(side=tk.LEFT, padx=5)
    
    def copy_to_clipboard(self, text):
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        messagebox.showinfo("Thành công", "✅ Đã copy vào clipboard!")
    
    def refresh_table(self):
        for row in self.table.get_children():
            self.table.delete(row)
        
        data = load_keys()
        
        for key, val in data.items():
            created = val.get("created_at", 0)
            created_vn = datetime.utcfromtimestamp(created) + timedelta(hours=7)
            created_str = created_vn.strftime("%Y-%m-%d %H:%M") if created else "N/A"
            
            status = val.get("status", "")
            tag = "active" if status == "active" else "inactive"
            
            self.table.insert("", tk.END, values=(
                key,
                val.get("user", ""),
                val.get("role", ""),
                status,
                val.get("expires", ""),
                val.get("hwid", ""),
                created_str
            ), tags=(tag,))
    
    def filter_table(self):
        search = self.search_var.get().lower()
        
        for row in self.table.get_children():
            self.table.delete(row)
        
        data = load_keys()
        
        for key, val in data.items():
            # Search in key, user, status
            if (search in key.lower() or 
                search in val.get("user", "").lower() or 
                search in val.get("status", "").lower()):
                
                created = val.get("created_at", 0)
                created_vn = datetime.utcfromtimestamp(created) + timedelta(hours=7)
                created_str = created_vn.strftime("%Y-%m-%d %H:%M") if created else "N/A"
                
                status = val.get("status", "")
                tag = "active" if status == "active" else "inactive"
                
                self.table.insert("", tk.END, values=(
                    key,
                    val.get("user", ""),
                    val.get("role", ""),
                    status,
                    val.get("expires", ""),
                    val.get("hwid", ""),
                    created_str
                ), tags=(tag,))
    
    def sort_table(self, col):
        # Simple sort implementation
        items = [(self.table.set(item, col), item) for item in self.table.get_children("")]
        items.sort()
        
        for index, (val, item) in enumerate(items):
            self.table.move(item, "", index)


# ==========================================================
#   RUN APP
# ==========================================================
if __name__ == "__main__":
    root = tk.Tk()
    app = KeyManagerApp(root)
    root.mainloop()