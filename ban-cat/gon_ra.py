"""Giữ cho mỗi lệnh tốn ít token nhất. Claude Code tự gọi sau mỗi lệnh Bash, xem .claude/settings.json, cho phiên chính lẫn mọi agent.
1. Kết quả dài hơn TRAN ký tự: lưu đủ ra tệp ngoài kho, chỉ đưa vào phiên phần đầu, các dòng báo hỏng ở giữa, phần cuối và đường dẫn tệp.
2. Đếm số lệnh của từng agent, của phiên: tới mốc thì nhắc chốt việc, bàn giao.
Hỏng chỗ nào cũng im lặng thoát mã 0, giữ nguyên kết quả gốc, không chặn phiên. Lệnh báo lỗi (mã khác 0) không đi qua đây."""
import hashlib
import json
import os
import re
import sys
import time

TRAN, DAU, CUOI, LOI = 8000, 2500, 3500, 1500  # ký tự
MOC_AGENT, MOC_PHIEN = (60, 100, 140), 250  # số lệnh. Phiên chính nhắc ở mỗi bội của MOC_PHIEN
GIU = 2 * 86400  # tệp kết quả giữ hai ngày
NOI = os.environ.get('HP_GON_RA') or os.path.join(os.path.expanduser('~'), '.cache', 'crm-hai-phong', 'ket-qua')
HONG = re.compile(r'SAI|HỎNG|DỪNG|CẢNH BÁO|không đạt|Traceback|\w*Error\b|\bFAIL|\bfatal:|CONFLICT|Cần hỏi', re.I)


def gon(chu, tep):
    """Bản rút gọn của chu; đủ chữ thì trả nguyên."""
    if len(chu) <= TRAN:
        return chu
    giua, loi, dai = chu[DAU:-CUOI], [], 0
    for d in giua.split('\n'):
        if HONG.search(d):
            d = d.strip()[:300]
            if dai + len(d) > LOI:
                loi.append('(còn dòng báo hỏng nữa, tìm trong tệp)')
                break
            loi.append(d)
            dai += len(d)
    return (chu[:DAU] + f'\n\n[... rút {len(giua)} ký tự ở giữa. Đủ {len(chu)} ký tự ở {tep}: tìm bằng grep -n hoặc sed -n đúng đoạn, đừng in lại cả tệp]\n'
            + ('Dòng có thể báo hỏng trong phần bị rút:\n' + '\n'.join(loi) + '\n' if loi else '') + '[...]\n\n' + chu[-CUOI:])


def luu(chu):
    os.makedirs(NOI, mode=0o700, exist_ok=True)
    for t in os.scandir(NOI):
        if t.is_file(follow_symlinks=False) and t.name.endswith('.txt') and time.time() - t.stat().st_mtime > GIU:
            os.remove(t.path)
    tep = os.path.join(NOI, hashlib.blake2b(chu.encode('utf-8', 'replace'), digest_size=8).hexdigest() + '.txt')
    with os.fdopen(os.open(tep, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w', encoding='utf-8', errors='replace') as f:
        f.write(chu)
    return tep


def dem(ma):
    """Số lệnh đã chạy của một agent hoặc phiên, tính cả lệnh này. Mỗi lệnh ghi một ký tự nên hai lệnh chạy cùng lúc không mất số."""
    os.makedirs(NOI, mode=0o700, exist_ok=True)
    tep = os.path.join(NOI, hashlib.blake2b(ma.encode(), digest_size=8).hexdigest() + '.dem')
    f = os.open(tep, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    try:
        os.write(f, b'.')
        return os.fstat(f).st_size
    finally:
        os.close(f)


def nhac(so, agent):
    if agent and so in MOC_AGENT:
        return f'Agent này đã chạy {so} lệnh, mỗi lệnh sau đều phải đọc lại tất cả. Làm xong phần đang dở thì commit, kiểm, báo cáo phần đã xong và phần còn lại để giao người mới. Không bỏ bài kiểm.'
    if not agent and so % MOC_PHIEN == 0:
        return f'Phiên này đã chạy {so} lệnh nên mỗi câu đều nặng. Việc khác hẳn thì đề nghị người dùng mở phiên mới, kèm bản bàn giao ngắn.'
    return ''


def xu(b):
    """Dữ liệu Claude Code đưa -> phần trả lời, {} là giữ nguyên."""
    r, kq = b.get('tool_response'), {}
    if b.get('tool_name') != 'Bash' or not isinstance(r, dict):
        return {}
    chu = r.get('stdout')
    if isinstance(chu, str) and len(chu) > TRAN and not r.get('isImage') and not r.get('persistedOutputPath'):
        kq['updatedToolOutput'] = {**r, 'stdout': gon(chu, luu(chu))}
    if n := nhac(dem(str(b.get('session_id')) + str(b.get('agent_id') or '')), b.get('agent_id')):
        kq['additionalContext'] = n
    return {'hookSpecificOutput': {'hookEventName': 'PostToolUse', **kq}} if kq else {}


if __name__ == '__main__':
    try:
        if kq := xu(json.load(sys.stdin)):
            print(json.dumps(kq, ensure_ascii=False))
    except Exception:  # noqa: BLE001  công cụ phụ, không được làm hỏng lệnh đang chạy
        pass
