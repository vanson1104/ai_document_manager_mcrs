import os
from typing import Union

from app.src.base.error_code import ErrorCode


def validate_file_format(image_name: str) -> None:
    """
    Hàm validation định dạng file
    KHI người dùng chọn file không phải PDF hoặc DOCX THÌ hệ thống SẼ hiển thị thông báo lỗi định dạng không được hỗ trợ

    Args:
        image_name (str): Tên file cần kiểm tra

    Raises:
        AIException: Nếu file không phải định dạng PDF hoặc DOCX
    """
    if not image_name:
        raise ErrorCode.UNSUPPORTED_FILE_FORMAT

    # Lấy extension của file
    file_extension = os.path.splitext(image_name)[1].lower()

    # Kiểm tra định dạng file
    if file_extension not in ['.pdf', '.docx']:
        raise ErrorCode.UNSUPPORTED_FILE_FORMAT


def validate_file_size(file_bytes: Union[bytes, bytearray]) -> None:
    """
    Hàm validation kích thước file
    KHI file có kích thước vượt quá giới hạn cho phép THÌ hệ thống SẼ từ chối và thông báo lỗi

    Args:
        file_bytes (Union[bytes, bytearray]): Dữ liệu file dạng bytes cần kiểm tra

    Raises:
        AIException: Nếu kích thước file vượt quá 10MB
    """
    if not file_bytes:
        raise ErrorCode.FILE_SIZE_EXCEEDED

    # Giới hạn kích thước file là 10MB
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB in bytes

    # Kiểm tra kích thước file
    if len(file_bytes) > MAX_FILE_SIZE:
        raise ErrorCode.FILE_SIZE_EXCEEDED