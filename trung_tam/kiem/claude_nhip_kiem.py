"""Kiểm chương trình Claude báo tiến độ (ban-cat/claude_nhip.py) trên một kho git tạm: bước theo nhánh, số kiểm, che số điện thoại, không lộ khóa, CRM nhận được. Không gọi mạng.
Chạy: python -X utf8 -B trung_tam/kiem/claude_nhip_kiem.py"""
import json
import os
import subprocess
import sys
import tempfile

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [GOC, os.path.join(GOC, 'ban-cat')]
import claude_nhip as C  # noqa: E402
from trung_tam import phong_claude as P  # noqa: E402

so, sai = 0, 0


def kt(ten, dung, them=''):
    global so, sai
    so += 1
    if not dung:
        sai += 1
        print('  SAI  ', ten, str(them)[:600])


with tempfile.TemporaryDirectory(prefix='nhip-') as T:
    goc, kho, tep = os.path.join(T, 'goc.git'), os.path.join(T, 'kho'), os.path.join(T, 'tien-do.json')

    def git(*a):
        subprocess.run(['git', '-c', 'user.name=Thu', '-c', 'user.email=thu@example.com', '-c', 'commit.gpgsign=false', *a], cwd=kho if os.path.isdir(kho) else T, check=True, capture_output=True)

    def viet(ten):
        with open(os.path.join(kho, ten), 'w', encoding='utf-8') as f:
            f.write('x')
        git('add', '-A')
        git('commit', '-qm', 'câu ghi riêng ' + ten)

    git('init', '-q', '--bare', goc)
    git('clone', '-q', goc, kho)
    git('checkout', '-qb', 'viec/ghep')
    viet('nen')
    for n in ('moi-cat', 'da-day', 'da-ghep', 'dang-giu', 'dang-cho', 'chua-day'):
        git('checkout', '-qb', 'viec/' + n, 'viec/ghep')
        if n != 'moi-cat':
            viet(n)
    git('checkout', '-q', 'viec/ghep')
    git('merge', '-q', '--no-ff', '-m', 'Ghép', 'viec/da-ghep')
    git('push', '-q', 'origin', 'viec/ghep', *('viec/' + n for n in ('moi-cat', 'da-day', 'da-ghep', 'dang-giu', 'dang-cho')))
    l = lambda ma, **k: {'ma': ma, 'phien': 'p', 'ten': 'Luồng ' + ma, 'tu': '2026-12-01T08:00:00', **k}  # noqa: E731,E741
    with open(tep, 'w', encoding='utf-8') as f:
        json.dump({'nhanh_ghep': 'viec/ghep', 'ban': '3.88', 'phien': [{'ma': 'p', 'ten': 'Phiên thử'}], 'la': 'không gửi', 'luong': [
            l('moi-cat', buoc='doc'), l('da-day'), l('da-ghep', buoc='cho'), l('dang-giu', buoc='kiem', giu=True), l('dang-cho', buoc='cho'), l('chua-day', ghi='gọi 0900000123, a@b.vn, khóa hpn_abcdef bản 3.88')]}, f)
    that = C.lenh
    gh = [{'headBranch': 'viec/da-day', 'status': 'completed', 'conclusion': 'failure', 'createdAt': '2026-12-01T02:00:00Z', 'updatedAt': '2026-12-01T02:05:00Z'},
          {'headBranch': 'viec/da-day', 'status': 'completed', 'conclusion': 'success', 'createdAt': '2026-12-01T03:00:00Z', 'updatedAt': '2026-12-01T03:05:00Z'},
          {'headBranch': 'viec/da-ghep', 'status': 'completed', 'conclusion': 'failure', 'createdAt': '2026-12-01T03:00:00Z', 'updatedAt': '2026-12-01T03:05:00Z'},
          {'headBranch': 'viec/ghep', 'status': 'in_progress', 'conclusion': '', 'createdAt': '2026-12-01T03:00:00Z', 'updatedAt': '2026-12-01T03:05:00Z'},
          {'headBranch': 'viec/cua-phien-khac', 'status': 'completed', 'conclusion': 'failure', 'createdAt': '2026-12-01T03:00:00Z', 'updatedAt': '2026-12-01T03:05:00Z'}]
    C.lenh = lambda kho, *a, **k: json.dumps(gh) if a[0] == 'gh' else that(kho, *a, **k)
    b = C.than(tep, kho)
    buoc = {r['ma']: r['buoc'] for r in b['luong']}
    kt('bước theo git: vừa cắt giữ nguyên, đã đẩy là xong, đã ghép là ghep, còn giữ thì giữ', buoc == {'moi-cat': 'doc', 'da-day': 'xong', 'da-ghep': 'ghep', 'dang-giu': 'kiem', 'dang-cho': 'cho', 'chua-day': 'viet'}, buoc)
    kt('số phần đã ghép', b['ghep'] == {'so': 1, 'ban': '3.88'}, b['ghep'])
    kt('kiểm lấy lượt mới nhất của từng nhánh trong phiên', b['kiem'] == {'dang': 1, 'dat': 1, 'hong': 1, 'ghi': 'Hỏng: viec/da-ghep'}, b['kiem'])
    ra = json.dumps(b, ensure_ascii=False)
    kt('che số điện thoại, email, khóa; số bản giữ nguyên', not any(t in ra for t in ('0900000123', 'a@b.vn', 'abcdef')) and 'bản 3.88' in ra, ra)
    kt('không gửi trường lạ, câu ghi của commit', 'không gửi' not in ra and 'câu ghi riêng' not in ra)
    kt('giờ ghi rõ múi Việt Nam', all(r['tu'] == '2026-12-01T08:00:00+07:00' for r in b['luong']) and any(v['luc'] == '2026-12-01T10:05:00+07:00' for v in b['vua']), b['vua'])
    d = P.doc_than(json.dumps(b).encode())
    kt('CRM nhận được đúng dạng', len(d['luong']) == 6 and d['kiem'] == b['kiem'] and len(d['vua']) == 4, d)
    kt('chạy lại ra đúng các việc cũ, CRM không ghi trùng', C.than(tep, kho)['vua'] == b['vua'])
    C.lenh = lambda kho, *a, **k: None if a[0] == 'gh' else that(kho, *a, **k)
    kt('không hỏi được GitHub thì bỏ phần kiểm, không báo số 0', 'kiem' not in C.than(tep, kho))
    C.lenh = that

    # ---------- Gửi: dùng bộ mở mạng giả ----------
    da = {}

    class Mo:
        def open(self, y, timeout):
            da.update(noi=y.full_url, dau={k.lower(): v for k, v in y.header_items()})
            raise OSError('không có mạng')
    C.urllib.request.build_opener = lambda *a: Mo()
    try:
        C.gui(b)
        loi = ''
    except RuntimeError as e:
        loi = str(e)
    kt('chỉ gửi chữ giữ chỗ, đúng địa chỉ, mất mạng thì báo gọn', da.get('noi') == 'https://crm.haiphongglobal.com/tt/api/phong-claude/nhip' and da['dau']['authorization'] == C.GIU_CHO and da['dau']['x-nhip-key'] == 'giu-cho' and da['dau']['x-crm'] == '1' and loi == 'Không gửi được: OSError', (da, loi))
    da.clear()
    sys.argv = ['claude_nhip.py', tep, '--kho', kho, '--thu']
    goc_ra, sys.stdout = sys.stdout, open(os.devnull, 'w', encoding='utf-8')
    ma = C.main()
    sys.stdout.close()
    sys.stdout = goc_ra
    kt('--thu không gửi gì', ma == 0 and not da)

print(f'claude_nhip_kiem.py: {so - sai}/{so} đạt')
sys.exit(1 if sai else 0)
