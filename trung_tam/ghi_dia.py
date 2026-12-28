"""Ghi tệp trên đĩa an toàn: ghi trọn tệp mới rồi mới thay tệp cũ."""
import json
import os
import secrets
import time


def _ra_json(d):
    return (json.dumps(d, ensure_ascii=False, indent=1) + '\n').encode()


def _ghi_tep(tep, data):
    """Ghi trọn tệp rồi mới thay bản cũ, để không ai đọc phải tệp dở."""
    tam = f'{tep}.{secrets.token_hex(4)}.tam'
    try:
        with open(tam, 'wb') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        for lan in range(20):
            try:
                return os.replace(tam, tep)
            except PermissionError:  # Windows: có chương trình đang đọc tệp cũ
                if lan == 19:
                    raise
                time.sleep(.1)
    finally:
        if os.path.exists(tam):
            os.remove(tam)
