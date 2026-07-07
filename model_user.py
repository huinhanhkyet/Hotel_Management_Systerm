import re

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LEN = 4


class User:
    """
    Lớp nghiệp vụ cho Khách hàng.
    Chứa các quy tắc validate mà app.py gọi TRƯỚC khi chạm CSDL qua
    DBAuthOperations / DBCustomerOperations, để tầng DB (db_operations.py)
    chỉ tập trung làm đúng 1 việc: đọc/ghi dữ liệu (Repository pattern).
    """

    @staticmethod
    def validate_registration(full_name, email,phone, cccd, password):
        """UC02-03: Kiểm tra dữ liệu đăng ký tài khoản mới."""
        if not full_name or not full_name.strip():
            raise ValueError("Vui lòng nhập họ và tên!")
        if not email or not EMAIL_PATTERN.match(email.strip()):
            raise ValueError("Địa chỉ email không hợp lệ!")
        if not phone.isdigit():
            raise ValueError("Số điện thoại chỉ được chứa các chữ số!")
        if len(phone) < 10 or len(phone) > 11:
            raise ValueError("Số điện thoại phải từ 10 đến 11 số!")
    
        if not cccd.isdigit():
            raise ValueError("Căn cước công dân chỉ được chứa các chữ số!")
        if len(cccd) != 12: # CCCD Việt Nam chuẩn có 12 số
            raise ValueError("Căn cước công dân phải bao gồm đúng 12 chữ số!")
        if not password or len(password) < MIN_PASSWORD_LEN:
            raise ValueError(f"Mật khẩu phải có ít nhất {MIN_PASSWORD_LEN} ký tự!")
        return True

    @staticmethod
    def validate_profile_update(full_name, email, phone, cccd):
        """UC08: Kiểm tra dữ liệu trước khi cập nhật hồ sơ cá nhân."""
        if not full_name or not full_name.strip():
            raise ValueError("Họ tên không được để trống!")
        if not email or not EMAIL_PATTERN.match(email.strip()):
            raise ValueError("Địa chỉ email không hợp lệ!")
        if not phone.isdigit() or len(phone) < 10 or len(phone) > 11:
            raise ValueError("Số điện thoại phải từ 10-11 chữ số!")
        if not cccd.isdigit() or len(cccd) != 12:
            raise ValueError("CCCD phải bao gồm đúng 12 chữ số!")
        return True

class SupportRequest:
    """Quy tắc nghiệp vụ cho Yêu cầu hỗ trợ (UC09)."""

    @staticmethod
    def validate(subject, message):
        if not subject or not subject.strip():
            raise ValueError("Vui lòng nhập tiêu đề yêu cầu hỗ trợ!")
        if not message or not message.strip():
            raise ValueError("Vui lòng nhập nội dung chi tiết!")
        return True


class Rating:
    """Quy tắc nghiệp vụ cho Đánh giá dịch vụ (UC10)."""

    MIN_SCORE = 1
    MAX_SCORE = 5

    @staticmethod
    def validate_score(score):
        if not isinstance(score, int) or not (Rating.MIN_SCORE <= score <= Rating.MAX_SCORE):
            raise ValueError(f"Điểm đánh giá phải từ {Rating.MIN_SCORE} đến {Rating.MAX_SCORE} sao!")
        return True