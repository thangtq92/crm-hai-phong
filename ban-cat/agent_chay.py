"""Máy tự ghi agent nào chạy thật: lúc bắt đầu, lúc xong. Claude Code gọi tệp này ở SubagentStart, SubagentStop và sau công cụ Agent (.claude/settings.json).
Chỉ ghi mã băm của lượt chạy, mã agent, giờ. Không ghi tên việc, câu lệnh, câu trả lời, tên khách. Tệp ghi nằm ngoài kho: ~/.cache/crm-hai-phong/agent-chay.jsonl.

Mã agent lấy từ loại agent; loại chung như general-purpose thì lấy từ thẻ [mã agent] mở đầu mô tả. Không rõ thì để trống, không đoán.
Hỏng chỗ nào cũng im lặng thoát mã 0, không in gì, để không chặn phiên. Gửi về CRM là việc của claude_nhip.py; chỉ tự gọi khi môi trường có HP_NHIP=1,
tức là chủ dự án đã khai Khóa báo tiến độ ở cổng mạng. Không có biến đó thì chỉ ghi ở máy, không gọi mạng."""
import datetime as dt
import glob
import hashlib
import json
import os
import re
import subprocess
import sys

KHO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOI = os.environ.get('HP_AGENT_CHAY') or os.path.join(os.path.expanduser('~'), '.cache', 'crm-hai-phong', 'agent-chay.jsonl')
LON, DONG, TRAN, NGAY = 512_000, 2000, 60, 7  # cỡ tệp ghi, số ký tự mã nhận vào, số lượt một lần báo, số ngày
IM = 30  # nhật ký phiên con đứng yên chừng này phút thì coi như đã dừng
VN = dt.timezone(dt.timedelta(hours=7))
THE = re.compile(r'\s*\[([a-z-]{3,30})(?:\s+\d{1,2})?\]')


def cac_ma():
    """Mã agent có thật, đọc từ tên tệp trong .claude/agents."""
    return {t[:-3] for t in os.listdir(os.path.join(KHO, '.claude', 'agents')) if t.endswith('.md')} | {'truong'}


def ma_agent(loai, mo_ta=''):
    ma = cac_ma()
    if loai in ma:
        return loai
    t = THE.match(mo_ta if isinstance(mo_ta, str) else '')
    return t[1] if t and t[1] in ma else ''


def bam(ma):
    ma = str(ma)[:DONG]
    return hashlib.blake2b((ma[6:] if ma.startswith('agent-') else ma).encode(), digest_size=8).hexdigest()


def dong(b):
    """Dữ liệu Claude Code đưa -> dòng cần ghi, None nếu không phải việc của agent."""
    su, luc = b.get('hook_event_name'), dt.datetime.now(VN).isoformat(timespec='seconds')
    if su in ('SubagentStart', 'SubagentStop') and b.get('agent_id'):
        return {'id': bam(b['agent_id']), 'su': 'tu' if su == 'SubagentStart' else 'den', 'ma': ma_agent(b.get('agent_type')), 'luc': luc}
    if su == 'PostToolUse' and b.get('tool_name') in ('Agent', 'Task'):  # chỉ ở đây mới có mô tả đi cùng mã lượt chạy
        vao, ra = b.get('tool_input') or {}, b.get('tool_response') or {}
        if isinstance(ra, dict) and ra.get('agentId') and (ma := ma_agent(vao.get('subagent_type'), vao.get('description'))):
            return {'id': bam(ra['agentId']), 'su': 'the', 'ma': ma, 'luc': luc}
    return None


def ghi(d):
    os.makedirs(os.path.dirname(NOI), mode=0o700, exist_ok=True)
    if os.path.exists(NOI) and os.path.getsize(NOI) > LON:
        os.replace(NOI, NOI + '.cu')
    f = os.open(NOI, os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, 'O_NOFOLLOW', 0), 0o600)
    try:
        os.write(f, (json.dumps(d) + '\n').encode())  # một lần ghi một dòng: nhiều agent cùng ghi không chen vào nhau
    finally:
        os.close(f)


def _gio(chu):
    return dt.datetime.fromisoformat(json.loads(chu)['timestamp'].replace('Z', '+00:00')).astimezone(VN)


def thu_muc_kho(goc):
    """Thư mục nhật ký của riêng kho này: Claude Code đặt tên theo đường dẫn kho, chữ lạ thành dấu gạch. Đang đứng ở thư mục việc thì gồm cả kho chính."""
    noi = [KHO]
    try:
        with open(os.path.join(KHO, '.git'), encoding='utf-8') as f:  # thư mục việc riêng: .git là tệp trỏ về kho chính
            noi += re.findall(r'^gitdir: (.+)[\\/]\.git[\\/]worktrees[\\/]', f.read())
    except (OSError, ValueError):
        pass
    return list(dict.fromkeys(os.path.join(goc, 'projects', re.sub('[^A-Za-z0-9]', '-', x)) for x in noi))


def _chi_kho(noi):
    """Chỗ được đọc. 'kho', thư mục chung của máy hay thư mục của dự án khác đều thu về thư mục của kho này: không đọc nhật ký dự án khác."""
    goc = os.environ.get('CLAUDE_CONFIG_DIR') or os.path.join(os.path.expanduser('~'), '.claude')
    cua, chung, d = thu_muc_kho(goc), os.path.realpath(os.path.join(goc, 'projects')), os.path.realpath(noi)
    trong = lambda a, b: a == b or a.startswith(b.rstrip(os.sep) + os.sep)  # noqa: E731
    if noi == 'kho' or trong(chung, d) or trong(d, chung) and not any(trong(d, os.path.realpath(c)) for c in cua):
        return cua
    return [noi]


def _nhat_ky(thu_muc):
    """Lượt chạy theo nhật ký phiên con Claude Code để lại, dùng khi phiên không nạp hook. Chỉ đọc loại agent, thẻ mở đầu mô tả và giờ."""
    for tep in glob.glob(os.path.join(glob.escape(thu_muc), '**', 'subagents', '**', 'agent-*.jsonl'), recursive=True):
        try:
            with open(tep[:-6] + '.meta.json', encoding='utf-8') as f:
                m = json.load(f)
            with open(tep, 'rb') as f:
                tu = next(_gio(x) for x in f if json.loads(x).get('type') == 'assistant')  # các dòng trước là phần chép từ phiên mẹ, mang giờ cũ hơn
                f.seek(max(0, os.path.getsize(tep) - 200_000))
                duoi = f.read().splitlines()
            cuoi = tu
            for x in reversed(duoi):  # dòng cuối có thể đang ghi dở, dòng đầu của đoạn có thể bị cắt
                try:
                    cuoi = _gio(x)
                    break
                except (ValueError, KeyError, TypeError, AttributeError):
                    continue
        except (OSError, ValueError, KeyError, TypeError, AttributeError, StopIteration):
            continue
        xong = m.get('finished') or (dt.datetime.now(VN) - cuoi).total_seconds() > IM * 60
        yield {'id': bam(os.path.basename(tep)[:-6]), 'ma': ma_agent(m.get('agentType'), m.get('description')), 'tu': tu.isoformat(timespec='seconds'), 'den': max(tu, cuoi).isoformat(timespec='seconds') if xong else ''}


def doc(nhat_ky=''):
    """[{id, ma, tu, den: '' là chưa thấy báo xong}] trong NGAY ngày, mới nhất trước. Lượt chỉ có lúc xong mà không có lúc bắt đầu là agent nội bộ của Claude Code, bỏ.
    nhat_ky: 'kho' là đọc thêm nhật ký phiên con của kho này."""
    kq = {r['id']: r for t in (_chi_kho(nhat_ky) if nhat_ky else ()) for r in _nhat_ky(t)}
    may = {}
    for t in (NOI + '.cu', NOI):
        try:
            with open(t, encoding='utf-8') as f:
                ds = f.read().splitlines()
        except (OSError, ValueError):
            continue
        for x in ds:
            try:
                d = json.loads(x)
                o = may.setdefault(d['id'], {'id': d['id'], 'ma': '', 'tu': '', 'den': ''})
                o['ma'] = o['ma'] or d['ma']
                if d['su'] == 'tu':
                    o['tu'], o['den'] = o['tu'] or d['luc'], ''  # chạy tiếp thì lại là đang chạy
                elif d['su'] == 'den':
                    o['den'] = d['luc']
            except (ValueError, KeyError, TypeError):
                continue
    for i, o in may.items():
        if o['tu']:
            kq[i] = o | {'ma': o['ma'] or kq.get(i, o)['ma']}
    moc = (dt.datetime.now(VN) - dt.timedelta(days=NGAY)).isoformat(timespec='seconds')
    return sorted((r for r in kq.values() if r['tu'] >= moc), key=lambda r: r['tu'], reverse=True)[:TRAN]


def main():
    try:
        d = dong(json.load(sys.stdin))
        if d:
            ghi(d)
            if os.environ.get('HP_NHIP') == '1':
                subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.join(KHO, 'ban-cat', 'claude_nhip.py'), '--agent', '--gom'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    except Exception:  # noqa: BLE001, S110 hook không được làm hỏng phiên, kể cả khi dữ liệu lạ
        pass
    return 0


if __name__ == '__main__':
    sys.exit(main())
