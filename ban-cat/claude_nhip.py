"""Claude báo tiến độ về màn Phòng Claude của CRM. Chạy ở máy cloud của Claude, chỉ cần Python, git, gh.
  python3 -X utf8 -B ban-cat/claude_nhip.py <tep.json>            báo một lần
  python3 -X utf8 -B ban-cat/claude_nhip.py <tep.json> --lap 60   báo lại mỗi 60 giây, đọc lại tệp mỗi lượt
  python3 -X utf8 -B ban-cat/claude_nhip.py <tep.json> --thu      in ra, không gửi
  python3 -X utf8 -B ban-cat/claude_nhip.py --agent               chỉ báo lượt agent chạy thật máy đã ghi (agent_chay.py), không cần tệp
  thêm --nhat-ky                                                  phiên mở nhiều kho thì Claude Code không nạp hook: đọc giờ chạy từ nhật ký phiên con của riêng kho này

Tệp: {"nhanh_ghep": "viec/ghep-88", "ban": "3.88", "phien": [{"ma", "ten", "tt": "chay|nghi|xong|loi"}],
      "luong": [{"ma", "phien", "ten", "buoc", "tu", "luc", "ghi", "nhanh": "viec/l-...", "giu": true}], "vua": [{"luc", "kieu", "chu", "phien"}]}
Giờ trong tệp là giờ Việt Nam. nhanh bỏ trống thì hiểu là viec/<ma>. Bước tự đổi theo git: nhánh có phần mới đã đẩy là 'xong', đã nằm trong nhánh ghép là 'ghep'.
giu: true thì giữ bước ghi trong tệp (đẩy sớm nhưng còn làm tiếp); bước 'loi', 'cho' cũng được giữ cho tới khi nhánh đã ghép.

Khóa báo tiến độ do cổng mạng của máy cloud tự gắn vào dòng X-Nhip-Key (dòng Authorization thường đã mang khóa chỉ đọc). Tệp này chỉ gửi chữ giữ chỗ, không đọc, không ghi khóa ở đâu.
Chỉ gửi các trường nêu trên. Không gửi nội dung mã, câu ghi của commit. Không ghi tên khách vào tệp; số điện thoại, email có lọt vào thì bị che trước khi gửi."""
import argparse
import datetime as dt
import json
import os
import re
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.request

import agent_chay

NOI = 'https://crm.haiphongglobal.com/tt/api/phong-claude/nhip'
GIU_CHO, GIU_CHO_NHIP = 'Bearer giu-cho', 'giu-cho'  # cổng mạng thay bằng khóa thật
CA = '/root/.ccr/ca-bundle.crt'
VN = dt.timezone(dt.timedelta(hours=7))
TREN, GOM = 'claude-nhip.khoa', 20  # nhiều agent cùng bắt đầu, cùng xong thì gom vào một lần báo
TRAN = {'phien': 12, 'luong': 120, 'vua': 40}
HONG = ('failure', 'timed_out', 'startup_failure')
CHE = ((re.compile(r'[\w.+-]+@[\w-]+\.[\w.-]+'), '(email)'), (re.compile(r'(?<!\d)(?:\+?84|0)(?:[ .-]?\d){8,10}(?!\d)'), '(số điện thoại)'), (re.compile(r'\bhp[nx]_[\w-]+|\b(?:EAA|eyJ|sk-|gh[pousr]_)[\w.-]+'), '(khóa)'))


def chu(v, dai):
    s = ' '.join(str(v or '').split())
    for mau, thay in CHE:
        s = mau.sub(thay, s)
    return s[:dai]


def gio(v):
    """Giờ kèm múi +07:00 để máy chủ không hiểu nhầm. Giờ không ghi múi là giờ Việt Nam."""
    g = dt.datetime.fromisoformat(v) if v else dt.datetime.now(VN)
    return (g.astimezone(VN) if g.tzinfo else g.replace(tzinfo=VN)).isoformat(timespec='seconds')


def lenh(kho, *a, giay=40):
    """Kết quả một lệnh, None nếu hỏng."""
    try:
        r = subprocess.run(a, cwd=kho, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=giay)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


# ---------- Bước của luồng theo git ----------
def nhanh_da_day(kho):
    """{tên nhánh trên GitHub: (mã, giờ commit cuối)}."""
    ds = lenh(kho, 'git', 'for-each-ref', '--format=%(refname:lstrip=3)%09%(objectname)%09%(committerdate:iso-strict)', 'refs/remotes/origin') or ''
    return {t: (ma, luc) for t, ma, luc in (d.split('\t') for d in ds.splitlines() if d.count('\t') == 2)}


def xet_git(kho, nhanh, day, ghep, thang):
    """('ghep'|'xong'|'', giờ). thang: các mã nằm thẳng trên nhánh ghép; nhánh vừa cắt, chưa viết gì, trỏ vào một mã như vậy nên không tính là đã ghép."""
    if nhanh not in day or nhanh == ghep:
        return '', ''
    ma, luc = day[nhanh]
    if ma in thang:
        return '', ''
    if ghep in day and lenh(kho, 'git', 'merge-base', '--is-ancestor', ma, 'origin/' + ghep) is not None:
        vao = lenh(kho, 'git', 'log', '--first-parent', '--ancestry-path', '--reverse', '--format=%cI', f'{ma}..origin/{ghep}')
        return 'ghep', vao.splitlines()[0] if vao else luc
    return 'xong', luc


def kiem_gh(kho, nhanh):
    """(kiem, việc vừa xong) từ lượt kiểm mới nhất của từng nhánh trong phiên. (None, []) nếu không hỏi được GitHub: CRM giữ số lần trước."""
    try:
        ds = json.loads(lenh(kho, 'gh', 'run', 'list', '-L', '60', '--json', 'headBranch,status,conclusion,createdAt,updatedAt') or '')
    except ValueError:
        return None, []
    cuoi = {}
    for r in sorted(ds, key=lambda r: r['createdAt'], reverse=True):
        if r['headBranch'] in nhanh and r['conclusion'] not in ('cancelled', 'skipped'):
            cuoi.setdefault(r['headBranch'], r)
    dat, hong = [n for n, r in cuoi.items() if r['conclusion'] == 'success'], [n for n, r in cuoi.items() if r['conclusion'] in HONG]
    vua = [{'luc': gio(cuoi[n]['updatedAt']), 'kieu': k, 'chu': f'Kiểm {n}: {t}', 'phien': ''} for ds_, k, t in ((dat, 'kiem', 'đạt'), (hong, 'loi', 'hỏng')) for n in ds_]
    return {'dang': sum(r['status'] != 'completed' for r in cuoi.values()), 'dat': len(dat), 'hong': len(hong), 'ghi': chu('Hỏng: ' + ', '.join(hong) if hong else '', 200)}, vua


# ---------- Ghép thành một lần báo ----------
def than_agent(nhat_ky=''):
    """Chỉ gồm lượt agent chạy thật: [{id: mã băm, ma, tu, den}]."""
    return {'phien': [], 'luong': [], 'vua': [], 'chay': agent_chay.doc(nhat_ky)}


def giu_cho_gom():
    """True khi đang có tiến trình khác chờ báo: nó sẽ mang theo cả tin này. Khóa bỏ quên quá hai phút thì lấy lại."""
    khoa = os.path.join(os.path.dirname(agent_chay.NOI), TREN)
    try:
        if os.path.exists(khoa) and time.time() - os.path.getmtime(khoa) > 120:
            os.remove(khoa)
        os.close(os.open(khoa, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
    except OSError:
        return True
    time.sleep(GOM)
    os.remove(khoa)  # bỏ khóa trước khi đọc: tin tới sau lúc này có tiến trình riêng của nó
    return False


def than(tep, kho, nhat_ky=''):
    with open(tep, encoding='utf-8') as f:
        b = json.load(f)
    lenh(kho, 'git', 'fetch', '-q', 'origin', giay=90)  # mất mạng thì dùng phần đã có
    ghep, day = b.get('nhanh_ghep') or '', nhanh_da_day(kho)
    thang = set((lenh(kho, 'git', 'rev-list', '--first-parent', '-n', '3000', 'origin/' + ghep) or '').split()) if ghep in day else set()
    phien = [{'ma': chu(p['ma'], 80), 'ten': chu(p['ten'], 80), 'tt': p.get('tt') or 'chay', 'luc': gio(p.get('luc'))} for p in b.get('phien') or []]
    luong, vua, cac = [], [{'luc': gio(v['luc']), 'kieu': v['kieu'], 'chu': chu(v['chu'], 200), 'phien': chu(v.get('phien'), 80)} for v in b.get('vua') or []], {ghep, 'main'}
    for r in b.get('luong') or []:
        nhanh, ten, buoc, luc = r.get('nhanh') or f"viec/{r['ma']}", chu(r['ten'], 80), r.get('buoc') or 'viet', r.get('luc')
        cac.add(nhanh)
        g, g_luc = xet_git(kho, nhanh, day, ghep, thang)
        if g == 'ghep' or g and not r.get('giu') and buoc not in ('loi', 'cho'):
            buoc, luc = g, g_luc
            vua.append({'luc': gio(luc), 'kieu': 'ghep' if g == 'ghep' else 'viet', 'chu': f"{ten}: {'đã ghép' if g == 'ghep' else 'viết xong, đã đẩy'}", 'phien': chu(r['phien'], 80)})
        luong.append({'ma': chu(r['ma'], 80), 'phien': chu(r['phien'], 80), 'ten': ten, 'buoc': buoc, 'tu': gio(r.get('tu') or luc), 'luc': gio(luc), 'ghi': chu(r.get('ghi'), 200)})
    kiem, vua_kiem = kiem_gh(kho, cac)
    luong.sort(key=lambda r: r['luc'], reverse=True)
    luong.sort(key=lambda r: r['buoc'] in ('ghep', 'xong'))  # quá trần thì bỏ bớt luồng đã xong lâu nhất
    kq = {'phien': phien[:TRAN['phien']], 'luong': luong[:TRAN['luong']], 'vua': sorted(vua + vua_kiem, key=lambda v: v['luc'], reverse=True)[:TRAN['vua']],
          'ghep': {'so': sum(r['buoc'] == 'ghep' for r in luong), 'ban': chu(b.get('ban'), 20)}}
    return kq | ({'kiem': kiem} if kiem else {}) | {'chay': agent_chay.doc(nhat_ky)}


class _KhongChuyen(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        return None  # không mang khóa sang địa chỉ khác


def gui(b):
    """Câu nói kết quả; lỗi thì ném RuntimeError."""
    ctx = ssl.create_default_context()
    if os.path.isfile(CA):
        ctx.load_verify_locations(CA)
    y = urllib.request.Request(NOI, json.dumps(b, ensure_ascii=False).encode(), {'Authorization': GIU_CHO, 'X-Nhip-Key': GIU_CHO_NHIP, 'X-CRM': '1', 'Content-Type': 'application/json', 'User-Agent': 'CRM-nhip/1'}, method='POST')
    try:
        with urllib.request.build_opener(_KhongChuyen, urllib.request.HTTPSHandler(context=ctx)).open(y, timeout=30) as r:
            return f"Đã báo {len(b['phien'])} phiên, {len(b['luong'])} luồng, {len(b.get('chay') or [])} lượt agent, {json.loads(r.read()).get('them', 0)} việc mới"
    except urllib.error.HTTPError as e:
        try:
            cau = json.loads(e.read())['loi']
        except (ValueError, KeyError, TypeError, OSError):
            cau = ''
        raise RuntimeError(f'CRM trả {e.code}. {cau}'.strip()) from None
    except (OSError, ValueError) as e:
        raise RuntimeError(f'Không gửi được: {type(e).__name__}') from None


def main():
    p = argparse.ArgumentParser(description='Báo tiến độ của Claude về CRM')
    p.add_argument('tep', nargs='?')
    p.add_argument('--agent', action='store_true', help='chỉ báo lượt agent chạy thật, không cần tệp')
    p.add_argument('--gom', action='store_true', help='chờ một nhịp để gom nhiều tin, hook dùng')
    p.add_argument('--nhat-ky', nargs='?', const='kho', default='', help='đọc thêm giờ agent chạy từ nhật ký phiên con của kho này')
    p.add_argument('--kho', default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), help='thư mục kho mã')
    p.add_argument('--thu', action='store_true', help='in ra, không gửi')
    p.add_argument('--lap', type=int, default=0, help='số giây giữa hai lượt, ít nhất 30')
    a = p.parse_args()
    if not a.tep and not a.agent:
        p.error('cần tệp tiến độ, hoặc --agent')
    if a.gom and giu_cho_gom():
        return 0
    a.nhat_ky = os.path.expanduser(a.nhat_ky)
    while True:
        ma = 0
        try:
            b = than_agent(a.nhat_ky) if a.agent else than(a.tep, a.kho, a.nhat_ky)
            print(json.dumps(b, ensure_ascii=False, indent=1) if a.thu else f'{dt.datetime.now(VN):%H:%M:%S} {gui(b)}', flush=True)
        except RuntimeError as e:
            ma = 1
            print(e, file=sys.stderr, flush=True)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
            ma = 1
            print(f'Tệp tiến độ chưa đúng: {type(e).__name__} {e}', file=sys.stderr, flush=True)
        if not a.lap:
            return ma
        time.sleep(max(30, a.lap))


if __name__ == '__main__':
    sys.exit(main())
