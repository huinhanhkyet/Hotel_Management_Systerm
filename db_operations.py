import email

from db_connection import get_connection
from datetime import datetime
from security import hash_password, verify_password, is_bcrypt_hash

# ==========================================
# 1. NHÓM XÁC THỰC HỆ THỐNG (UC01 - UC03)
# ==========================================
class DBAuthOperations:
    
    @staticmethod
    def login(email, password):
        """UC01: Đăng nhập - So sánh mật khẩu trực tiếp không qua mã hóa"""
        conn = get_connection()
        if not conn: return None
        cursor = None
        try:
            cursor = conn.cursor(dictionary=True)
            # Lấy đầy đủ thông tin bao gồm phone và cccd cho UC08
            query = "SELECT account_id, full_name, email, phone, cccd, password, role, status FROM Account WHERE email = %s"
            cursor.execute(query, (email,))
            user = cursor.fetchone()
            
            if not user:
                return None

            # So sánh chuỗi mật khẩu nguyên bản (Plain text)
            if password != user['password']:
                return None

            if user['status'] == 'Inactive':
                print("Tài khoản này đã bị khóa!")
                return None

            del user['password']  # Xóa password khỏi dict trước khi trả về phiên làm việc
            return user
        except Exception as e:
            print(f"Lỗi UC01 (Đăng nhập): {e}")
            return None
        finally:
            if cursor: cursor.close()
            if conn: conn.close()

    @staticmethod
    def register(full_name, email, phone, cccd, password):
        """UC02-03: Đăng ký tài khoản mới - Lưu mật khẩu gốc vào DB"""
        conn = get_connection()
        if not conn: return False
        cursor = None
        try:
            cursor = conn.cursor()
            # Truyền trực tiếp biến `password` vào query
            query = "INSERT INTO Account (full_name, email, phone, cccd, password, role, status) VALUES (%s, %s, %s, %s, %s, 'Customer', 'Active')"
            cursor.execute(query, (full_name, email, phone, cccd, password))
            conn.commit()
            return True
        except Exception as e:
            print(f"Lỗi UC02-03 (Đăng ký): {e}")
            return False
        finally:
            if cursor: cursor.close()
            if conn: conn.close()
    
    @staticmethod
    def reset_password(email, new_password):
        """Đổi mật khẩu mới (Lưu dạng plain text)"""
        conn = get_connection()
        if not conn: return False
        cursor = conn.cursor()
        try:
            cursor.execute(
                "UPDATE Account SET password = %s WHERE email = %s",
                (new_password, email)
            )
            conn.commit()
            return cursor.rowcount > 0
        except Exception as e:
            print(f"Lỗi Reset Password: {e}")
            return False
        finally:
            cursor.close()
            conn.close()

# ==========================================
# 2. NHÓM CHỨC NĂNG KHÁCH HÀNG (UC04 - UC10)
# ==========================================
class DBCustomerOperations:

    @staticmethod
    def get_available_rooms(check_in=None, check_out=None):
        """UC07: Xem danh sách phòng còn trống.
        Nếu có check_in/check_out: trả về các phòng KHÔNG có booking nào (Booked/Checked In)
        bị chồng lấp khoảng ngày đó, và không đang bảo trì.
        Nếu không truyền ngày: giữ hành vi cũ (chỉ hiện phòng đang status = 'Available'),
        dùng cho trường hợp gọi nhanh không cần chọn ngày.
        """
        conn = get_connection()
        if not conn: return []
        cursor = None
        try:
            cursor = conn.cursor(dictionary=True)
            if check_in and check_out:
                query = """
                    SELECT r.room_id, rt.name AS room_type, rt.price, r.status
                    FROM Room r
                    JOIN RoomType rt ON r.room_type_id = rt.room_type_id
                    WHERE r.status != 'Maintenance'
                    AND r.room_id NOT IN (
                        SELECT b.room_id FROM Booking b
                        WHERE b.status IN ('Booked', 'Checked In')
                        AND b.check_in < %s AND b.check_out > %s
                    )
                """
                cursor.execute(query, (check_out, check_in))
            else:
                query = """
                    SELECT r.room_id, rt.name AS room_type, rt.price, r.status
                    FROM Room r
                    JOIN RoomType rt ON r.room_type_id = rt.room_type_id
                    WHERE r.status = 'Available'
                """
                cursor.execute(query)
            return cursor.fetchall()
        except Exception as e:
            print(f"Lỗi UC07 (Xem phòng trống): {e}")
            return []
        finally:
            if cursor: cursor.close()
            if conn: conn.close()

    @staticmethod
    def create_booking(customer_id, room_id, check_in, check_out, total_amount):
        """UC04: Đặt phòng (Transaction + kiểm tra chồng lấp ngày để tránh double-booking)"""
        conn = get_connection()
        if not conn: return False
        cursor = None
        try:
            conn.start_transaction()
            cursor = conn.cursor()

            # 1. Khoá các dòng booking liên quan tới phòng này để tránh race condition,
            #    rồi kiểm tra xem có đơn nào đang hoạt động bị trùng khoảng ngày không.
            check_query = """
                SELECT COUNT(*) FROM Booking
                WHERE room_id = %s AND status IN ('Booked', 'Checked In')
                AND check_in < %s AND check_out > %s
                FOR UPDATE
            """
            cursor.execute(check_query, (room_id, check_out, check_in))
            if cursor.fetchone()[0] > 0:
                conn.rollback()
                print("Lỗi UC04 (Đặt phòng): Phòng đã có người đặt trùng khoảng ngày này!")
                return False

            # 2. Thêm đơn đặt phòng mới
            #    (Không còn khoá cứng Room.status='Booked' — status của Room từ giờ
            #    chỉ phản ánh trạng thái vật lý hiện tại: Available/Cleaning/Maintenance/Occupied,
            #    còn việc phòng trống hay không cho 1 khoảng ngày cụ thể được suy ra từ bảng Booking)
            query_booking = """
                INSERT INTO Booking (customer_id, room_id, check_in, check_out, total_amount, status, created_at) 
                VALUES (%s, %s, %s, %s, %s, 'Booked', NOW())
            """
            cursor.execute(query_booking, (customer_id, room_id, check_in, check_out, total_amount))

            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            print(f"Lỗi UC04 (Đặt phòng): {e}")
            return False
        finally:
            if cursor: cursor.close()
            if conn: conn.close()

    @staticmethod
    def cancel_booking(booking_id, room_id):
        """UC05: Hủy phòng (chỉ đổi trạng thái đơn đặt sang Canceled).
        Không set cứng Room.status='Available' nữa: phòng có thể đang được
        booking khác dùng ở khoảng ngày khác, hoặc đang Cleaning/Maintenance
        vì lý do vật lý thật sự — 2 việc này độc lập với nhau.
        """
        conn = get_connection()
        if not conn: return False
        cursor = None
        try:
            cursor = conn.cursor()
            query_booking = "UPDATE Booking SET status = 'Canceled' WHERE booking_id = %s"
            cursor.execute(query_booking, (booking_id,))
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            print(f"Lỗi UC05 (Hủy phòng): {e}")
            return False
        finally:
            if cursor: cursor.close()
            if conn: conn.close()

    @staticmethod
    def get_booking_history(customer_id):
        """UC06: Xem lịch sử đặt phòng của bản thân"""
        conn = get_connection()
        if not conn: return []
        cursor = None
        try:
            cursor = conn.cursor(dictionary=True)
            query = "SELECT * FROM Booking WHERE customer_id = %s ORDER BY created_at DESC"
            cursor.execute(query, (customer_id,))
            return cursor.fetchall()
        except Exception as e:
            print(f"Lỗi UC06 (Lịch sử đặt phòng): {e}")
            return []
        finally:
            if cursor: cursor.close()
            if conn: conn.close()

    @staticmethod
    def send_support_request(customer_id, subject, message):
        """UC09: Gửi yêu cầu hỗ trợ cho khách sạn"""
        conn = get_connection()
        if not conn: return False
        cursor = None
        try:
            cursor = conn.cursor()
            query = "INSERT INTO SupportRequest (customer_id, subject, message, status) VALUES (%s, %s, %s, 'Pending')"
            cursor.execute(query, (customer_id, subject, message))
            conn.commit()
            return True
        except Exception as e:
            print(f"Lỗi UC09 (Gửi hỗ trợ): {e}")
            return False
        finally:
            if cursor: cursor.close()
            if conn: conn.close()

    @staticmethod
    def send_service_rating(booking_id, score, comment):
        """UC10: Đánh giá dịch vụ sau khi hoàn thành phòng"""
        conn = get_connection()
        if not conn: return False
        cursor = None
        try:
            cursor = conn.cursor()
            query = "INSERT INTO ServiceRating (booking_id, score, comment) VALUES (%s, %s, %s)"
            cursor.execute(query, (booking_id, score, comment))
            conn.commit()
            return True
        except Exception as e:
            print(f"Lỗi UC10 (Đánh giá dịch vụ): {e}")
            return False
        finally:
            if cursor: cursor.close()
            if conn: conn.close()

    @staticmethod
    def update_profile(account_id, full_name, email, phone, cccd):
        """UC08: Thay đổi thông tin cá nhân (Đã bao gồm SĐT và CCCD)"""
        conn = get_connection()
        if not conn: return False
        cursor = None
        try:
            cursor = conn.cursor()
            query = "UPDATE Account SET full_name = %s, email = %s, phone = %s, cccd = %s WHERE account_id = %s"
            cursor.execute(query, (full_name, email, phone, cccd, account_id))
            conn.commit()
            return True
        except Exception as e:
            print(f"Lỗi UC08 (Sửa hồ sơ): {e}")
            return False
        finally:
            if cursor: cursor.close()
            if conn: conn.close()
            
        
    
# ==========================================
# 3. NHÓM CHỨC NĂNG NHÂN VIÊN (UC11 - UC15)
# ==========================================
class DBStaffOperations:

    @staticmethod
    def search_bookings(keyword):
        """UC11-12: Tìm kiếm/Tra cứu đơn đặt phòng bằng từ khóa (Tên khách hàng, Trạng thái...)"""
        conn = get_connection()
        if not conn: return []
        cursor = None
        try:
            cursor = conn.cursor(dictionary=True)
            # Tìm kiếm gần đúng dựa trên LIKE %keyword%
            query = """
                SELECT b.*, a.full_name 
                FROM Booking b
                JOIN Account a ON b.customer_id = a.account_id
                WHERE a.full_name LIKE %s OR b.status LIKE %s OR CAST(b.booking_id AS CHAR) LIKE %s
            """
            search_param = f"%{keyword}%"
            cursor.execute(query, (search_param, search_param, search_param))
            return cursor.fetchall()
        except Exception as e:
            print(f"Lỗi UC11-12 (Tra cứu đơn đặt): {e}")
            return []
        finally:
            if cursor: cursor.close()
            if conn: conn.close()

    @staticmethod
    def update_room_status(room_id, new_status):
        """UC13: Thay đổi trạng thái dọn dẹp/khả dụng của phòng"""
        conn = get_connection()
        if not conn: return False
        cursor = None
        try:
            cursor = conn.cursor()
            query = "UPDATE Room SET status = %s WHERE room_id = %s"
            cursor.execute(query, (new_status, room_id))
            conn.commit()
            return True
        except Exception as e:
            print(f"Lỗi UC13 (Cập nhật status phòng): {e}")
            return False
        finally:
            if cursor: cursor.close()
            if conn: conn.close()

    @staticmethod
    def reply_support_request(request_id, staff_response):
        """UC14: Xử lý và gửi phản hồi hỗ trợ cho khách hàng"""
        conn = get_connection()
        if not conn: return False
        cursor = None
        try:
            cursor = conn.cursor()
            query = "UPDATE SupportRequest SET staff_response = %s, status = 'Responded' WHERE request_id = %s"
            cursor.execute(query, (staff_response, request_id))
            conn.commit()
            return True
        except Exception as e:
            print(f"Lỗi UC14 (Xử lý hỗ trợ): {e}")
            return False
        finally:
            if cursor: cursor.close()
            if conn: conn.close()

    @staticmethod
    def create_special_request(booking_id, subject, description):
        """UC15: Tiếp nhận và ghi nhận yêu cầu đặc biệt của khách hàng vào đơn đặt"""
        conn = get_connection()
        if not conn: return False
        cursor = None
        try:
            cursor = conn.cursor()
            query = "INSERT INTO SpecialRequest (booking_id, subject, description, status) VALUES (%s, %s, %s, 'Pending')"
            cursor.execute(query, (booking_id, subject, description))
            conn.commit()
            return True
        except Exception as e:
            print(f"Lỗi UC15 (Yêu cầu đặc biệt): {e}")
            return False
        finally:
            if cursor: cursor.close()
            if conn: conn.close()
    
    @staticmethod
    def get_all_ratings():
        """Đọc toàn bộ đánh giá dịch vụ (Staff và Admin đều dùng)"""
        conn = get_connection()
        if not conn: return []
        cursor = None
        try:
            cursor = conn.cursor(dictionary=True)
            query = """
                SELECT r.rating_id, b.booking_id, a.full_name, r.score, r.comment 
                FROM ServiceRating r 
                JOIN Booking b ON r.booking_id = b.booking_id 
                JOIN Account a ON b.customer_id = a.account_id 
                ORDER BY r.rating_id DESC
            """
            cursor.execute(query)
            return cursor.fetchall()
        except Exception as e:
            print(f"Lỗi đọc đánh giá: {e}")
            return []
        finally:
            if cursor: cursor.close()
            if conn: conn.close()

    @staticmethod
    def get_booking_details(booking_id):
        """UC12: Lấy thông tin chi tiết của đơn đặt phòng để hiển thị Popup hóa đơn"""
        conn = get_connection()
        if not conn: return None
        cursor = conn.cursor(dictionary=True)
        try:
            # JOIN 4 bảng để lấy trọn vẹn thông tin Khách, Hạng Phòng và Tiền
            query = """
                SELECT b.*, a.full_name, a.email, r.room_type_id, rt.name as room_type
                FROM Booking b
                JOIN Account a ON b.customer_id = a.account_id
                JOIN Room r ON b.room_id = r.room_id
                JOIN RoomType rt ON r.room_type_id = rt.room_type_id
                WHERE b.booking_id = %s
            """
            cursor.execute(query, (booking_id,))
            return cursor.fetchone()
        except Exception as e:
            print(f"Lỗi UC12 (Chi tiết đơn): {e}")
            return None
        finally:
            if cursor: cursor.close()
            if conn: conn.close()
            
# ==========================================
# 4. NHÓM CHỨC NĂNG QUẢN TRỊ VIÊN (UC16 - UC18)
# ==========================================
class DBAdminOperations:

    @staticmethod
    def get_revenue_report(start_date, end_date):
        """UC16: Báo cáo tổng doanh thu phát sinh trong khoảng thời gian xác định"""
        conn = get_connection()
        if not conn: return 0.0
        cursor = None
        try:
            cursor = conn.cursor()
            query = """
                SELECT SUM(total_amount) 
                FROM Booking 
                WHERE status = 'Completed' AND created_at BETWEEN %s AND %s
            """
            cursor.execute(query, (start_date, end_date))
            result = cursor.fetchone()
            return result[0] if result[0] is not None else 0.0
        except Exception as e:
            print(f"Lỗi UC16 (Báo cáo tổng kết): {e}")
            return 0.0
        finally:
            if cursor: cursor.close()
            if conn: conn.close()
    
    @staticmethod
    def get_revenue_details(start_date, end_date):
        """UC16: Lấy danh sách chi tiết các hóa đơn đã hoàn thành để hiển thị lên bảng"""
        conn = get_connection()
        if not conn: return []
        cursor = None
        try:
            cursor = conn.cursor(dictionary=True)
            query = """
                SELECT b.booking_id, a.full_name, b.room_id, b.total_amount, b.created_at
                FROM Booking b
                JOIN Account a ON b.customer_id = a.account_id
                WHERE b.status = 'Completed' AND b.created_at BETWEEN %s AND %s
                ORDER BY b.created_at DESC
            """
            # Thêm ' 23:59:59' vào end_date để lấy trọn vẹn ngày cuối cùng
            cursor.execute(query, (start_date + ' 00:00:00', end_date + ' 23:59:59'))
            return cursor.fetchall()
        except Exception as e:
            print(f"Lỗi lấy chi tiết doanh thu: {e}")
            return []
        finally:
            if cursor: cursor.close()
            if conn: conn.close()
    
    @staticmethod
    def manage_room_and_types(action, table_name, data_dict, identifier=None):
        """
        UC17: Quản lý Phòng / Loại phòng (Hỗ trợ đa năng INSERT, UPDATE, DELETE)
        action: 'INSERT', 'UPDATE', 'DELETE'
        table_name: 'Room' hoặc 'RoomType'
        """
        conn = get_connection()
        if not conn: return False
        cursor = None
        try:
            cursor = conn.cursor()
            if action == 'INSERT':
                if table_name == 'Room':
                    query = "INSERT INTO Room (room_id, room_type_id, status) VALUES (%s, %s, %s)"
                    cursor.execute(query, (data_dict['room_id'], data_dict['room_type_id'], data_dict['status']))
                elif table_name == 'RoomType':
                    query = "INSERT INTO RoomType (name, price) VALUES (%s, %s)"
                    cursor.execute(query, (data_dict['name'], data_dict['price']))
            
            elif action == 'UPDATE':
                if table_name == 'Room':
                    query = "UPDATE Room SET room_type_id = %s, status = %s WHERE room_id = %s"
                    cursor.execute(query, (data_dict['room_type_id'], data_dict['status'], identifier))
            
            elif action == 'DELETE':
                id_col = "room_id" if table_name == 'Room' else "room_type_id"
                query = f"DELETE FROM {table_name} WHERE {id_col} = %s"
                cursor.execute(query, (identifier,))
                
            conn.commit()
            return True
        except Exception as e:
            print(f"Lỗi UC17 (Quản lý phòng - {action}): {e}")
            return False
        finally:
            if cursor: cursor.close()
            if conn: conn.close()

    @staticmethod
    def update_account_status(account_id, new_status='Inactive'):
        """UC18: Vô hiệu hóa hoặc kích hoạt lại tài khoản người dùng"""
        conn = get_connection()
        if not conn: return False
        cursor = None
        try:
            cursor = conn.cursor()
            query = "UPDATE Account SET status = %s WHERE account_id = %s"
            cursor.execute(query, (new_status, account_id))
            conn.commit()
            return True
        except Exception as e:
            print(f"Lỗi UC18 (Quản lý tài khoản): {e}")
            return False
        finally:
            if cursor: cursor.close()
            if conn: conn.close()
    
    @staticmethod
    def create_internal_account(full_name, email, password, role):
        """Admin cấp tài khoản mới cho Admin hoặc Staff (Không mã hóa)"""
        conn = get_connection()
        if not conn: return False
        cursor = None
        try:
            cursor = conn.cursor()
            # Truyền trực tiếp password
            query = "INSERT INTO Account (full_name, email, password, role, status) VALUES (%s, %s, %s, %s, 'Active')"
            cursor.execute(query, (full_name, email, password, role))
            conn.commit()
            return True
        except Exception as e:
            print(f"Lỗi tạo tài khoản nội bộ: {e}")
            return False
        finally:
            if cursor: cursor.close()
            if conn: conn.close()
    
    @staticmethod
    def get_dashboard_kpi():
        """Lấy số liệu tổng quan cho KPI Dashboard"""
        conn = get_connection()
        if not conn: return 0, 0, 0
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT COUNT(*) FROM Account")
            total_users = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM Room WHERE status = 'Available'")
            avail_rooms = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM Booking WHERE DATE(created_at) = CURDATE()")
            today_bookings = cursor.fetchone()[0]
            return total_users, avail_rooms, today_bookings
        except Exception: return 0, 0, 0
        finally:
            cursor.close(); conn.close()

    @staticmethod
    def get_all_accounts():
        """UC22: Lấy danh sách toàn bộ tài khoản (ẩn mật khẩu)"""
        conn = get_connection()
        if not conn: return []
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT account_id, full_name, email, role, status FROM Account")
            return cursor.fetchall()
        except Exception: return []
        finally:
            cursor.close(); conn.close()

    @staticmethod
    def update_role_and_status(account_id, new_role, new_status):
        """Mở rộng UC18: Cập nhật cả quyền và trạng thái"""
        conn = get_connection()
        if not conn: return False
        cursor = conn.cursor()
        try:
            cursor.execute("UPDATE Account SET role = %s, status = %s WHERE account_id = %s", (new_role, new_status, account_id))
            conn.commit()
            return True
        except Exception: return False
        finally:
            cursor.close(); conn.close()
    
    @staticmethod
    def get_pending_special_requests():
        """UC25: Lấy danh sách các yêu cầu đặc biệt đang chờ duyệt"""
        conn = get_connection()
        if not conn: return []
        cursor = conn.cursor(dictionary=True)
        try:
            # JOIN 3 bảng để lấy đủ thông tin: ID phiếu, Phòng, Tên khách, Yêu cầu
            query = """
                SELECT sr.*, b.room_id, a.full_name
                FROM SpecialRequest sr
                JOIN Booking b ON sr.booking_id = b.booking_id
                JOIN Account a ON b.customer_id = a.account_id
                WHERE sr.status = 'Pending'
            """
            cursor.execute(query)
            return cursor.fetchall()
        except Exception as e:
            print(f"Lỗi lấy DS yêu cầu đặc biệt: {e}")
            return []
        finally:
            if cursor: cursor.close()
            if conn: conn.close()

    @staticmethod
    def process_special_request(request_id, admin_response, new_status):
        """UC25: Admin duyệt hoặc từ chối yêu cầu đặc biệt"""
        conn = get_connection()
        if not conn: return False
        cursor = conn.cursor()
        try:
            query = "UPDATE SpecialRequest SET admin_response = %s, status = %s WHERE request_id = %s"
            cursor.execute(query, (admin_response, new_status, request_id))
            conn.commit()
            return True
        except Exception as e:
            print(f"Lỗi xử lý yêu cầu đặc biệt: {e}")
            return False
        finally:
            if cursor: cursor.close()
            if conn: conn.close()

    @staticmethod
    def update_room_type_pricing(room_type_id, base_price, weekend_multiplier):
        """Cập nhật giá gốc ngày thường và hệ số cuối tuần của loại phòng vào DB"""
        conn = get_connection()
        if not conn: return False
        cursor = conn.cursor()
        try:
            query = "UPDATE RoomType SET price = %s, weekend_multiplier = %s WHERE room_type_id = %s"
            cursor.execute(query, (base_price, weekend_multiplier, room_type_id))
            conn.commit()
            return True
        except Exception as e:
            print(f"Lỗi cập nhật giá phòng: {e}")
            return False
        finally:
            cursor.close(); conn.close()

    @staticmethod
    def get_holiday_pricings(room_type_id):
        """Lấy danh sách các ngày lễ tết đã cấu hình của hạng phòng này"""
        conn = get_connection()
        if not conn: return []
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM HolidayPricing WHERE room_type_id = %s ORDER BY start_date DESC", (room_type_id,))
            return cursor.fetchall()
        except Exception as e:
            print(f"Lỗi lấy cấu hình ngày lễ: {e}")
            return []
        finally:
            cursor.close(); conn.close()

    @staticmethod
    def add_holiday_pricing(room_type_id, event_name, start_date, end_date, price_multiplier):
        """Thêm một quy tắc ngày lễ mới kèm hệ số giá riêng biệt"""
        conn = get_connection()
        if not conn: return False
        cursor = conn.cursor()
        try:
            query = """INSERT INTO HolidayPricing (room_type_id, event_name, start_date, end_date, price_multiplier) 
                       VALUES (%s, %s, %s, %s, %s)"""
            cursor.execute(query, (room_type_id, event_name, start_date, end_date, price_multiplier))
            conn.commit()
            return True
        except Exception as e:
            print(f"Lỗi thêm ngày lễ: {e}")
            return False
        finally:
            cursor.close(); conn.close()

    @staticmethod
    def delete_holiday_pricing(holiday_id):
        """Xóa bỏ một quy tắc ngày lễ khỏi danh sách"""
        conn = get_connection()
        if not conn: return False
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM HolidayPricing WHERE holiday_id = %s", (holiday_id,))
            conn.commit()
            return True
        except Exception as e:
            print(f"Lỗi xóa ngày lễ: {e}")
            return False
        finally:
            cursor.close(); conn.close()


