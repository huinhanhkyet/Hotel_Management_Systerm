from ast import pattern
import email
import tkinter as tk
from tkinter import messagebox, ttk
from datetime import datetime
import customtkinter as ctk  

# Import cấu trúc từ các file model của bạn
from model_user import User, SupportRequest, Rating
from model_staff import Staff
from model_admin import Admin, Room, RoomType
from model_booking import Booking, Payment, SpecialRequest
from constants import *
from db_operations import DBAuthOperations, DBCustomerOperations, DBStaffOperations, DBAdminOperations

import re

# --- ĐỊNH NGHĨA HỆ MÀU MỚI (MODERN THEME) ---
CLR_BG = "#f8f9fa"          
CLR_CARD = "#ffffff"        
CLR_SIDEBAR = "#1e2124"     
CLR_PRIMARY = "#0d6efd"     
CLR_SUCCESS = "#198754"     
CLR_DANGER = "#dc3545"      
CLR_WARNING = "#ffc107"     
CLR_TEXT_DARK = "#333333"   
CLR_TEXT_LIGHT = "#ffffff"  

class HotelAppGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("HỆ THỐNG QUẢN TRỊ KHÁCH SẠN TRỰC TUYẾN v2.0")
        self.root.geometry("1150x750")
        
        # Cấu hình CustomTkinter mặc định
        ctk.set_appearance_mode("light")
        self.root.configure(bg=CLR_BG)
        
        self.setup_styles()
        self.current_user = None
        
        # Khung tổng CTkFrame
        self.main_container = ctk.CTkFrame(self.root, fg_color=CLR_BG, corner_radius=0)
        self.main_container.pack(fill="both", expand=True)
        
        self.show_login_screen()

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", background=CLR_CARD, foreground=CLR_TEXT_DARK, rowheight=35, fieldbackground=CLR_CARD, font=("Segoe UI", 10))
        style.configure("Treeview.Heading", background="#e9ecef", foreground=CLR_TEXT_DARK, font=("Segoe UI", 10, "bold"), borderwidth=0)
        style.map("Treeview", background=[("selected", CLR_PRIMARY)], foreground=[("selected", "white")])
        style.configure("TCombobox", padding=6, font=("Segoe UI", 10))

    def clear_container(self):
        for widget in self.main_container.winfo_children():
            widget.destroy()

    def create_card(self, parent, title=""):
        """Tạo thẻ Card bo góc xịn xò bằng CTkFrame"""
        card = ctk.CTkFrame(parent, fg_color=CLR_CARD, corner_radius=12, border_width=1, border_color="#e9ecef")
        if title:
            lbl = ctk.CTkLabel(card, text=title, text_color=CLR_PRIMARY, font=("Segoe UI", 14, "bold"))
            lbl.pack(anchor="w", padx=15, pady=(15, 5))
        return card


    # =========================================================================
    # AUTHENTICATION SCREEN (LOGIN / REGISTER) - THIẾT KẾ DẠNG FLAT CARD
    # =========================================================================
    
    def show_login_screen(self):
        self.clear_container()
        self.current_user = None

        center_frame = tk.Frame(self.main_container, bg=CLR_BG)
        center_frame.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(center_frame, text="HOTEL MANAGEMENT SYSTEM", font=("Segoe UI", 20, "bold"), fg=CLR_PRIMARY, bg=CLR_BG).pack(pady=(5, 5))
    

        login_card = tk.Frame(center_frame, bg=CLR_CARD, padx=45, pady=40, highlightbackground="#d9d9d9", highlightthickness=1)
        login_card.pack(pady=30)

        # ================= EMAIL =================
        tk.Label(login_card, text="Tài khoản", font=("Segoe UI", 10, "bold"), fg=CLR_TEXT_DARK, bg=CLR_CARD).pack(anchor="w", pady=(0, 5))

        email_entry = tk.Entry(login_card, width=36, font=("Segoe UI", 11))
        email_entry.pack(ipady=6)
        email_entry.insert(0, "example@gmail.com")
        email_entry.config(fg="gray")

        def clear_email(event):
            if email_entry.get() == "example@gmail.com":
                email_entry.delete(0, tk.END)
            email_entry.config(fg="black")

        def restore_email(event):
            if email_entry.get().strip() == "":
                email_entry.insert(0, "example@gmail.com")
                email_entry.config(fg="gray")

        email_entry.bind("<FocusIn>", clear_email)
        email_entry.bind("<FocusOut>", restore_email)

        # ================= PASSWORD =================
        tk.Label(login_card, text="Mật khẩu", font=("Segoe UI", 10, "bold"), fg=CLR_TEXT_DARK, bg=CLR_CARD).pack(anchor="w", pady=(15, 5))

        pass_frame = tk.Frame(login_card, bg=CLR_CARD)
        pass_frame.pack()

        pass_entry = tk.Entry(pass_frame, width=30, font=("Segoe UI", 11), show="*")
        pass_entry.pack(side="left", ipady=6)

        self.is_password_hidden = True

        def toggle_password():
            if self.is_password_hidden:
                pass_entry.config(show="")
                toggle_btn.config(text="🙈")
            else:
                pass_entry.config(show="*")
                toggle_btn.config(text="👁")
            self.is_password_hidden = not self.is_password_hidden

        toggle_btn = tk.Button(pass_frame, text="👁", width=3, bg=CLR_CARD, cursor="hand2", command=toggle_password)
        toggle_btn.pack(side="left", padx=5)

        # ================= REMEMBER =================
        remember_var = tk.BooleanVar(value=False)
        tk.Checkbutton(login_card, text="Ghi nhớ đăng nhập", variable=remember_var, bg=CLR_CARD, font=("Segoe UI", 9)).pack(anchor="w", pady=(10, 3))
        tk.Button(login_card, text="Quên mật khẩu?", bg=CLR_CARD, fg=CLR_PRIMARY, bd=0, cursor="hand2", font=("Segoe UI", 9, "underline"), command=self.show_forgot_password).pack(anchor="e", pady=(0, 10))

        # ================= LOGIN FUNCTION =================
        def do_login():
            email = email_entry.get().strip()
            password = pass_entry.get().strip()

            if email == "example@gmail.com":
                email = ""

            if email == "" or password == "":
                messagebox.showwarning("Thông báo", "Vui lòng nhập đầy đủ Email và Mật khẩu!")
                return

            pattern = r'^[\w\.-]+@[\w\.-]+\.\w+$'
            if not re.match(pattern, email):
                messagebox.showwarning("Thông báo", "Email không đúng định dạng!")
                return
                
            user = DBAuthOperations.login(email, password)
            if user:
                self.current_user = user
                messagebox.showinfo("Thành công", f"Chào mừng quay trở lại, {user['full_name']}!")
                if user["role"] == "Customer":
                    self.show_customer_dashboard()
                elif user["role"] == "Staff":
                    self.show_staff_dashboard()
                elif user["role"] == "Admin":
                    self.show_admin_dashboard()
            else:
                messagebox.showerror("Đăng nhập thất bại", "Email hoặc mật khẩu không đúng, hoặc tài khoản đã bị khóa!")

        # ================= NÚT ĐĂNG NHẬP =================
        login_btn = tk.Button(login_card, text="ĐĂNG NHẬP", bg=CLR_PRIMARY, fg=CLR_TEXT_LIGHT, font=("Segoe UI", 11, "bold"), width=25, bd=0, cursor="hand2", command=do_login)
        login_btn.pack(ipady=7, pady=18)

        login_btn.bind("<Enter>", lambda e: login_btn.config(bg="#0056b3"))
        login_btn.bind("<Leave>", lambda e: login_btn.config(bg=CLR_PRIMARY))

        email_entry.bind("<Return>", lambda e: do_login())
        pass_entry.bind("<Return>", lambda e: do_login())
        email_entry.focus()

        # ================= ĐĂNG KÝ & FOOTER =================
        tk.Button(center_frame, text="Chưa có tài khoản? Đăng ký ngay", font=("Segoe UI", 10, "underline"), fg=CLR_PRIMARY, bg=CLR_BG, bd=0, cursor="hand2", command=self.show_register_screen).pack(pady=(5, 10))
        tk.Label(center_frame, text="© 2026 Smart Hotel Management System", font=("Segoe UI", 8), fg="gray", bg=CLR_BG).pack()


    def show_register_screen(self):
        self.clear_container()

        center_frame = tk.Frame(self.main_container, bg=CLR_BG)
        center_frame.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(center_frame, text="🏨", font=("Segoe UI Emoji", 42), bg=CLR_BG).pack()
        tk.Label(center_frame, text="TẠO TÀI KHOẢN MỚI", font=("Segoe UI", 22, "bold"), fg=CLR_SUCCESS, bg=CLR_BG).pack(pady=(5, 5))
        tk.Label(center_frame, text="Đăng ký tài khoản để sử dụng hệ thống", font=("Segoe UI", 10), fg="#6c757d", bg=CLR_BG).pack()

        reg_card = tk.Frame(center_frame, bg=CLR_CARD, padx=45, pady=40, highlightbackground="#d9d9d9", highlightthickness=1)   
        reg_card.pack(pady=30)

        # ================= HỌ TÊN =================
        tk.Label(reg_card, text="Họ và tên", font=("Segoe UI", 10, "bold"), fg=CLR_TEXT_DARK, bg=CLR_CARD).pack(anchor="w", pady=(0, 5))
        name_entry = tk.Entry(reg_card, width=36, font=("Segoe UI", 11))
        name_entry.pack(ipady=6)


        # ---> THÊM MỚI TỪ DÒNG NÀY <---
        # ================= SỐ ĐIỆN THOẠI =================
        tk.Label(reg_card, text="Số điện thoại", font=("Segoe UI", 10, "bold"), fg=CLR_TEXT_DARK, bg=CLR_CARD).pack(anchor="w", pady=(15, 5))
        phone_entry = tk.Entry(reg_card, width=36, font=("Segoe UI", 11))
        phone_entry.pack(ipady=6)

        # ================= CCCD =================
        tk.Label(reg_card, text="Căn cước công dân (CCCD)", font=("Segoe UI", 10, "bold"), fg=CLR_TEXT_DARK, bg=CLR_CARD).pack(anchor="w", pady=(15, 5))
        cccd_entry = tk.Entry(reg_card, width=36, font=("Segoe UI", 11))
        cccd_entry.pack(ipady=6)

        # ================= EMAIL =================
        tk.Label(reg_card, text="Địa chỉ Email", font=("Segoe UI", 10, "bold"), fg=CLR_TEXT_DARK, bg=CLR_CARD).pack(anchor="w", pady=(15, 5))
        email_entry = tk.Entry(reg_card, width=36, font=("Segoe UI", 11))
        email_entry.pack(ipady=6)

        # ================= MẬT KHẨU =================
        tk.Label(reg_card, text="Mật khẩu", font=("Segoe UI", 10, "bold"), fg=CLR_TEXT_DARK, bg=CLR_CARD).pack(anchor="w", pady=(15, 5))

        pass_frame = tk.Frame(reg_card, bg=CLR_CARD)
        pass_frame.pack()

        pass_entry = tk.Entry(pass_frame, width=30, font=("Segoe UI", 11), show="*")
        pass_entry.pack(side="left", ipady=6)

        self.reg_password_hidden = True

        def toggle_password():
            if self.reg_password_hidden:
                pass_entry.config(show="")
                toggle_btn.config(text="🙈")
            else:
                pass_entry.config(show="*")
                toggle_btn.config(text="👁")
            self.reg_password_hidden = not self.reg_password_hidden

        toggle_btn = tk.Button(pass_frame, text="👁", width=3, bg=CLR_CARD, cursor="hand2", command=toggle_password)
        toggle_btn.pack(side="left", padx=5)

        # ================= XÁC NHẬN MẬT KHẨU =================
        tk.Label(reg_card, text="Xác nhận mật khẩu", font=("Segoe UI", 10, "bold"), fg=CLR_TEXT_DARK, bg=CLR_CARD).pack(anchor="w", pady=(15, 5))

        confirm_frame = tk.Frame(reg_card, bg=CLR_CARD)
        confirm_frame.pack()

        confirm_entry = tk.Entry(confirm_frame, width=30, font=("Segoe UI", 11), show="*")
        confirm_entry.pack(side="left", ipady=6)

        self.confirm_password_hidden = True

        def toggle_confirm():
            if self.confirm_password_hidden:
                confirm_entry.config(show="")
                confirm_btn.config(text="🙈")
            else:
                confirm_entry.config(show="*")
                confirm_btn.config(text="👁")
            self.confirm_password_hidden = not self.confirm_password_hidden

        confirm_btn = tk.Button(confirm_frame, text="👁", width=3, bg=CLR_CARD, cursor="hand2", command=toggle_confirm)
        confirm_btn.pack(side="left", padx=5)

        # ================= PASSWORD STRENGTH =================
        strength_label = tk.Label(reg_card, text="", font=("Segoe UI", 9, "bold"), bg=CLR_CARD)
        strength_label.pack(anchor="w", pady=(8, 5))

        def check_strength(event):
            password = pass_entry.get()
            if len(password) == 0:
                strength_label.config(text="")
            elif len(password) < 6:
                strength_label.config(text="Độ mạnh: Yếu", fg="red")
            elif len(password) < 10:
                strength_label.config(text="Độ mạnh: Trung bình", fg="orange")
            else:
                strength_label.config(text="Độ mạnh: Mạnh", fg="green")

        pass_entry.bind("<KeyRelease>", check_strength)

        # ================= REGISTER FUNCTION =================
        def do_register():
            name = name_entry.get().strip()
            email = email_entry.get().strip()
            phone = phone_entry.get().strip()
            cccd = cccd_entry.get().strip()
            password = pass_entry.get().strip()
            confirm = confirm_entry.get().strip()

            if not name or not email or not phone or not cccd or not password or not confirm:
                messagebox.showwarning("Thông báo", "Vui lòng nhập đầy đủ thông tin!")
                return

            pattern = r'^[\w\.-]+@[\w\.-]+\.\w+$'
            if not re.match(pattern, email):
                messagebox.showwarning("Thông báo", "Email không đúng định dạng!")
                return

            if password != confirm:
                messagebox.showerror("Lỗi", "Hai mật khẩu không khớp!")
                return

            if len(password) < 6:
                messagebox.showwarning("Thông báo", "Mật khẩu phải có ít nhất 6 ký tự!")
                return

            try:
                User.validate_registration(name, email, phone, cccd, password)
            except ValueError as err:
                messagebox.showwarning("Thông báo", str(err))
                return

            if DBAuthOperations.register(name, email, phone, cccd, password):
                messagebox.showinfo("Thành công", "Đăng ký tài khoản thành công!")
                self.show_login_screen()
            else:
                messagebox.showerror("Thất bại", "Email này đã được sử dụng!")

        # ================= NÚT ĐĂNG KÝ =================
        register_btn = tk.Button(reg_card, text="ĐĂNG KÝ NGAY", bg=CLR_SUCCESS, fg=CLR_TEXT_LIGHT, font=("Segoe UI", 11, "bold"), width=25, bd=0, cursor="hand2", command=do_register)
        register_btn.pack(ipady=7, pady=(18,5))
        back_btn = tk.Button(reg_card, text="Quay lại trang Đăng nhập", font=("Segoe UI", 10, "underline"), fg=CLR_PRIMARY, bg=CLR_CARD, bd=0, cursor="hand2", command=self.show_login_screen)
        back_btn.pack(pady=(0, 5))

        register_btn.bind("<Enter>", lambda e: register_btn.config(bg="#218838"))
        register_btn.bind("<Leave>", lambda e: register_btn.config(bg=CLR_SUCCESS))

        name_entry.bind("<Return>", lambda e: do_register())
        email_entry.bind("<Return>", lambda e: do_register())
        pass_entry.bind("<Return>", lambda e: do_register())
        confirm_entry.bind("<Return>", lambda e: do_register())

        name_entry.focus()

        # ================= QUAY LẠI & FOOTER =================
        tk.Button(center_frame, text="Quay về trang Đăng nhập", font=("Segoe UI", 10, "underline"), fg=CLR_PRIMARY, bg=CLR_BG, bd=0, cursor="hand2", command=self.show_login_screen).pack(pady=(5, 10))
        tk.Label(center_frame, text="© 2026 Smart Hotel Management System", font=("Segoe UI", 8), fg="gray", bg=CLR_BG).pack()


    def show_forgot_password(self):
        self.clear_container()

        center_frame = tk.Frame(self.main_container, bg=CLR_BG)
        center_frame.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(center_frame, text="🔑", font=("Segoe UI Emoji", 42), bg=CLR_BG).pack()
        tk.Label(center_frame, text="KHÔI PHỤC MẬT KHẨU", font=("Segoe UI", 22, "bold"), fg=CLR_PRIMARY, bg=CLR_BG).pack(pady=(5, 5))
        tk.Label(center_frame, text="Nhập Email và mật khẩu mới", font=("Segoe UI", 10), fg="#6c757d", bg=CLR_BG).pack()

        card = tk.Frame(center_frame, bg=CLR_CARD, padx=35, pady=30, highlightbackground="#d9d9d9", highlightthickness=1)
        card.pack(pady=20)

        # ================= EMAIL =================
        tk.Label(card, text="Địa chỉ Email", font=("Segoe UI", 10, "bold"), bg=CLR_CARD, fg=CLR_TEXT_DARK).pack(anchor="w", pady=(0, 5))
        email_entry = tk.Entry(card, width=36, font=("Segoe UI", 11))
        email_entry.pack(ipady=6)

        # ================= PASSWORD MỚI =================
        tk.Label(card, text="Mật khẩu mới", font=("Segoe UI", 10, "bold"), bg=CLR_CARD, fg=CLR_TEXT_DARK).pack(anchor="w", pady=(15, 5))

        pass_frame = tk.Frame(card, bg=CLR_CARD)
        pass_frame.pack()

        pass_entry = tk.Entry(pass_frame, width=30, font=("Segoe UI", 11), show="*")
        pass_entry.pack(side="left", ipady=6)

        self.fp_hidden = True

        def toggle_password():
            if self.fp_hidden:
                pass_entry.config(show="")
                btn_pass.config(text="🙈")
            else:
                pass_entry.config(show="*")
                btn_pass.config(text="👁")
            self.fp_hidden = not self.fp_hidden

        btn_pass = tk.Button(pass_frame, text="👁", width=3, bg=CLR_CARD, cursor="hand2", command=toggle_password)
        btn_pass.pack(side="left", padx=5)

        # ================= XÁC NHẬN PASSWORD =================
        tk.Label(card, text="Xác nhận mật khẩu", font=("Segoe UI", 10, "bold"), bg=CLR_CARD, fg=CLR_TEXT_DARK).pack(anchor="w", pady=(15, 5))

        confirm_frame = tk.Frame(card, bg=CLR_CARD)
        confirm_frame.pack()

        confirm_entry = tk.Entry(confirm_frame, width=30, font=("Segoe UI", 11), show="*")
        confirm_entry.pack(side="left", ipady=6)

        self.fp_confirm_hidden = True

        def toggle_confirm():
            if self.fp_confirm_hidden:
                confirm_entry.config(show="")
                btn_confirm.config(text="🙈")
            else:
                confirm_entry.config(show="*")
                btn_confirm.config(text="👁")
            self.fp_confirm_hidden = not self.fp_confirm_hidden

        btn_confirm = tk.Button(confirm_frame, text="👁", width=3, bg=CLR_CARD, cursor="hand2", command=toggle_confirm)
        btn_confirm.pack(side="left", padx=5)

        # ================= PASSWORD STRENGTH =================
        strength_label = tk.Label(card, text="", font=("Segoe UI", 9, "bold"), bg=CLR_CARD)
        strength_label.pack(anchor="w", pady=(8, 5))

        def check_strength(event):
            password = pass_entry.get()
            if len(password) == 0:
                strength_label.config(text="")
            elif len(password) < 6:
                strength_label.config(text="Độ mạnh: Yếu", fg="red")
            elif len(password) < 10:
                strength_label.config(text="Độ mạnh: Trung bình", fg="orange")
            else:
                strength_label.config(text="Độ mạnh: Mạnh", fg="green")

        pass_entry.bind("<KeyRelease>", check_strength)

        # ================= RESET PASSWORD FUNCTION =================
        def reset_password():
            email = email_entry.get().strip()
            password = pass_entry.get().strip()
            confirm = confirm_entry.get().strip()

            if not email or not password or not confirm:
                messagebox.showwarning("Thông báo", "Vui lòng nhập đầy đủ thông tin!")
                return

            pattern = r'^[\w\.-]+@[\w\.-]+\.\w+$'
            if not re.match(pattern, email):
                messagebox.showwarning("Thông báo", "Email không đúng định dạng!")
                return

            if password != confirm:
                messagebox.showerror("Lỗi", "Hai mật khẩu không khớp!")
                return

            if len(password) < 6:
                messagebox.showwarning("Thông báo", "Mật khẩu phải có ít nhất 6 ký tự!")
                return

            if DBAuthOperations.reset_password(email, password):
                messagebox.showinfo("Thành công", "Đổi mật khẩu thành công!")
                self.show_login_screen()
            else:
                messagebox.showerror("Thất bại", "Email không tồn tại!")

        # ================= NÚT ĐỔI MẬT KHẨU =================
        reset_btn = tk.Button(card, text="ĐỔI MẬT KHẨU", bg=CLR_PRIMARY, fg=CLR_TEXT_LIGHT, font=("Segoe UI", 11, "bold"), width=25, bd=0, cursor="hand2", command=reset_password)
        reset_btn.pack(ipady=7, pady=18)

        reset_btn.bind("<Enter>", lambda e: reset_btn.config(bg="#0056b3"))
        reset_btn.bind("<Leave>", lambda e: reset_btn.config(bg=CLR_PRIMARY))

        email_entry.bind("<Return>", lambda e: reset_password())
        pass_entry.bind("<Return>", lambda e: reset_password())
        confirm_entry.bind("<Return>", lambda e: reset_password())

        email_entry.focus()

        # ================= QUAY LẠI & FOOTER =================
        tk.Button(center_frame, text="← Quay lại Đăng nhập", font=("Segoe UI", 10, "underline"), fg=CLR_PRIMARY, bg=CLR_BG, bd=0, cursor="hand2", command=self.show_login_screen).pack(pady=(5, 10))
        tk.Label(center_frame, text="© 2026 Smart Hotel Management System", font=("Segoe UI", 8), fg="gray", bg=CLR_BG).pack()
    
    # =========================================================================
    # CORE LAYOUT ENGINE (BỘ ĐỘNG CƠ DỰNG DASHBOARD CHUYÊN NGHIỆP)
    # =========================================================================
    
    def build_dashboard_base(self, panel_title, theme_color):
        self.clear_container()
        
        # 1. Top Header
        header = ctk.CTkFrame(self.main_container, fg_color=theme_color, height=65, corner_radius=0)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)
        
        ctk.CTkLabel(header, text=panel_title, font=("Segoe UI", 16, "bold"), text_color=CLR_TEXT_LIGHT).pack(side="left", padx=20)
        ctk.CTkLabel(header, text=f"👤 {self.current_user['full_name']} ({self.current_user['role']})", font=("Segoe UI", 12), text_color=CLR_TEXT_LIGHT).pack(side="right", padx=20)
        
        # 2. Left Sidebar
        sidebar = ctk.CTkFrame(self.main_container, fg_color=CLR_SIDEBAR, width=250, corner_radius=0)
        sidebar.pack(fill="y", side="left")
        sidebar.pack_propagate(False)
        
        # 3. Right Content Pane
        content_pane = ctk.CTkFrame(self.main_container, fg_color=CLR_BG, corner_radius=0)
        content_pane.pack(fill="both", expand=True, side="right", padx=20, pady=20)
        
        # Nút Đăng xuất bo góc
        logout_btn = ctk.CTkButton(sidebar, text="🚪 Đăng Xuất", font=("Segoe UI", 12, "bold"), fg_color=CLR_DANGER, hover_color="#c82333", text_color=CLR_TEXT_LIGHT, corner_radius=8, command=self.show_login_screen)
        logout_btn.pack(side="bottom", fill="x", padx=15, pady=25, ipady=6)
        
        return sidebar, content_pane

    def add_menu_button(self, sidebar, text, command):
        """Tạo nút bấm menu có hiệu ứng phẳng, bo góc sang trọng ở Sidebar"""
        btn = ctk.CTkButton(sidebar, text=text, font=("Segoe UI", 12, "bold"), fg_color="transparent", hover_color="#2c3034", text_color="#a0a5a9", anchor="w", corner_radius=8, command=command)
        btn.pack(fill="x", padx=10, pady=5, ipady=8)
  


    # =========================================================================
    # PHÂN HỆ: KHÁCH HÀNG (CUSTOMER INTERFACE)
    # =========================================================================
    
    def show_customer_dashboard(self):
        sidebar, content = self.build_dashboard_base("HỆ THỐNG ĐẶT PHÒNG KHÁCH SẠN", CLR_PRIMARY)
        
        def view_rooms_page():
            for w in content.winfo_children(): w.destroy()
            ctk.CTkLabel(content, text="TÌM & ĐẶT PHÒNG TRỐNG THEO NGÀY (UC07)", font=("Segoe UI", 16, "bold"), text_color=CLR_TEXT_DARK).pack(anchor="w", pady=10)

            # Khung tìm kiếm và lọc
            search_card = self.create_card(content, "Chọn Khoảng Ngày & Hạng Phòng")
            search_card.pack(fill="x", pady=10)
            
            sf = ctk.CTkFrame(search_card, fg_color="transparent")
            sf.pack(fill="x", padx=15, pady=(0, 15))

            # 1. Nhập Ngày nhận
            ctk.CTkLabel(sf, text="Ngày nhận (YYYY-MM-DD):", text_color=CLR_TEXT_DARK).grid(row=0, column=0, padx=5)
            ci_e = ctk.CTkEntry(sf, width=120, border_color="#ced4da", corner_radius=6)
            ci_e.insert(0, datetime.now().strftime("%Y-%m-%d"))
            ci_e.grid(row=0, column=1, padx=5)

            # 2. Nhập Ngày trả
            ctk.CTkLabel(sf, text="Ngày trả (YYYY-MM-DD):", text_color=CLR_TEXT_DARK).grid(row=0, column=2, padx=5)
            co_e = ctk.CTkEntry(sf, width=120, border_color="#ced4da", corner_radius=6)
            co_e.grid(row=0, column=3, padx=5)

            # 3. CHỨC NĂNG MỚI: Lọc theo Hạng phòng
            ctk.CTkLabel(sf, text="Loại phòng:", text_color=CLR_TEXT_DARK).grid(row=0, column=4, padx=(15, 5))
            type_cb = ctk.CTkComboBox(sf, values=["Tất cả", "Phòng Đơn", "Phòng Đôi", "Phòng VIP"], state="readonly", width=120, corner_radius=6)
            type_cb.set("Tất cả")
            type_cb.grid(row=0, column=5, padx=5)

            tree = ttk.Treeview(content, columns=("ID", "Type", "Price"), show="headings")
            tree.heading("ID", text="Mã Số Phòng")
            tree.heading("Type", text="Hạng Phòng / Loại")
            tree.heading("Price", text="Đơn Giá / Đêm")
            tree.pack(fill="both", expand=True, pady=10)

            # Khung đặt phòng
            card = self.create_card(content, "Đặt Phòng Trực Tuyến Nhanh (UC04)")
            card.pack(fill="x", pady=10)
            
            bf = ctk.CTkFrame(card, fg_color="transparent")
            bf.pack(fill="x", padx=15, pady=(0, 15))

            ctk.CTkLabel(bf, text="Chọn mã phòng:", text_color=CLR_TEXT_DARK).grid(row=0, column=0, padx=5)
            r_combo = ctk.CTkComboBox(bf, values=[], state="readonly", width=120, corner_radius=6)
            r_combo.grid(row=0, column=1, padx=5)
            
            def on_room_select(event):
                sel = tree.selection()
                if not sel: return
                row = tree.item(sel[0])['values']
                # row[0] là Mã phòng, điền tự động vào Combobox
                r_combo.set(row[0])

            # Gắn sự kiện click chuột trái vào bảng
            tree.bind("<ButtonRelease-1>", on_room_select)

            current_rooms = {"data": []}

            def do_search():
                ci, co = ci_e.get().strip(), co_e.get().strip()
                try:
                    Booking.validate_dates(ci, co)
                except ValueError as err:
                    return messagebox.showwarning("Thiếu thông tin", str(err))

                # Lấy toàn bộ phòng trống trong khoảng ngày này từ CSDL
                rooms = DBCustomerOperations.get_available_rooms(ci, co)
                
                # --- LOGIC LỌC PHÒNG ---
                selected_type = type_cb.get()
                if selected_type != "Tất cả":
                    rooms = [r for r in rooms if r['room_type'] == selected_type]
                
                current_rooms["data"] = rooms

                # Cập nhật giao diện
                for item in tree.get_children(): tree.delete(item)
                for r in rooms:
                    tree.insert("", "end", values=(r['room_id'], r['room_type'], f"{r['price']:,} VND"))

                r_combo.configure(values=[r['room_id'] for r in rooms])
                r_combo.set("")
                if not rooms:
                    messagebox.showinfo("Thông báo", "Không tìm thấy phòng trống cho lựa chọn này.")

            ctk.CTkButton(sf, text="🔍 TÌM PHÒNG", fg_color=CLR_PRIMARY, hover_color="#0b5ed7", font=("Segoe UI", 12, "bold"), corner_radius=6, command=do_search).grid(row=0, column=6, padx=15)

            def process_booking():
                ci, co = ci_e.get().strip(), co_e.get().strip()
                if not r_combo.get():
                    return messagebox.showwarning("Thiếu thông tin", "Vui lòng chọn 1 phòng trước khi đặt!")
                try:
                    _, _, so_dem = Booking.validate_dates(ci, co)
                except ValueError as err:
                    return messagebox.showerror("Lỗi", str(err))

                selected_r = next((r for r in current_rooms["data"] if r['room_id'] == r_combo.get()), None)
                if not selected_r:
                    return messagebox.showerror("Lỗi", "Phòng không hợp lệ!")

                # 1. Tìm ID hạng phòng (room_type_id) từ tên hạng phòng mà khách vừa chọn
                r_type_id = selected_r.get('room_type_id')
                if not r_type_id:
                    rt_name = selected_r.get('room_type', 'Phòng Đơn')
                    rt_map = {"Phòng Đơn": 1, "Phòng Đôi": 2, "Phòng VIP": 3}  # Backup nếu DB không trả ID
                    try:
                        for rt in DBAdminOperations.get_room_types():
                            rt_map[rt['name']] = rt['room_type_id']
                    except:
                        pass
                    r_type_id = rt_map.get(rt_name, 1)

                    # 2. Truyền vào đúng 3 biến đang có thật trong hàm này là: r_type_id, ci, và co
                    total = Booking.calculate_total(r_type_id, ci, co)

                if DBCustomerOperations.create_booking(self.current_user['account_id'], r_combo.get(), ci, co, total):
                    messagebox.showinfo("Thành công", f"Đặt phòng thành công!\nTổng thanh toán: {total:,} đ")
                    view_rooms_page()
                else:
                    messagebox.showerror("Lỗi", "Phòng đã bị người khác đặt trùng ngày!")

            ctk.CTkButton(bf, text="XÁC NHẬN ĐẶT", fg_color=CLR_SUCCESS, hover_color="#146c43", font=("Segoe UI", 12, "bold"), corner_radius=6, command=process_booking).grid(row=0, column=2, padx=15)

        def view_history_page():
            for w in content.winfo_children(): w.destroy()
            ctk.CTkLabel(content, text="LỊCH SỬ ĐẶT PHÒNG (UC05 - UC06)", font=("Segoe UI", 16, "bold"), text_color=CLR_TEXT_DARK).pack(anchor="w", pady=10)
            
            history = DBCustomerOperations.get_booking_history(self.current_user['account_id'])
            tree = ttk.Treeview(content, columns=("BID", "RID", "CI", "CO", "Total", "Status"), show="headings")
            tree.heading("BID", text="Mã Đơn")
            tree.heading("RID", text="Phòng")
            tree.heading("CI", text="Check-In")
            tree.heading("CO", text="Check-Out")
            tree.heading("Total", text="Tổng Chi Phí")
            tree.heading("Status", text="Trạng Thái")
            tree.pack(fill="both", expand=True, pady=10)
            
            for b in history:
                tree.insert("", "end", values=(b['booking_id'], b['room_id'], b['check_in'], b['check_out'], f"{b['total_amount']:,} đ", b['status']))
                
            def cancel_booking():
                sel = tree.selection()
                if not sel: return
                row = tree.item(sel[0])['values']
                if row[5] != "Booked": return messagebox.showerror("Lỗi", "Chỉ hủy được đơn đang ở trạng thái 'Booked'!")
                if messagebox.askyesno("Xác nhận", f"Hủy đơn đặt phòng #{row[0]}?"):
                    if DBCustomerOperations.cancel_booking(row[0], str(row[1])):
                        messagebox.showinfo("Thành công", "Đã hủy đơn đặt phòng!"); view_history_page()
                        
            ctk.CTkButton(content, text="❌ HỦY ĐƠN ĐANG CHỌN", fg_color=CLR_DANGER, hover_color="#c82333", font=("Segoe UI", 12, "bold"), corner_radius=6, command=cancel_booking).pack(anchor="w", pady=5)

        def view_profile_page():
            for w in content.winfo_children(): w.destroy()
            card = self.create_card(content, "THÔNG TIN HỒ SƠ CÁ NHÂN (UC08)")
            card.pack(pady=30, padx=50, fill="x")
            
            pf = ctk.CTkFrame(card, fg_color="transparent")
            pf.pack(fill="x", padx=15, pady=(0, 15))

            ctk.CTkLabel(pf, text="Họ tên thành viên:", text_color=CLR_TEXT_DARK).pack(anchor="w", pady=(5,0))
            n_e = ctk.CTkEntry(pf, width=300, corner_radius=6)
            n_e.insert(0, self.current_user.get('full_name', ''))
            n_e.pack(anchor="w", pady=5)
            
            ctk.CTkLabel(pf, text="Email liên hệ:", text_color=CLR_TEXT_DARK).pack(anchor="w", pady=(5,0))
            text_email = ctk.CTkEntry(pf, width=300, corner_radius=6)
            text_email.insert(0, self.current_user.get('email', ''))
            text_email.pack(anchor="w", pady=5)

            # --- PHẦN THÊM MỚI ---
            ctk.CTkLabel(pf, text="Số điện thoại:", text_color=CLR_TEXT_DARK).pack(anchor="w", pady=(5,0))
            text_phone = ctk.CTkEntry(pf, width=300, corner_radius=6)
            text_phone.insert(0, self.current_user.get('phone', ''))
            text_phone.pack(anchor="w", pady=5)

            ctk.CTkLabel(pf, text="CCCD:", text_color=CLR_TEXT_DARK).pack(anchor="w", pady=(5,0))
            text_cccd = ctk.CTkEntry(pf, width=300, corner_radius=6)
            text_cccd.insert(0, self.current_user.get('cccd', ''))
            text_cccd.pack(anchor="w", pady=5)
            # ----------------------
            
            def update():
                try:
                    # Đã sửa: Validate đủ 4 trường
                    User.validate_profile_update(n_e.get(), text_email.get(), text_phone.get(), text_cccd.get())
                except ValueError as err:
                    return messagebox.showwarning("Thiếu thông tin", str(err))
                    
                # Gọi hàm update kèm SĐT và CCCD
                if DBCustomerOperations.update_profile(self.current_user['account_id'], n_e.get(), text_email.get(), text_phone.get(), text_cccd.get()):
                    messagebox.showinfo("Thành công", "Cập nhật tài khoản thành công!")
                    # Lưu lại thay đổi vào session
                    self.current_user['full_name'] = n_e.get()
                    self.current_user['email'] = text_email.get()
                    self.current_user['phone'] = text_phone.get()
                    self.current_user['cccd'] = text_cccd.get()
                    self.show_customer_dashboard()

            ctk.CTkButton(pf, text="💾 CẬP NHẬT HỒ SƠ", fg_color=CLR_PRIMARY, font=("Segoe UI", 12, "bold"), corner_radius=6, command=update).pack(anchor="w", pady=15)

        def view_support_page():
            for w in content.winfo_children(): w.destroy()
            
            c1 = self.create_card(content,"Gửi Yêu Cầu Hỗ Trợ Kỹ Thuật (UC09)")
            c1.pack(fill="x", pady=10)
            
            f1 = ctk.CTkFrame(c1, fg_color="transparent")
            f1.pack(fill="x", padx=15, pady=(0, 15))
            
            ctk.CTkLabel(f1, text="Tiêu đề:", text_color=CLR_TEXT_DARK).grid(row=0, column=0, padx=5)
            sub = ctk.CTkEntry(f1, width=150, corner_radius=6); sub.grid(row=0, column=1, padx=5)
            ctk.CTkLabel(f1, text="Nội dung:", text_color=CLR_TEXT_DARK).grid(row=0, column=2, padx=5)
            msg = ctk.CTkEntry(f1, width=250, corner_radius=6); msg.grid(row=0, column=3, padx=5)
            
            def send_sp():
                try:
                    SupportRequest.validate(sub.get(), msg.get())
                    if DBCustomerOperations.send_support_request(self.current_user['account_id'], sub.get(), msg.get()):
                        messagebox.showinfo("Thành công", "Đã gửi phiếu hỗ trợ!")
                        sub.delete(0, 'end'); msg.delete(0, 'end')
                except ValueError as err: messagebox.showwarning("Lỗi", str(err))
            ctk.CTkButton(f1, text="GỬI PHIẾU", fg_color=CLR_WARNING, text_color=CLR_TEXT_DARK, font=("Segoe UI", 12, "bold"), corner_radius=6, command=send_sp).grid(row=0, column=4, padx=10)

            c2 = self.create_card(content, "Đánh Giá Chất Lượng Dịch Vụ (UC10)")
            c2.pack(fill="x", pady=15)
            
            f2 = ctk.CTkFrame(c2, fg_color="transparent")
            f2.pack(fill="x", padx=15, pady=(0, 15))

            ctk.CTkLabel(f2, text="Mã đơn phòng:", text_color=CLR_TEXT_DARK).grid(row=0, column=0, padx=5)
            b_id = ctk.CTkEntry(f2, width=100, corner_radius=6); b_id.grid(row=0, column=1, padx=5)
            ctk.CTkLabel(f2, text="Số Sao (1-5):", text_color=CLR_TEXT_DARK).grid(row=0, column=2, padx=5)
            stars = ctk.CTkComboBox(f2, values=["5", "4", "3", "2", "1"], state="readonly", width=80, corner_radius=6); stars.grid(row=0, column=3, padx=5)
            
            def send_rt():
                try:
                    b_id_int = int(b_id.get())
                    score = int(stars.get())
                    Rating.validate_score(score)
                    if DBCustomerOperations.send_service_rating(b_id_int, score, "Khách hàng review"):
                        messagebox.showinfo("Cảm ơn", "Gửi đánh giá thành công!")
                        b_id.delete(0, 'end')
                except ValueError: messagebox.showerror("Lỗi", "Dữ liệu không hợp lệ!")
                except Exception: messagebox.showerror("Lỗi", "Mã đơn không tồn tại!")
            ctk.CTkButton(f2, text="⭐ GỬI ĐÁNH GIÁ", fg_color="purple", font=("Segoe UI", 12, "bold"), corner_radius=6, command=send_rt).grid(row=0, column=4, padx=10)

        # Gắn menu
        self.add_menu_button(sidebar, "🏨 Xem Phòng Trống (UC07)", view_rooms_page)
        self.add_menu_button(sidebar, "📋 Lịch Sử Đặt & Hủy (UC05/6)", view_history_page)
        self.add_menu_button(sidebar, "👤 Sửa Hồ Sơ Cá Nhân (UC08)", view_profile_page)
        self.add_menu_button(sidebar, "🛠️ Gửi Đánh Giá/Hỗ Trợ (UC09/10)", view_support_page)
        view_rooms_page()

    # =========================================================================
    # HÀM DÙNG CHUNG: CÁC CHỨC NĂNG NGHIỆP VỤ LỄ TÂN (STAFF & ADMIN ĐỀU CÓ)
    # =========================================================================
    def _get_shared_staff_pages(self, content):
        """Đóng gói các trang của Lễ tân để Admin có thể tái sử dụng dễ dàng"""
        
        def page_search_bookings():
            for w in content.winfo_children(): w.destroy()
            ctk.CTkLabel(content, text="TRA CỨU & XỬ LÝ ĐƠN ĐẶT PHÒNG", font=("Segoe UI", 16, "bold"), text_color=CLR_TEXT_DARK).pack(anchor="w", pady=10)
            
            sf = ctk.CTkFrame(content, fg_color="transparent")
            sf.pack(fill="x", pady=5)
            
            ctk.CTkLabel(sf, text="Từ khóa:").pack(side="left", padx=5)
            kw = ctk.CTkEntry(sf, width=150, corner_radius=6); kw.pack(side="left", padx=5)
            
            ctk.CTkLabel(sf, text="Lọc trạng thái:").pack(side="left", padx=(15,5))
            st_filter = ctk.CTkComboBox(sf, values=["Tất cả", "Booked", "Checked In", "Completed", "Canceled"], state="readonly", width=120)
            st_filter.set("Tất cả")
            st_filter.pack(side="left", padx=5)
            
            tree = ttk.Treeview(content, columns=("BID", "Name", "RID", "CI", "CO", "Status"), show="headings")
            for col, text in [("BID", "Mã Đơn"), ("Name", "Khách Hàng"), ("RID", "Mã Phòng"), ("CI", "Check-In"), ("CO", "Check-Out"), ("Status", "Trạng Thái")]:
                tree.heading(col, text=text)
            tree.pack(fill="both", expand=True, pady=10)
            
            def do_search():
                res = DBStaffOperations.search_bookings(kw.get().strip())
                f_st = st_filter.get()
                for item in tree.get_children(): tree.delete(item)
                for r in res:
                    # Logic lọc trạng thái tại UI
                    if f_st != "Tất cả" and r['status'] != f_st: continue
                    tree.insert("", "end", values=(r['booking_id'], r['full_name'], r['room_id'], r['check_in'], r['check_out'], r['status']))
            
            ctk.CTkButton(sf, text="🔍 TÌM LỌC", fg_color=CLR_PRIMARY, command=do_search).pack(side="left", padx=10)
            do_search()
        
            # UC12: BẮT SỰ KIỆN CLICK ĐÚP CHUỘT MỞ POPUP CHI TIẾT
            def on_tree_double_click(event):
                sel = tree.selection()
                if not sel: return
                row = tree.item(sel[0])['values']
                booking_id = row[0]
                
                details = DBStaffOperations.get_booking_details(booking_id)
                if not details:
                    return messagebox.showerror("Lỗi", "Không thể lấy dữ liệu chi tiết!")
                    
                # Tạo cửa sổ Popup (Toplevel) nổi lên trên
                popup = ctk.CTkToplevel(content)
                popup.title(f"Chi Tiết Hóa Đơn #{booking_id}")
                popup.geometry("450x550")
                popup.attributes("-topmost", True) # Giữ popup luôn ở trên cùng
                popup.grab_set() # Khóa tương tác với cửa sổ nền (Modal window)
                
                ctk.CTkLabel(popup, text=f"HÓA ĐƠN ĐẶT PHÒNG #{booking_id}", font=("Segoe UI", 20, "bold"), text_color=CLR_PRIMARY).pack(pady=(20, 10))
                
                # Khung Card chứa thông tin
                info_frame = ctk.CTkFrame(popup, fg_color=CLR_CARD, corner_radius=10, border_width=1, border_color="#e9ecef")
                info_frame.pack(fill="both", expand=True, padx=20, pady=10)
                
                def add_row(parent, label, value, color=CLR_TEXT_DARK, bold=False):
                    f = ctk.CTkFrame(parent, fg_color="transparent")
                    f.pack(fill="x", pady=8, padx=15)
                    ctk.CTkLabel(f, text=label, font=("Segoe UI", 13)).pack(side="left")
                    fnt = ("Segoe UI", 13, "bold") if bold else ("Segoe UI", 13)
                    ctk.CTkLabel(f, text=str(value), font=fnt, text_color=color).pack(side="right")
                    
                add_row(info_frame, "Khách hàng:", details['full_name'], bold=True)
                add_row(info_frame, "Email liên hệ:", details['email'])
                add_row(info_frame, "Phòng / Hạng:", f"{details['room_id']} ({details['room_type']})")
                
                add_row(info_frame, "Ngày nhận (CI):", details['check_in'].strftime("%Y-%m-%d") if isinstance(details['check_in'], datetime) else details['check_in'])
                add_row(info_frame, "Ngày trả (CO):", details['check_out'].strftime("%Y-%m-%d") if isinstance(details['check_out'], datetime) else details['check_out'])
                
                # Tính số đêm thực tế
                so_dem = (details['check_out'] - details['check_in']).days if isinstance(details['check_in'], datetime) else "N/A"
                add_row(info_frame, "Thời gian lưu trú:", f"{so_dem} đêm")
                
                add_row(info_frame, "Ngày tạo đơn:", details['created_at'].strftime("%Y-%m-%d %H:%M") if hasattr(details['created_at'], 'strftime') else details['created_at'])
                
                # Phân loại màu trạng thái
                status_color = CLR_SUCCESS if details['status'] == 'Completed' else CLR_PRIMARY if details['status'] == 'Checked In' else CLR_WARNING if details['status'] == 'Booked' else CLR_DANGER
                add_row(info_frame, "Trạng thái đơn:", details['status'], color=status_color, bold=True)
                
                # Đường kẻ ngang phân cách
                ctk.CTkFrame(info_frame, height=2, fg_color="#e9ecef").pack(fill="x", pady=10, padx=15)
                
                # Tổng tiền
                add_row(info_frame, "TỔNG THANH TOÁN:", f"{details['total_amount']:,} VND", color=CLR_DANGER, bold=True)
                
                # Nút đóng
                ctk.CTkButton(popup, text="ĐÓNG CỬA SỔ", fg_color="#6c757d", hover_color="#5a6268", font=("Segoe UI", 12, "bold"), command=popup.destroy).pack(pady=(5, 20))

            # Gắn sự kiện click đúp vào Treeview
            tree.bind("<Double-1>", on_tree_double_click)
            # =========================================================

            action_frame = ctk.CTkFrame(content, fg_color="transparent")
       
            
        
        
        def page_room_cleaning():
            for w in content.winfo_children(): w.destroy()
            card = self.create_card(content, "CẬP NHẬT TRẠNG THÁI BUỒNG PHÒNG")
            card.pack(pady=30, padx=50, fill="x")
            f = ctk.CTkFrame(card, fg_color="transparent"); f.pack(fill="x", padx=20, pady=(0, 20))
            ctk.CTkLabel(f, text="Nhập số phòng:", text_color=CLR_TEXT_DARK).pack(anchor="w", pady=(5,0))
            r_id = ctk.CTkEntry(f, width=250, corner_radius=6); r_id.pack(anchor="w", pady=5)
            ctk.CTkLabel(f, text="Trạng thái mới:", text_color=CLR_TEXT_DARK).pack(anchor="w", pady=(5,0))
            st_cb = ctk.CTkComboBox(f, values=["Available", "Cleaning", "Maintenance", "Occupied"], state="readonly", width=250)
            st_cb.pack(anchor="w", pady=5)
            def save():
                if DBStaffOperations.update_room_status(r_id.get().strip(), st_cb.get()): messagebox.showinfo("Thành công", "Đã đồng bộ!")
                else: messagebox.showerror("Lỗi", "Kiểm tra lại số phòng!")
            ctk.CTkButton(f, text="LƯU CẬP NHẬT", fg_color=CLR_SUCCESS, font=("Segoe UI", 12, "bold"), command=save).pack(anchor="w", pady=15)

        def page_support_and_special():
            # (Giữ nguyên form hỗ trợ và yêu cầu đặc biệt như code cũ)
            for w in content.winfo_children(): w.destroy()
            c1 = self.create_card(content, "Phản Hồi Trợ Giúp Khách Hàng")
            c1.pack(fill="x", pady=10)
            f1 = ctk.CTkFrame(c1, fg_color="transparent"); f1.pack(fill="x", padx=15, pady=(0, 15))
            ctk.CTkLabel(f1, text="Mã phiếu:").grid(row=0, column=0, padx=5); p_id = ctk.CTkEntry(f1, width=80); p_id.grid(row=0, column=1, padx=5)
            ctk.CTkLabel(f1, text="Phản hồi:").grid(row=0, column=2, padx=5); txt = ctk.CTkEntry(f1, width=250); txt.grid(row=0, column=3, padx=5)
            ctk.CTkButton(f1, text="GỬI ĐÁP LỜI", fg_color="orange", text_color="black", command=lambda: DBStaffOperations.reply_support_request(int(p_id.get()), txt.get())).grid(row=0, column=4, padx=10)

        def page_view_ratings():
            """TÍNH NĂNG MỚI: XEM ĐÁNH GIÁ (Cả Admin và Staff đều dùng được)"""
            for w in content.winfo_children(): w.destroy()
            ctk.CTkLabel(content, text="QUẢN LÝ ĐÁNH GIÁ DỊCH VỤ", font=("Segoe UI", 16, "bold"), text_color=CLR_TEXT_DARK).pack(anchor="w", pady=10)
            tree = ttk.Treeview(content, columns=("ID", "Name", "Score", "Comment"), show="headings")
            for col, text in [("ID", "Mã Đơn"), ("Name", "Tên Khách Hàng"), ("Score", "Đánh Giá"), ("Comment", "Nội Dung Bình Luận")]:
                tree.heading(col, text=text)
            tree.column("ID", width=80); tree.column("Score", width=80); tree.column("Comment", width=400)
            tree.pack(fill="both", expand=True, pady=10)
            
            for r in DBStaffOperations.get_all_ratings():
                tree.insert("", "end", values=(r['booking_id'], r['full_name'], f"{r['score']} ⭐", r['comment']))

        # Trả về các function để gán vào menu
        return {
            "search": page_search_bookings,
            "clean": page_room_cleaning,
            "support": page_support_and_special,
            "ratings": page_view_ratings
        }


    # =========================================================================
    # PHÂN HỆ: LỄ TÂN (GỌI HÀM DÙNG CHUNG)
    # =========================================================================
    def show_staff_dashboard(self):
        sidebar, content = self.build_dashboard_base("HỆ THỐNG NGHIỆP VỤ NHÂN VIÊN", "teal")
        pages = self._get_shared_staff_pages(content)
        
        self.add_menu_button(sidebar, "🔍 Tìm Kiếm & Check-in", pages["search"])
        self.add_menu_button(sidebar, "🧹 Quản Lý Dọn Phòng", pages["clean"])
        self.add_menu_button(sidebar, "💬 Hỗ Trợ & Yêu Cầu", pages["support"])
        self.add_menu_button(sidebar, "⭐ Xem Đánh Giá Khách", pages["ratings"]) # Nút mới
        pages["search"]()


    # =========================================================================
    # PHÂN HỆ: ADMIN (KẾ THỪA STAFF + CÁC QUYỀN CAO NHẤT + TẠO ACCOUNT)
    # =========================================================================
    def show_admin_dashboard(self):
        sidebar, content = self.build_dashboard_base("BAN QUẢN TRỊ TOÀN DIỆN (ADMIN)", "darkred")
        staff_pages = self._get_shared_staff_pages(content) # Kế thừa toàn bộ view của Staff
        
        def page_revenue_report():
            for w in content.winfo_children(): w.destroy()
            ctk.CTkLabel(content, text="DASHBOARD TỔNG QUAN & DOANH THU", font=("Segoe UI", 16, "bold"), text_color=CLR_TEXT_DARK).pack(anchor="w", pady=10)
            
            # --- KPI CARDS ---
            kpi_frame = ctk.CTkFrame(content, fg_color="transparent")
            kpi_frame.pack(fill="x", pady=5)
            users, rooms, bookings = DBAdminOperations.get_dashboard_kpi()
            
            def make_kpi(parent, title, val, color):
                frm = ctk.CTkFrame(parent, fg_color=color, corner_radius=10, width=200, height=80)
                frm.pack(side="left", padx=10, expand=True, fill="both")
                frm.pack_propagate(False)
                ctk.CTkLabel(frm, text=title, font=("Segoe UI", 12, "bold"), text_color=CLR_TEXT_LIGHT).pack(pady=(10,0))
                ctk.CTkLabel(frm, text=str(val), font=("Segoe UI", 24, "bold"), text_color=CLR_TEXT_LIGHT).pack()
                
            make_kpi(kpi_frame, "👥 TỔNG TÀI KHOẢN", users, CLR_PRIMARY)
            make_kpi(kpi_frame, "🏨 PHÒNG ĐANG TRỐNG", rooms, CLR_SUCCESS)
            make_kpi(kpi_frame, "📋 ĐƠN ĐẶT HÔM NAY", bookings, CLR_WARNING)

            # --- FORM DOANH THU ---
            rf = self.create_card(content, "Báo Cáo Doanh Thu Chi Tiết (UC16)")
            rf.pack(fill="x", pady=15)
            inner = ctk.CTkFrame(rf, fg_color="transparent")
            inner.pack(fill="x", padx=15, pady=(0, 15))
            
            ctk.CTkLabel(inner, text="Từ ngày:").grid(row=0, column=0, padx=5)
            s_d = ctk.CTkEntry(inner, width=120)
            s_d.insert(0, "2026-01-01")
            s_d.grid(row=0, column=1)
            
            ctk.CTkLabel(inner, text="Đến ngày:").grid(row=0, column=2, padx=5)
            e_d = ctk.CTkEntry(inner, width=120)
            e_d.insert(0, datetime.now().strftime("%Y-%m-%d"))
            e_d.grid(row=0, column=3)
            
            lbl_res = ctk.CTkLabel(content, text="Tổng doanh thu: 0 VND", font=("Segoe UI", 16, "bold"), text_color=CLR_SUCCESS)
            lbl_res.pack(pady=5)
            
            # --- BẢNG CHI TIẾT DOANH THU (TREEVIEW) ---
            tree = ttk.Treeview(content, columns=("BID", "Name", "RID", "Amount", "Date"), show="headings", height=10)
            for col, text in [("BID", "Mã Đơn"), ("Name", "Khách Hàng"), ("RID", "Mã Phòng"), ("Amount", "Doanh Thu"), ("Date", "Ngày Tạo")]:
                tree.heading(col, text=text)
            tree.pack(fill="both", expand=True, pady=10)

            def do_query():
                start = s_d.get().strip()
                end = e_d.get().strip()
                
                # 1. Cập nhật tổng số tiền
                # Lưu ý: Thêm ' 23:59:59' để lấy hết ngày cuối
                total = DBAdminOperations.get_revenue_report(start + ' 00:00:00', end + ' 23:59:59')
                lbl_res.configure(text=f"Tổng doanh thu: {total:,.0f} VND")
                
                # 2. Xóa dữ liệu cũ trên bảng
                for item in tree.get_children(): 
                    tree.delete(item)
                
                # 3. Nạp dữ liệu chi tiết mới
                details = DBAdminOperations.get_revenue_details(start, end)
                for r in details:
                    date_str = r['created_at'].strftime("%Y-%m-%d %H:%M") if hasattr(r['created_at'], 'strftime') else str(r['created_at'])
                    tree.insert("", "end", values=(r['booking_id'], r['full_name'], r['room_id'], f"{r['total_amount']:,.0f} VND", date_str))

            ctk.CTkButton(inner, text="📊 TRUY VẤN", fg_color=CLR_SUCCESS, command=do_query).grid(row=0, column=4, padx=15)
            
        def page_room_structure():
            # Giữ nguyên code Quản lý cơ cấu phòng cũ
            pass 

        
        def page_account_manage():
            for w in content.winfo_children(): w.destroy()
            ctk.CTkLabel(content, text="QUẢN TRỊ TÀI KHOẢN & PHÂN QUYỀN (UC18, UC22)", font=("Segoe UI", 16, "bold"), text_color=CLR_TEXT_DARK).pack(anchor="w", pady=10)
            
            # 1. Bảng danh sách tài khoản (Treeview)
            tree = ttk.Treeview(content, columns=("ID", "Name", "Email", "Role", "Status"), show="headings", height=8)
            for col, text in [("ID", "Mã ID"), ("Name", "Họ Tên"), ("Email", "Email"), ("Role", "Vai Trò"), ("Status", "Trạng Thái")]:
                tree.heading(col, text=text)
            tree.pack(fill="x", pady=5)
            
            def load_accounts():
                for item in tree.get_children(): tree.delete(item)
                for a in DBAdminOperations.get_all_accounts():
                    tree.insert("", "end", values=(a['account_id'], a['full_name'], a['email'], a['role'], a['status']))
            load_accounts()

            # 2. Form cập nhật Quyền & Trạng thái
            card = self.create_card(content, "Cập Nhật Vai Trò & Trạng Thái Nhanh")
            card.pack(fill="x", pady=10)
            f2 = ctk.CTkFrame(card, fg_color="transparent"); f2.pack(fill="x", padx=15, pady=(0, 15))
            
            ctk.CTkLabel(f2, text="Mã ID:").grid(row=0, column=0, padx=5)
            acc_id = ctk.CTkEntry(f2, width=80, state="normal"); acc_id.grid(row=0, column=1, padx=5)
            
            ctk.CTkLabel(f2, text="Vai trò mới:").grid(row=0, column=2, padx=5)
            role_cb = ctk.CTkComboBox(f2, values=["Customer", "Staff", "Admin"], state="readonly", width=120); role_cb.grid(row=0, column=3, padx=5)
            
            ctk.CTkLabel(f2, text="Trạng thái:").grid(row=0, column=4, padx=5)
            st_cb = ctk.CTkComboBox(f2, values=["Active", "Inactive"], state="readonly", width=100); st_cb.grid(row=0, column=5, padx=5)

            def on_tree_click(event):
                sel = tree.selection()
                if not sel: return
                row = tree.item(sel[0])['values']
                acc_id.delete(0, 'end'); acc_id.insert(0, row[0])
                role_cb.set(row[3]); st_cb.set(row[4])
            tree.bind("<ButtonRelease-1>", on_tree_click)

            def apply():
                if not acc_id.get(): return messagebox.showwarning("Lỗi", "Chọn 1 tài khoản từ bảng!")
                if DBAdminOperations.update_role_and_status(int(acc_id.get()), role_cb.get(), st_cb.get()):
                    messagebox.showinfo("Thành công", f"Đã cập nhật tài khoản #{acc_id.get()}!")
                    load_accounts()
            ctk.CTkButton(f2, text="💾 LƯU CẬP NHẬT", fg_color=CLR_DANGER, command=apply).grid(row=0, column=6, padx=15)
        
        def page_special_requests():
            for w in content.winfo_children(): w.destroy()
            ctk.CTkLabel(content, text="DUYỆT YÊU CẦU DỊCH VỤ ĐẶC BIỆT (UC25)", font=("Segoe UI", 16, "bold"), text_color=CLR_TEXT_DARK).pack(anchor="w", pady=10)

            # Bảng danh sách phiếu chờ duyệt
            tree = ttk.Treeview(content, columns=("ID", "Room", "Guest", "Subject", "Status"), show="headings", height=8)
            for col, text in [("ID", "Mã Phiếu"), ("Room", "Phòng"), ("Guest", "Khách Hàng"), ("Subject", "Yêu Cầu"), ("Status", "Trạng Thái")]:
                tree.heading(col, text=text)
            tree.column("ID", width=80); tree.column("Room", width=80); tree.column("Status", width=100)
            tree.pack(fill="x", pady=5)
            
            def load_requests():
                for item in tree.get_children(): tree.delete(item)
                for req in DBAdminOperations.get_pending_special_requests():
                    tree.insert("", "end", values=(req['request_id'], req['room_id'], req['full_name'], req['subject'], req['status']))
            load_requests()

            # Form thao tác Duyệt / Từ chối
            card = self.create_card(content, "Xử Lý Phiếu Yêu Cầu")
            card.pack(fill="x", pady=10)
            f_action = ctk.CTkFrame(card, fg_color="transparent")
            f_action.pack(fill="x", padx=15, pady=15)

            ctk.CTkLabel(f_action, text="Mã Phiếu:").grid(row=0, column=0, padx=5)
            req_id_entry = ctk.CTkEntry(f_action, width=80)
            req_id_entry.grid(row=0, column=1, padx=5)

            ctk.CTkLabel(f_action, text="Phản hồi của Admin:").grid(row=0, column=2, padx=5)
            resp_entry = ctk.CTkEntry(f_action, width=250, placeholder_text="Nhập lý do duyệt/từ chối...")
            resp_entry.grid(row=0, column=3, padx=5)
            
            # Click vào bảng tự động điền Mã Phiếu
            def on_tree_click(event):
                sel = tree.selection()
                if not sel: return
                row = tree.item(sel[0])['values']
                req_id_entry.delete(0, 'end'); req_id_entry.insert(0, row[0])
            tree.bind("<ButtonRelease-1>", on_tree_click)

            def process(status_action):
                req_id = req_id_entry.get().strip()
                resp = resp_entry.get().strip()
                if not req_id: return messagebox.showwarning("Lỗi", "Vui lòng chọn 1 phiếu từ bảng!")
                if not resp: return messagebox.showwarning("Lỗi", "Vui lòng nhập phản hồi cho khách!")
                
                # Quy tắc từ Model (Admin chỉ được duyệt phiếu Pending)
                try:
                    if status_action == "Approved": Admin.approve_special_request("Pending")
                    else: Admin.reject_special_request("Pending")
                except ValueError as err:
                    return messagebox.showwarning("Lỗi", str(err))

                if DBAdminOperations.process_special_request(int(req_id), resp, status_action):
                    messagebox.showinfo("Thành công", f"Đã {status_action} (Xử lý xong) yêu cầu #{req_id}!")
                    req_id_entry.delete(0, 'end'); resp_entry.delete(0, 'end')
                    load_requests() # Tải lại bảng để phiếu biến mất
                else:
                    messagebox.showerror("Lỗi", "Lỗi xử lý cơ sở dữ liệu!")

            ctk.CTkButton(f_action, text="✅ PHÊ DUYỆT", fg_color=CLR_SUCCESS, hover_color="#146c43", font=("Segoe UI", 12, "bold"), command=lambda: process("Approved")).grid(row=0, column=4, padx=10)
            ctk.CTkButton(f_action, text="❌ TỪ CHỐI", fg_color=CLR_DANGER, hover_color="#c82333", font=("Segoe UI", 12, "bold"), command=lambda: process("Rejected")).grid(row=0, column=5, padx=10)    
    
        # -- GẮN MENU CHO ADMIN --
        # 1. Các menu kế thừa từ Staff
        self.add_menu_button(sidebar, "🔍 Xử lý Check-in/out", staff_pages["search"])
        self.add_menu_button(sidebar, "🧹 Quản Lý Dọn Phòng", staff_pages["clean"])
        self.add_menu_button(sidebar, "💬 Hỗ Trợ & Yêu Cầu", staff_pages["support"])
        self.add_menu_button(sidebar, "⭐ Xem Đánh Giá Khách", staff_pages["ratings"])
        
        # 2. Các menu độc quyền của Admin
        self.add_menu_button(sidebar, "📈 Báo Cáo Doanh Thu (UC16)", page_revenue_report)
        self.add_menu_button(sidebar, "🔒 Quản Lý Tài Khoản (Tạo/Khóa)", page_account_manage)
        self.add_menu_button(sidebar, "📝 Duyệt Yêu Cầu (UC25)", page_special_requests)
        self.add_menu_button(sidebar, "💰 Cấu Hình Giá Động (UC18)", lambda: self.show_pricing_config_page(content))
        page_revenue_report()

    def show_pricing_config_page(self, parent_frame):
        """Màn hình cấu hình giá động thông minh cho Admin (Use Case 18)"""
        for widget in parent_frame.winfo_children():
            widget.destroy()

        import customtkinter as ctk
        from tkinter import messagebox, ttk

        lbl_title = ctk.CTkLabel(parent_frame, text="💰 QUẢN LÝ CẤU HÌNH GIÁ ĐỘNG (NGÀY THƯỜNG - CUỐI TUẦN - NGÀY LỄ)",
                                 font=("Segoe UI", 18, "bold"), text_color="#0d6efd")
        lbl_title.pack(pady=15, anchor="w", padx=20)

        # ---- Khung chọn hạng phòng ----
        top_frame = ctk.CTkFrame(parent_frame, fg_color="#ffffff", corner_radius=10)
        top_frame.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(top_frame, text="Chọn hạng phòng cấu hình:", font=("Segoe UI", 12, "bold")).pack(side="left",
                                                                                                      padx=15, pady=15)

        try:
            room_types = DBAdminOperations.get_room_types()
        except:
            room_types = [{"room_type_id": 1, "name": "Phòng Đơn"}, {"room_type_id": 2, "name": "Phòng Đôi"},
                           {"room_type_id": 3, "name": "Phòng VIP"}]

        rt_map = {rt['name']: rt['room_type_id'] for rt in room_types}
        combo_rt = ctk.CTkComboBox(top_frame, values=list(rt_map.keys()), width=180)
        combo_rt.pack(side="left", padx=5, pady=15)

        # ---- Vùng 1: Cấu hình giá ngày thường & hệ số cuối tuần ----
        config_frame = ctk.CTkFrame(parent_frame, fg_color="#ffffff")
        config_frame.pack(fill="x", padx=20, pady=10)

        ctk.CTkLabel(config_frame, text="Giá ngày thường (VNĐ):").grid(row=0, column=0, padx=10, pady=15, sticky="e")
        entry_base_price = ctk.CTkEntry(config_frame, width=120)
        entry_base_price.grid(row=0, column=1, padx=5, pady=15)

        ctk.CTkLabel(config_frame, text="Hệ số cuối tuần (T6-CN):").grid(row=0, column=2, padx=15, pady=15, sticky="e")
        entry_weekend_mult = ctk.CTkEntry(config_frame, width=80, placeholder_text="VD: 1.2")
        entry_weekend_mult.grid(row=0, column=3, padx=5, pady=15)

        # ---- Vùng 2: Cấu hình bảng ngày lễ tết ----
        holiday_frame = ctk.CTkFrame(parent_frame, fg_color="#ffffff")
        holiday_frame.pack(fill="both", expand=True, padx=20, pady=10)

        f_input = ctk.CTkFrame(holiday_frame, fg_color="transparent")
        f_input.pack(fill="x", padx=10, pady=10)

        ctk.CTkLabel(f_input, text="Tên dịp lễ:").grid(row=0, column=0, padx=5, pady=5)
        entry_holiday_name = ctk.CTkEntry(f_input, width=120)
        entry_holiday_name.grid(row=0, column=1, padx=5, pady=5)

        ctk.CTkLabel(f_input, text="Từ ngày:").grid(row=0, column=2, padx=5, pady=5)
        entry_start = ctk.CTkEntry(f_input, width=90, placeholder_text="YYYY-MM-DD")
        entry_start.grid(row=0, column=3, padx=5, pady=5)

        ctk.CTkLabel(f_input, text="Đến ngày:").grid(row=0, column=4, padx=5, pady=5)
        entry_end = ctk.CTkEntry(f_input, width=90, placeholder_text="YYYY-MM-DD")
        entry_end.grid(row=0, column=5, padx=5, pady=5)

        ctk.CTkLabel(f_input, text="Hệ số lễ:").grid(row=0, column=6, padx=5, pady=5)
        entry_holiday_mult = ctk.CTkEntry(f_input, width=60, placeholder_text="VD: 1.5")
        entry_holiday_mult.grid(row=0, column=7, padx=5, pady=5)

        tree_frame = ctk.CTkFrame(holiday_frame)
        tree_frame.pack(fill="both", expand=True, padx=10, pady=5)

        # ---- Định nghĩa các cột của bảng Treeview ----
        columns = ("id", "room_type", "name", "start", "end", "multiplier")
        tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=5)

        tree.heading("id", text="ID")
        tree.heading("room_type", text="Hạng Phòng")
        tree.heading("name", text="Tên Ngày Lễ/Tết")
        tree.heading("start", text="Từ ngày")
        tree.heading("end", text="Đến ngày")
        tree.heading("multiplier", text="Hệ Số Nhân Giá")

        tree.column("id", width=40, anchor="center")
        tree.column("room_type", width=110, anchor="center")
        tree.column("name", width=150, anchor="w")
        tree.column("start", width=100, anchor="center")
        tree.column("end", width=100, anchor="center")
        tree.column("multiplier", width=100, anchor="center")
        tree.pack(fill="both", expand=True)

        # ---- Hàm làm mới giao diện và nạp danh sách ngày lễ ----
        def on_room_type_change(*args):
            id_to_name = {v: k for k, v in rt_map.items()}
            current_selection = combo_rt.get()
            if current_selection:
                rt_id = rt_map.get(current_selection, 1)
                from db_connection import get_connection
                conn = get_connection()
                cursor = conn.cursor(dictionary=True)
                try:
                    cursor.execute("SELECT price, weekend_multiplier FROM RoomType WHERE room_type_id = %s", (rt_id,))
                    res = cursor.fetchone()
                    if res:
                        entry_base_price.delete(0, 'end')
                        entry_base_price.insert(0, str(int(res['price'])))
                        entry_weekend_mult.delete(0, 'end')
                        entry_weekend_mult.insert(0, str(res['weekend_multiplier']))
                except Exception as e:
                    messagebox.showerror("Lỗi CSDL RoomType", f"Không thể tải giá gốc phòng từ MySQL do:\n{str(e)}")
                finally:
                    cursor.close()
                    conn.close()

            # Nạp dữ liệu ngày lễ xuống bảng Treeview
            for item in tree.get_children():
                tree.delete(item)
            from db_connection import get_connection
            conn = get_connection()
            cursor = conn.cursor(dictionary=True)
            try:
                cursor.execute("SELECT * FROM HolidayPricing")
                holidays = cursor.fetchall()
                for h in holidays:
                    rt_display_name = id_to_name.get(h['room_type_id'], f"Mã phòng: {h['room_type_id']}")
                    tree.insert("", "end", values=(
                        h['holiday_id'],
                        rt_display_name,
                        h['event_name'],
                        h['start_date'],
                        h['end_date'],
                        f"x {h['price_multiplier']}"
                    ))
            except Exception as e:
                messagebox.showerror("Lỗi CSDL HolidayPricing", f"Không thể hiển thị dữ liệu lên bảng do lệch cột hoặc lỗi SQL:\n{str(e)}")
            finally:
                cursor.close()
                conn.close()

        # ---- Cấu hình các nút chức năng bấm ----
        def save_base_and_weekend():
            rt_id = rt_map.get(combo_rt.get(), 1)
            try:
                from db_connection import get_connection
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("UPDATE RoomType SET price = %s, weekend_multiplier = %s WHERE room_type_id = %s",
                               (float(entry_base_price.get()), float(entry_weekend_mult.get()), rt_id))
                conn.commit()
                cursor.close()
                conn.close()
                messagebox.showinfo("Thành công", "Đã lưu cấu hình giá gốc và cuối tuần!")
                on_room_type_change(None)
            except Exception as e:
                messagebox.showerror("Lỗi Lưu Giá Động", f"Cập nhật thất bại! Hãy kiểm tra xem bảng RoomType trong phpMyAdmin có đúng tên cột 'price' và 'weekend_multiplier' chưa.\n\nChi tiết lỗi thực tế từ MySQL:\n{str(e)}")

        def add_holiday():
            rt_id = rt_map.get(combo_rt.get(), 1)
            name = entry_holiday_name.get().strip()
            if not name:
                return messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập tên ngày lễ!")
            try:
                DBAdminOperations.add_holiday_pricing(rt_id, name, entry_start.get().strip(), entry_end.get().strip(),
                                                      float(entry_holiday_mult.get()))
                messagebox.showinfo("Thành công", f"Đã thêm quy tắc tăng giá ngày lễ: {name}")
                entry_holiday_name.delete(0, 'end')
                entry_start.delete(0, 'end')
                entry_end.delete(0, 'end')
                entry_holiday_mult.delete(0, 'end')
                on_room_type_change(None)
            except Exception as e:
                messagebox.showerror("Lỗi Thêm Ngày Lễ", f"Không thể thêm ngày lễ! Hãy chắc chắn định dạng YYYY-MM-DD hợp lệ và các cột dữ liệu trùng khớp.\n\nChi tiết lỗi từ MySQL:\n{str(e)}")

        def delete_holiday():
            sel = tree.selection()
            if not sel: return
            if messagebox.askyesno("Xác nhận", "Xóa quy tắc ngày lễ này?"):
                try:
                    DBAdminOperations.delete_holiday_pricing(tree.item(sel[0])['values'][0])
                    on_room_type_change(None)
                except Exception as e:
                    messagebox.showerror("Lỗi Xóa", f"Không thể xóa quy tắc ngày lễ:\n{str(e)}")

        # ---- Vẽ các nút lên giao diện (Chỉ vẽ 1 lần duy nhất, loại bỏ hoàn toàn trùng lặp) ----
        ctk.CTkButton(config_frame, text="💾 LƯU CẤU HÌNH", fg_color="#0d6efd", command=save_base_and_weekend).grid(
            row=0, column=4, padx=15, pady=15)
        ctk.CTkButton(f_input, text="➕ THÊM LỄ", fg_color="#198754", command=add_holiday).grid(row=0, column=8, padx=10)
        ctk.CTkButton(holiday_frame, text="🗑️ XÓA QUY TẮC ĐANG CHỌN", fg_color="#dc3545", command=delete_holiday).pack(
            pady=5)
        
        # --- NÚT CHECKBOX ĐỂ ÁP DỤNG TẤT CẢ PHÒNG ---
        chk_all = ctk.CTkCheckBox(f_input, text="Áp dụng tất cả phòng")
        chk_all.grid(row=0, column=8, padx=5, pady=5)

        def add_holiday():
            name = entry_holiday_name.get().strip()
            if not name:
                return messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập tên ngày lễ!")
            try:
                start_date = entry_start.get().strip()
                end_date = entry_end.get().strip()
                mult = float(entry_holiday_mult.get())

                # NẾU ADMIN TÍCH CHỌN "ÁP DỤNG TẤT CẢ"
                if chk_all.get() == 1:
                    for r_name, r_id in rt_map.items():
                        DBAdminOperations.add_holiday_pricing(r_id, name, start_date, end_date, mult)
                    messagebox.showinfo("Thành công", f"Đã thêm lễ: {name} cho TẤT CẢ loại phòng!")

                # NẾU KHÔNG TÍCH
                else:
                    rt_id = rt_map.get(combo_rt.get(), 1)
                    DBAdminOperations.add_holiday_pricing(rt_id, name, start_date, end_date, mult)
                    messagebox.showinfo("Thành công", f"Đã thêm quy tắc tăng giá ngày lễ: {name}")

                # Xóa trắng ô nhập liệu sau khi thêm xong
                entry_holiday_name.delete(0, 'end')
                entry_start.delete(0, 'end')
                entry_end.delete(0, 'end')
                entry_holiday_mult.delete(0, 'end')
                chk_all.deselect()  # Bỏ tích checkbox
                on_room_type_change(None)  # Nạp lại bảng
            except Exception as e:
                messagebox.showerror("Lỗi", "Kiểm tra lại định dạng số hoặc ngày (YYYY-MM-DD)!")

        def delete_holiday():
            sel = tree.selection()
            if not sel: return
            if messagebox.askyesno("Xác nhận", "Xóa quy tắc ngày lễ này?"):
                DBAdminOperations.delete_holiday_pricing(tree.item(sel[0])['values'][0])
                on_room_type_change(None)

        # ---- Vẽ các nút lên giao diện ----
        ctk.CTkButton(config_frame, text="💾 LƯU CẤU HÌNH", fg_color="#0d6efd", command=save_base_and_weekend).grid(
            row=0, column=4, padx=15, pady=15)
        ctk.CTkButton(f_input, text="➕ THÊM LỄ", fg_color="#198754", command=add_holiday).grid(row=0, column=9, padx=10)
        ctk.CTkButton(holiday_frame, text="🗑️ XÓA QUY TẮC ĐANG CHỌN", fg_color="#dc3545", command=delete_holiday).pack(
            pady=5)

        # Kích hoạt gán lệnh lắng nghe cho ô Chọn phòng và nạp bảng lần đầu
        combo_rt.configure(command=on_room_type_change)
        on_room_type_change(None)


        # Kích hoạt gán lệnh lắng nghe cho ô Chọn phòng và nạp bảng lần đầu tiên chuẩn xác
        combo_rt.configure(command=on_room_type_change)
        on_room_type_change(None)

if __name__ == "__main__":
    root = ctk.CTk()
    app = HotelAppGUI(root)
    root.mainloop()