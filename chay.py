"""Mở CRM Hải Phong: Trung tâm và mọi dự án đang bật. Chạy: python -X utf8 chay.py
Biến môi trường (không bắt buộc): HP_PORT (8686), HP_HOST (0.0.0.0), HP_DU_LIEU (du-lieu), HP_DU_AN (du_an)."""
import sys

from trung_tam import may_chu

if __name__ == '__main__':
    sys.exit(may_chu.main())
