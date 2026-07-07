from constants import ACCOUNT_ACTIVE, ACCOUNT_INACTIVE


class Admin:
    """
    Lớp nghiệp vụ cho Quản trị viên.
    Chứa quy tắc validate mà app.py gọi TRƯỚC khi chạm CSDL qua
    DBAdminOperations, giữ cho db_operations.py chỉ làm Repository thuần.
    """

    ALLOWED_ACCOUNT_STATUSES = (ACCOUNT_ACTIVE, ACCOUNT_INACTIVE)

    @staticmethod
    def validate_account_status(new_status):
        """UC18: Kiểm tra trạng thái tài khoản mới có hợp lệ không."""
        if new_status not in Admin.ALLOWED_ACCOUNT_STATUSES:
            allowed = ", ".join(Admin.ALLOWED_ACCOUNT_STATUSES)
            raise ValueError(f"Trạng thái không hợp lệ! Chỉ chấp nhận: {allowed}")
        return True

    @staticmethod
    def validate_room(room_id, room_type_id):
        """UC17: Kiểm tra dữ liệu trước khi thêm/sửa 1 phòng."""
        if not room_id or not str(room_id).strip():
            raise ValueError("Vui lòng nhập mã số phòng!")
        if not isinstance(room_type_id, int) or room_type_id <= 0:
            raise ValueError("Mã ID hạng phòng phải là số nguyên dương!")
        return True

    @staticmethod
    def validate_room_type(name, price):
        """UC17: Kiểm tra dữ liệu trước khi thêm/sửa 1 loại phòng."""
        if not name or not str(name).strip():
            raise ValueError("Vui lòng nhập tên loại phòng!")
        try:
            price_value = float(price)
        except (TypeError, ValueError):
            raise ValueError("Đơn giá phải là số!")
        if price_value <= 0:
            raise ValueError("Đơn giá phải lớn hơn 0!")
        return True

    @staticmethod
    def approve_special_request(request_status):
        """Quy tắc: chỉ được duyệt yêu cầu đang ở trạng thái Pending."""
        if request_status != "Pending":
            raise ValueError("Chỉ có thể duyệt yêu cầu đang ở trạng thái 'Pending'!")
        return True

    @staticmethod
    def reject_special_request(request_status):
        """Quy tắc: chỉ được từ chối yêu cầu đang ở trạng thái Pending."""
        if request_status != "Pending":
            raise ValueError("Chỉ có thể từ chối yêu cầu đang ở trạng thái 'Pending'!")
        return True


class RoomType:
    """Đại diện dữ liệu 1 loại phòng — dùng khi Admin cần thao tác trên
    danh sách loại phòng lấy về từ CSDL."""

    def __init__(self, room_type_id, name, price):
        self.room_type_id = room_type_id
        self.name = name
        self.price = price


class Room:
    """Đại diện dữ liệu 1 phòng — dùng khi Admin/Staff cần thao tác trên
    danh sách phòng lấy về từ CSDL."""

    def __init__(self, room_id, room_type_id, status):
        self.room_id = room_id
        self.room_type_id = room_type_id
        self.status = status