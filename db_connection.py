import mysql.connector

DB_HOST = "127.0.0.1"  
DB_NAME = "local_host_qlks"
DB_USER = "root"
DB_PASSWORD = "@Kiet2006"


def get_connection():
    try:
        conn = mysql.connector.connect(
            host=DB_HOST,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
        )
        return conn

    except Exception as e:
        print(f"Lỗi kết nối CSDL: {e}")
        return None