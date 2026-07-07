
CREATE DATABASE IF NOT EXISTS local_host_qlks
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE local_host_qlks;

-- Xoá bảng cũ nếu tồn tại (theo đúng thứ tự để không vi phạm khoá ngoại)
DROP TABLE IF EXISTS SpecialRequest;
DROP TABLE IF EXISTS ServiceRating;
DROP TABLE IF EXISTS SupportRequest;
DROP TABLE IF EXISTS Booking;
DROP TABLE IF EXISTS Room;
DROP TABLE IF EXISTS RoomType;
DROP TABLE IF EXISTS Account;

-- ============================================================
-- 1. TÀI KHOẢN (Admin / Staff / Customer đều nằm chung 1 bảng,
--    phân biệt bằng cột role — khớp DBAuthOperations.login/register)
-- ============================================================;
CREATE TABLE Account (
    account_id INT AUTO_INCREMENT PRIMARY KEY,
    full_name  VARCHAR(100) NOT NULL,
    email      VARCHAR(150) NOT NULL UNIQUE,
    phone      VARCHAR (20) NOT NULL,
    cccd       VARCHAR (20) NOT NULL UNIQUE,
    password   VARCHAR(255) NOT NULL,   -- đủ dài để chứa bcrypt hash (~60 ký tự)
    role       ENUM('Admin', 'Staff', 'Customer') NOT NULL DEFAULT 'Customer',
    status     ENUM('Active', 'Inactive') NOT NULL DEFAULT 'Active'
);

-- ============================================================
-- 2. LOẠI PHÒNG (khớp DBAdminOperations.manage_room_and_types
--    action='INSERT'/'UPDATE'/'DELETE', table_name='RoomType')
-- ============================================================
CREATE TABLE RoomType (
    room_type_id INT AUTO_INCREMENT PRIMARY KEY,
    name         VARCHAR(100) NOT NULL,
    price        DECIMAL(12, 2) NOT NULL
);

-- ============================================================
-- 3. PHÒNG (room_id là chuỗi vì generate_large_data.py sinh
--    mã kiểu "P101", "P520"... không phải số)
-- ============================================================
CREATE TABLE Room (
    room_id      VARCHAR(20) PRIMARY KEY,
    room_type_id INT NOT NULL,
    status       ENUM('Available', 'Cleaning', 'Maintenance', 'Occupied') NOT NULL DEFAULT 'Available',
    FOREIGN KEY (room_type_id) REFERENCES RoomType(room_type_id)
        ON UPDATE CASCADE ON DELETE RESTRICT
);

-- ============================================================
-- 4. ĐẶT PHÒNG (cột người đặt là "customer_id" — khớp
--    DBCustomerOperations.create_booking/get_booking_history
--    và DBStaffOperations.search_bookings)
-- ============================================================
CREATE TABLE Booking (
    booking_id   INT AUTO_INCREMENT PRIMARY KEY,
    customer_id  INT NOT NULL,
    room_id      VARCHAR(20) NOT NULL,
    check_in     DATE NOT NULL,
    check_out    DATE NOT NULL,
    total_amount DECIMAL(12, 2) NOT NULL,
    status       ENUM('Booked', 'Checked In', 'Completed', 'Canceled') NOT NULL DEFAULT 'Booked',
    created_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES Account(account_id)
        ON UPDATE CASCADE ON DELETE CASCADE,
    FOREIGN KEY (room_id) REFERENCES Room(room_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    -- Tăng tốc câu truy vấn kiểm tra chồng lấp ngày trong create_booking/get_available_rooms
    INDEX idx_booking_room_dates (room_id, status, check_in, check_out)
);

-- ============================================================
-- 5. YÊU CẦU HỖ TRỢ (cột người gửi là "customer_id" — khớp
--    DBCustomerOperations.send_support_request và
--    DBStaffOperations.reply_support_request dùng cột staff_response)
-- ============================================================
CREATE TABLE SupportRequest (
    request_id      INT AUTO_INCREMENT PRIMARY KEY,
    customer_id     INT NOT NULL,
    subject         VARCHAR(255) NOT NULL,
    message         TEXT NOT NULL,
    staff_response  TEXT NULL,
    status          ENUM('Pending', 'Responded', 'Closed') NOT NULL DEFAULT 'Pending',
    FOREIGN KEY (customer_id) REFERENCES Account(account_id)
        ON UPDATE CASCADE ON DELETE CASCADE
);

-- ============================================================
-- 6. ĐÁNH GIÁ DỊCH VỤ (khớp DBCustomerOperations.send_service_rating)
-- ============================================================
CREATE TABLE ServiceRating (
    rating_id  INT AUTO_INCREMENT PRIMARY KEY,
    booking_id INT NOT NULL,
    score      INT NOT NULL CHECK (score BETWEEN 1 AND 5),
    comment    TEXT,
    FOREIGN KEY (booking_id) REFERENCES Booking(booking_id)
        ON UPDATE CASCADE ON DELETE CASCADE
);

-- ============================================================
-- 7. YÊU CẦU DỊCH VỤ ĐẶC BIỆT (khớp
--    DBStaffOperations.create_special_request; thêm sẵn cột
--    admin_response để dùng cho tính năng duyệt/từ chối ở Bước 6
--    sắp bổ sung cho Admin — chưa được code hiện tại dùng tới)
-- ============================================================
CREATE TABLE SpecialRequest (
    request_id      INT AUTO_INCREMENT PRIMARY KEY,
    booking_id      INT NOT NULL,
    subject         VARCHAR(255) NOT NULL,
    description     TEXT,
    status          ENUM('Pending', 'Approved', 'Rejected') NOT NULL DEFAULT 'Pending',
    admin_response  TEXT NULL,
    FOREIGN KEY (booking_id) REFERENCES Booking(booking_id)
        ON UPDATE CASCADE ON DELETE CASCADE
);
-- ============================================================
-- 8. CẤU HÌNH LIÊN KẾT GIÁ ĐỘNG KHÁCH SẠN
-- ============================================================

-- Bổ sung thêm cột hệ số cuối tuần vào bảng loại phòng (Mặc định là 1.0 tức không tăng giá)
ALTER TABLE RoomType ADD COLUMN weekend_multiplier DECIMAL(4,2) NOT NULL DEFAULT 1.00;

-- Tạo bảng quản lý danh mục ngày Lễ/Tết riêng biệt để Admin cấu hình linh hoạt
CREATE TABLE IF NOT EXISTS HolidayPricing (
    holiday_id INT AUTO_INCREMENT PRIMARY KEY,
    room_type_id INT NOT NULL,
    event_name VARCHAR(100) NOT NULL,                    -- Tên ngày lễ (Ví dụ: Tết Nguyên Đán)
    start_date DATE NOT NULL,                            -- Ngày bắt đầu áp dụng
    end_date DATE NOT NULL,                              -- Ngày kết thúc áp dụng
    price_multiplier DECIMAL(4,2) NOT NULL DEFAULT 1.00, -- Hệ số nhân giá Admin tự đặt (Ví dụ: 1.5 hoặc 2.0)
    FOREIGN KEY (room_type_id) REFERENCES RoomType(room_type_id) ON DELETE CASCADE
);

-- ============================================================
-- DỮ LIỆU MẪU TỐI THIỂU ĐỂ CHẠY THỬ NGAY
-- (generate_large_data.py giả định sẵn có account_id 1-3 là
--  Admin/Staff mẫu và giữ nguyên khi TRUNCATE dữ liệu)
-- ============================================================

-- 3 loại phòng cơ bản
INSERT INTO RoomType (room_type_id, name, price) VALUES
    (1, 'Phòng Đơn', 350000),
    (2, 'Phòng Đôi', 550000),
    (3, 'Phòng VIP', 1200000);

-- 3 tài khoản mẫu: Admin, Staff, Customer
-- Mật khẩu để plaintext "123456" cho dễ test — hệ thống sẽ TỰ ĐỘNG
-- nâng cấp thành bcrypt hash ngay lần đăng nhập đầu tiên (xem
-- DBAuthOperations.login / _upgrade_password_hash trong db_operations.py).
INSERT INTO Account (account_id, full_name, email, phone, cccd,  password, role, status) VALUES
    (1, 'Quản Trị Viên', 'admin@qlks.com', '0900000001','079200000001', '123456', 'Admin', 'Active'),
    (2, 'Nhân Viên Lễ Tân', 'staff@qlks.com', '0900000002','079200000002', '123456', 'Staff', 'Active'),
    (3, 'Khách Hàng Demo', 'customer@qlks.com', '0900000003','079200000003', '123456', 'Customer', 'Active');

-- Vài phòng mẫu để test ngay không cần chạy generate_large_data.py
INSERT INTO Room (room_id, room_type_id, status) VALUES
    ('P101', 1, 'Available'),
    ('P102', 1, 'Available'),
    ('P201', 2, 'Available'),
    ('P301', 3, 'Available');