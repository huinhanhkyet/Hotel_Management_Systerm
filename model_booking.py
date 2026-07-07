from datetime import datetime

DATE_FORMAT = "%Y-%m-%d"


class Booking:
    @staticmethod
    def validate_dates(check_in_str, check_out_str):
        """
        Kiểm tra định dạng và tính hợp lệ của khoảng ngày nhận/trả phòng.
        Trả về (ngày_nhận, ngày_trả, số_đêm) nếu hợp lệ.
        Ném ValueError với thông báo tiếng Việt rõ ràng nếu sai.
        """
        if not check_in_str or not check_out_str:
            raise ValueError("Vui lòng nhập cả ngày nhận và ngày trả!")
        try:
            d_in = datetime.strptime(check_in_str.strip(), DATE_FORMAT)
            d_out = datetime.strptime(check_out_str.strip(), DATE_FORMAT)
        except ValueError:
            raise ValueError("Ngày tháng phải theo định dạng YYYY-MM-DD!")

        if d_out <= d_in:
            raise ValueError("Ngày trả phải sau ngày nhận!")

        so_dem = (d_out - d_in).days
        return d_in, d_out, so_dem

    @staticmethod
    def calculate_total(room_type_id, check_in_str, check_out_str):
        """
        Tính tiền theo đúng quy tắc đếm ngày (Use Case 18):
        - Đếm số đêm thuộc Ngày Lễ
        - Đếm số đêm thuộc Cuối Tuần (Thứ 6, Thứ 7, Chủ Nhật - nếu không trùng Lễ)
        - Đếm số đêm thuộc Ngày Thường (Các ngày còn lại)
        Sau đó lấy số lượng từng loại nhân với giá tương ứng rồi cộng lại.
        """
        from datetime import datetime, timedelta
        from db_connection import get_connection

        try:
            d_in = datetime.strptime(check_in_str.strip(), "%Y-%m-%d")
            d_out = datetime.strptime(check_out_str.strip(), "%Y-%m-%d")
        except:
            return 0.0

        if d_out <= d_in:
            return 0.0

        # 1. Kết nối CSDL lấy giá gốc và hệ số cuối tuần của hạng phòng
        conn = get_connection()
        if not conn: return 0.0
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT price, weekend_multiplier FROM RoomType WHERE room_type_id = %s", (room_type_id,))
        rt_info = cursor.fetchone()

        # 2. Lấy toàn bộ danh sách cấu hình ngày lễ của hạng phòng này từ Admin
        cursor.execute("SELECT start_date, end_date, price_multiplier FROM HolidayPricing WHERE room_type_id = %s",
                       (room_type_id,))
        holiday_list = cursor.fetchall()
        cursor.close();
        conn.close()

        if not rt_info:
            return 0.0

        base_price = float(rt_info['price'])
        weekend_multiplier = float(rt_info['weekend_multiplier'])

        # Tính toán mức giá cụ thể dựa trên cấu hình của Admin
        weekend_price = base_price * weekend_multiplier

        # Khởi tạo các biến đếm số ngày (số đêm) cho từng loại thời gian
        weekday_nights = 0
        weekend_nights = 0
        holiday_total_price = 0.0  # Vì mỗi ngày lễ Admin có thể đặt hệ số khác nhau nên cộng dồn tiền lễ trực tiếp

        current_date = d_in
        # Vòng lặp quét qua từng đêm để xếp loại ngày
        while current_date < d_out:
            current_date_str = current_date.strftime("%Y-%m-%d")
            is_holiday = False

            # Kiểm tra trùng Ngày Lễ / Tết (Ưu tiên cao nhất)
            for hl in holiday_list:
                st_str = hl['start_date'].strftime("%Y-%m-%d") if hasattr(hl['start_date'], 'strftime') else str(
                    hl['start_date'])
                ed_str = hl['end_date'].strftime("%Y-%m-%d") if hasattr(hl['end_date'], 'strftime') else str(
                    hl['end_date'])

                if st_str <= current_date_str <= ed_str:
                    # Trúng ngày lễ nào thì lấy hệ số của ngày lễ đó nhân với giá gốc luôn
                    holiday_price_for_this_night = base_price * float(hl['price_multiplier'])
                    holiday_total_price += holiday_price_for_this_night
                    is_holiday = True
                    break  # Đã tính là ngày lễ thì không xét cuối tuần hay ngày thường nữa

            if not is_holiday:
                # Kiểm tra trùng Cuối tuần (Thứ 6, Thứ 7, Chủ Nhật)
                if current_date.weekday() in [4, 5, 6]:
                    weekend_nights += 1
                else:
                    # Nếu không phải Lễ, không phải Cuối tuần thì là Ngày thường
                    weekday_nights += 1

            # Chuyển sang đêm tiếp theo
            current_date += timedelta(days=1)

        # Áp dụng công thức tính tổng tiền cuối cùng:
        # Tổng = (Số ngày thường * Giá thường) + (Số ngày cuối tuần * Giá cuối tuần) + Tổng tiền các ngày lễ
        total_amount = (weekday_nights * base_price) + (weekend_nights * weekend_price) + holiday_total_price
        return total_amount


class Payment:
    def __init__(self, booking_id, amount, method):
        self.booking_id = booking_id
        self.amount = amount
        self.method = method
        self.status = "Paid"


class Refund:
    def __init__(self, booking_id, amount):
        self.booking_id = booking_id
        self.amount = amount
        self.status = "Pending"


class SpecialRequest:
    """Quy tắc nghiệp vụ cho Yêu cầu dịch vụ đặc biệt (UC15)."""
    @staticmethod
    def validate(booking_id, subject, description):
        """Kiểm tra dữ liệu trước khi tạo phiếu yêu cầu đặc biệt."""
        if not isinstance(booking_id, int) or booking_id <= 0:
            raise ValueError("Mã đơn phòng không hợp lệ!")
        if not subject or not subject.strip():
            raise ValueError("Vui lòng nhập tiêu đề yêu cầu!")
        if not description or not description.strip():
            raise ValueError("Vui lòng nhập nội dung yêu cầu!")
        return True