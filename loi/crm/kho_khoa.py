"""Đọc, ghi tệp giữ khóa của các kết nối. Nơi duy nhất được mở các tệp này, để mọi khóa có cùng một cách giữ:
- chỉ tài khoản chạy phần mềm đọc được (0600), kể cả tệp cũ tạo ra trước khi có quy định này;
- thay cả tệp một lần, mất điện giữa chừng thì còn nguyên bản cũ;
- đọc không được thì KHÔNG ghi đè: ghi lúc đó là mất mọi khóa khác trong tệp.
Không nạp gì của dự án, nên Trung tâm cũng dùng được."""
import json
import logging
import os
import threading
import time

_khoa = threading.RLock()


class DocHong(Exception):
    """Có tệp mà chưa đọc được. Người ghi phải dừng lại."""


def _doc(tep):
    for lan in range(3):
        try:
            with open(tep, encoding='utf-8') as f:
                d = json.load(f)
            if isinstance(d, dict):
                return d
            raise DocHong(os.path.basename(tep))
        except FileNotFoundError:
            return {}
        except ValueError:
            raise DocHong(os.path.basename(tep)) from None
        except OSError:  # Windows: nơi khác đang thay tệp; Linux: máy hết tay mở tệp
            if lan == 2:
                raise DocHong(os.path.basename(tep)) from None
            time.sleep(.02)


def doc(tep):
    """Nội dung tệp. Chưa có, hoặc chưa đọc được, thì {}: kết nối coi như chưa có khóa, phần còn lại của CRM vẫn chạy."""
    siet(tep)
    try:
        return _doc(tep)
    except DocHong:
        logging.getLogger('crm').error('Không đọc được tệp khóa %s', os.path.basename(tep))  # chỉ tên tệp, không nội dung
        return {}


def sua(tep, lam):
    """Đọc, gọi lam(d) để sửa tại chỗ, rồi thay tệp. Hai luồng cùng sửa thì xếp hàng. Trả d. DocHong: chưa ghi gì."""
    with _khoa:
        d = _doc(tep)
        lam(d)
        os.makedirs(os.path.dirname(tep), exist_ok=True)
        tam = tep + '.tam'
        if os.path.lexists(tam):  # lần trước đứt giữa chừng; mở lại tệp cũ thì giữ quyền cũ của nó
            os.remove(tam)
        with os.fdopen(os.open(tam, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        for lan in range(20):
            try:
                os.replace(tam, tep)
                break
            except PermissionError:  # Windows: luồng khác đang đọc tệp này
                if lan == 19:
                    raise
                time.sleep(.02)
        return d


def siet(tep):
    """Tệp có sẵn mà người khác trên máy đọc được thì đóng lại. Trả True khi vừa phải đóng."""
    try:
        if os.name == 'nt' or not os.stat(tep).st_mode & 0o077:
            return False
        os.chmod(tep, 0o600)
        return True
    except OSError:
        return False
