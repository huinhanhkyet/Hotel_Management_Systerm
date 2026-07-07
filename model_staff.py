from constants import ROOM_ALLOWED_STATUSES


class Staff:

    @staticmethod
    def validate_room_status(new_status):
        """UC13: Kiểm tra trạng thái phòng mới có hợp lệ không."""
        if new_status not in ROOM_ALLOWED_STATUSES:
            allowed = ", ".join(ROOM_ALLOWED_STATUSES)
            raise ValueError(f"Trạng thái không hợp lệ! Chỉ chấp nhận: {allowed}")
        return True

    @staticmethod
    def validate_reply(response):
        """UC14: Kiểm tra nội dung phản hồi yêu cầu hỗ trợ trước khi gửi."""
        if not response or not response.strip():
            raise ValueError("Vui lòng nhập nội dung phản hồi!")
        return True

    @staticmethod
    def validate_special_request(booking_id, subject, description):
        """UC15: Kiểm tra dữ liệu trước khi lễ tân ghi nhận yêu cầu đặc biệt."""
        if not isinstance(booking_id, int) or booking_id <= 0:
            raise ValueError("Mã đơn phòng không hợp lệ!")
        if not subject or not subject.strip():
            raise ValueError("Vui lòng nhập tiêu đề yêu cầu!")
        if not description or not description.strip():
            raise ValueError("Vui lòng nhập nội dung yêu cầu!")
        return True