"""Kho ảnh của dự án: <thư mục dữ liệu>/anh/<mã>, bản nhỏ là <mã>.nho. Đường tải lên, xem ảnh ở api_anh.py."""
import os

from . import core, kho_anh
from .core import Loi

_kho = kho_anh.Kho(Loi)
loai, ghi_anh, doc_anh, ma_hop_le = kho_anh.loai, _kho.ghi_anh, _kho.doc_anh, _kho.ma_hop_le


def thu_muc():
    return os.path.join(os.path.dirname(core.DB_PATH), 'anh')
