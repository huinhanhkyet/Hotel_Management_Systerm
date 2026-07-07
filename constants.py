# ==========================================
# HẰNG SỐ TRẠNG THÁI DÙNG CHUNG TOÀN HỆ THỐNG
# Dùng các hằng số này thay vì hard-code chuỗi trực tiếp trong code,
# để tránh gõ nhầm chính tả và dễ đổi giá trị về sau.
# ==========================================

# --- Trạng thái đơn đặt phòng (Booking.status) ---
BOOKING_BOOKED = "Booked"
BOOKING_CANCELLED = "Canceled"
BOOKING_COMPLETED = "Completed"
BOOKING_CHECKED_IN = "Checked In"

BOOKING_ACTIVE_STATUSES = (BOOKING_BOOKED, BOOKING_CHECKED_IN)

# --- Trạng thái vật lý của phòng (Room.status) ---
ROOM_AVAILABLE = "Available"
ROOM_CLEANING = "Cleaning"
ROOM_MAINTENANCE = "Maintenance"
ROOM_OCCUPIED = "Occupied"

ROOM_ALLOWED_STATUSES = (ROOM_AVAILABLE, ROOM_CLEANING, ROOM_MAINTENANCE, ROOM_OCCUPIED)

# --- Vai trò và trạng thái tài khoản (Account) ---
ROLE_ADMIN = "Admin"
ROLE_STAFF = "Staff"
ROLE_CUSTOMER = "Customer"

ACCOUNT_ACTIVE = "Active"
ACCOUNT_INACTIVE = "Inactive"

# --- Trạng thái yêu cầu đặc biệt (SpecialRequest.status) ---
SPECIAL_PENDING = "Pending"
SPECIAL_APPROVED = "Approved"
SPECIAL_REJECTED = "Rejected"

# --- Trạng thái yêu cầu hỗ trợ (SupportRequest.status) ---
SUPPORT_PENDING = "Pending"
SUPPORT_RESPONDED = "Responded"
SUPPORT_CLOSED = "Closed"