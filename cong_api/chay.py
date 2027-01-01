"""Mở cổng: python -m cong_api.chay. Không có HP_CONG_API=1 thì không khởi động. Luôn nghe ở 127.0.0.1, không có biến nào đổi được."""
import logging
import os
import sys

from . import cau_hinh


def main():
    if os.environ.get('HP_CONG_API') != '1':
        print('Cổng API đang TẮT. Đặt HP_CONG_API=1 để bật, xem cong_api/THIET-KE.md mục 9')
        return 3
    logging.basicConfig(level=logging.WARNING, format='%(asctime)s %(levelname)s %(message)s')
    try:
        ch = cau_hinh.doc()
    except cau_hinh.SaiCauHinh as e:
        print('Chưa mở được:', e)
        return 2
    try:
        import uvicorn

        from . import ung_dung
    except ImportError:
        print('Chưa cài thư viện: pip install -r cong_api/requirements.txt')
        return 2
    from .crm import Crm
    from .dich_vu import DichVu
    from .kho import Kho
    app = ung_dung.tao(ch, DichVu(ch, Kho(ch.du_lieu), Crm(ch.crm, ch.khoa)))
    print(f'Cổng API nghe ở http://127.0.0.1:{ch.cong}', flush=True)
    uvicorn.run(app, host='127.0.0.1', port=ch.cong, workers=1, access_log=False, server_header=False, proxy_headers=False, limit_concurrency=100, timeout_keep_alive=10, log_level='warning')
    return 0


if __name__ == '__main__':
    sys.exit(main())
