import bcrypt


def hash_password(plain_password: str) -> str:
    """Băm mật khẩu thô thành chuỗi hash an toàn để lưu vào DB."""
    return bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """So khớp mật khẩu người dùng nhập với hash đã lưu trong DB."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except (ValueError, AttributeError):
        # hashed_password không đúng định dạng bcrypt (vd: dữ liệu cũ còn plaintext)
        return False


def is_bcrypt_hash(value: str) -> bool:
    """Kiểm tra nhanh 1 chuỗi có phải là bcrypt hash hay chưa (dùng khi migrate dữ liệu cũ)."""
    return isinstance(value, str) and value.startswith(("$2a$", "$2b$", "$2y$"))