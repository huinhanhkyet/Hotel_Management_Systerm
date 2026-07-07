import mysql.connector
import random
from datetime import datetime, timedelta
from db_connection import get_connection

def generate_bulk_data():
    conn = get_connection()
    if not conn:
        print("❌ Không thể kết nối Database để bơm dữ liệu!")
        return
    
    cursor = conn.cursor()
    print("⏳ Đang chuẩn bị dọn dẹp và nạp dữ liệu lớn (Vui lòng đợi giây lát)...")
    
    try:
        # Tắt kiểm tra khóa ngoại tạm thời để xóa/nạp hàng loạt cho nhanh
        cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")
        cursor.execute("TRUNCATE TABLE SpecialRequest;")
        cursor.execute("TRUNCATE TABLE ServiceRating;")
        cursor.execute("TRUNCATE TABLE SupportRequest;")
        cursor.execute("TRUNCATE TABLE Booking;")
        cursor.execute("DELETE FROM Room WHERE room_id LIKE 'P%';")
        cursor.execute("DELETE FROM Account WHERE account_id > 3;") # Giữ lại 3 tài khoản admin/staff mẫu
        cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")
        
        # --- 1. SINH TÀI KHOẢN KHÁCH HÀNG (1.000 Accounts) ---
        ho = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Huỳnh", "Phan", "Vũ", "Võ", "Đặng"]
        dem = ["Văn", "Thị", "Minh", "Đức", "Anh", "Tuấn", "Hồng", "Khánh", "Ngọc", "Hữu"]
        ten = ["Hùng", "Dũng", "Sang", "Trọng", "Kiệt", "Vy", "Trang", "Linh", "Tùng", "Yến"]
        
        print("➡️ Đang sinh 1.000 tài khoản khách hàng...")
        accounts_data = []
        for i in range(1, 1001):
            name = f"{random.choice(ho)} {random.choice(dem)} {random.choice(ten)}"
            email = f"user{i}@gmail.com"
            password = "123" # Mật khẩu đồng bộ cho dễ test
            role = "Customer"
            status = random.choice(["Active", "Active", "Active", "Inactive"]) # Tỷ lệ 25% bị khóa nick
            phone = f"09{random.randint(100000000, 999999999)}"
            cccd = f"{random.randint(1000000000, 9999999999)}"
            accounts_data.append((name, email, password, role, status, phone, cccd))

        cursor.executemany(
            "INSERT INTO Account (full_name, email, password, role, status, phone, cccd) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            accounts_data
        )
        conn.commit()
        
        # Lấy danh sách ID khách hàng vừa sinh
        cursor.execute("SELECT account_id FROM Account WHERE role = 'Customer'")
        customer_ids = [row[0] for row in cursor.fetchall()]

        # --- 2. SINH DANH SÁCH PHÒNG LỚN (100 Rooms từ tầng 1 đến tầng 5) ---
        print("➡️ Đang sinh 100 mã phòng khách sạn...")
        rooms_data = []
        for tang in range(1, 6): # Tầng 1 đến tầng 5
            for so_phong in range(1, 21): # Mỗi tầng 20 phòng
                room_id = f"P{tang}{so_phong:02d}" # VD: P101, P120, P520
                room_type_id = random.choice([1, 1, 1, 2, 2, 3]) # Tỷ lệ phòng đơn nhiều hơn phòng VIP
                status = random.choice(["Available", "Available", "Cleaning", "Maintenance", "Occupied"])
                rooms_data.append((room_id, room_type_id, status))
                
        cursor.executemany(
            "INSERT INTO Room (room_id, room_type_id, status) VALUES (%s, %s, %s)",
            rooms_data
        )
        conn.commit()
        
        # Lấy thông tin phòng và đơn giá tương ứng từ Database để tính tổng tiền đơn hàng
        cursor.execute("SELECT r.room_id, rt.price FROM Room r JOIN RoomType rt ON r.room_type_id = rt.room_type_id")
        rooms_info = {row[0]: float(row[1]) for row in cursor.fetchall()}
        room_ids = list(rooms_info.keys())

        # --- 3. SINH LỊCH SỬ ĐẶT PHÒNG KHỔNG LỒ (5.000 Đơn hàng trong 2 năm qua) ---
        print("➡️ Đang tính toán và sinh 5.000 đơn đặt phòng ngẫu nhiên...")
        bookings_data = []
        start_date = datetime(2024, 1, 1)
        now = datetime.now()

        for _ in range(5000):
            acc_id = random.choice(customer_ids)
            r_id = random.choice(room_ids)
            
            # Ngẫu nhiên ngày nhận phòng trong khoảng từ 2024 đến 2026
            days_offset = random.randint(0, 850) 
            check_in = start_date + timedelta(days=days_offset)
            # Ở từ 1 đến 7 đêm
            duration = random.randint(1, 7)
            check_out = check_in + timedelta(days=duration)

            # Ngày đặt (created_at) phải trước ngày nhận phòng vài ngày, và không được ở tương lai
            created_at = check_in - timedelta(days=random.randint(1, 30))
            if created_at > now:
                created_at = now

            total_amount = rooms_info[r_id] * duration
            status = random.choice(["Completed", "Completed", "Completed", "Booked", "Canceled"])

            bookings_data.append((
                acc_id, r_id,
                check_in.strftime('%Y-%m-%d'), check_out.strftime('%Y-%m-%d'),
                total_amount, status, created_at.strftime('%Y-%m-%d %H:%M:%S')
            ))

        # Lưu ý: cột lưu người đặt phòng trong bảng Booking là "customer_id"
        # (phải khớp với tên cột db_operations.py đang dùng ở phần chạy app thật,
        # không phải "account_id" như bản cũ — 2 lỗi lệch tên cột trước đây từng
        # khiến dữ liệu sinh ra không tương thích với phần code chính).
        cursor.executemany(
            "INSERT INTO Booking (customer_id, room_id, check_in, check_out, total_amount, status, created_at) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s)",
            bookings_data
        )
        conn.commit()

        # Lấy danh sách ID các đơn hàng vừa tạo để làm tiếp dữ liệu vệ tinh
        cursor.execute("SELECT booking_id, status FROM Booking")
        bookings_info = cursor.fetchall()

        # --- 4. SINH ĐÁNH GIÁ VÀ YÊU CẦU ĐẶC BIỆT (DỮ LIỆU VỆ TINH) ---
        print("➡️ Đang sinh ngẫu nhiên Đánh giá sao, Yêu cầu hỗ trợ, Phiếu dịch vụ đặc biệt...")
        ratings_data = []
        specials_data = []
        supports_data = []
        
        comments = ["Rất tốt", "Phòng hơi ồn", "Tuyệt vời!", "Giá hợp lý", "Nhân viên nhiệt tình", "Sẽ quay lại"]
        subjects_sp = ["Hỏng điều hòa", "Xin thêm khăn tắm", "Mất nước nóng", "Wifi yếu", "Thanh toán lỗi"]
        
        for b_id, b_status in bookings_info:
            # 30% đơn hàng Completed sẽ có đánh giá sao (UC10)
            if b_status == "Completed" and random.random() < 0.3:
                ratings_data.append((b_id, random.randint(3, 5), random.choice(comments)))
                
            # 10% đơn hàng phát sinh yêu cầu đặc biệt (UC15)
            if random.random() < 0.1:
                specials_data.append((b_id, "Yêu cầu dịch vụ phụ", "Khách muốn thêm giường phụ hoặc set-up rượu vang", random.choice(["Pending", "Approved", "Rejected"])))

        # Sinh thêm khoảng 300 phiếu hỗ trợ kỹ thuật ngẫu nhiên (UC09, UC14)
        for _ in range(300):
            acc_id = random.choice(customer_ids)
            supports_data.append((acc_id, random.choice(subjects_sp), "Nội dung chi tiết yêu cầu hỗ trợ hệ thống...", random.choice(["Pending", "Responded", "Closed"])))

        # Đẩy nốt dữ liệu vệ tinh xuống DB
        cursor.executemany("INSERT INTO ServiceRating (booking_id, score, comment) VALUES (%s, %s, %s)", ratings_data)
        cursor.executemany("INSERT INTO SpecialRequest (booking_id, subject, description, status) VALUES (%s, %s, %s, %s)", specials_data)
        # Cột lưu người gửi trong SupportRequest cũng là "customer_id" (khớp DBCustomerOperations.send_support_request)
        cursor.executemany("INSERT INTO SupportRequest (customer_id, subject, message, status) VALUES (%s, %s, %s, %s)", supports_data)
        
        conn.commit()
        print("🏁 Hoàn thành! Đã nạp thành công bộ dữ liệu khủng vào Hệ thống khách sạn.")
        
    except mysql.connector.Error as err:
        print(f"❌ Gặp lỗi trong quá trình sinh dữ liệu: {err}")
        conn.rollback()
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    generate_bulk_data()