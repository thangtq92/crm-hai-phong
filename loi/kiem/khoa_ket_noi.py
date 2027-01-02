"""Khóa kết nối đặt từ Trung tâm (/noi-bo/khoa): thử trước khi lưu, khóa hỏng thì khóa cũ còn nguyên, không trả khóa, người ngoài không gọi được."""
import base64
import contextlib
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import subprocess
import sys
import time

from .chat_gia import KHOA_PAGE, ChatGia
from .hang import _chep, _may_chu, _thu_muc
from .pancake import KHOA, Gia as Pos
from .tc_gia import KHOA as KHOA_TC, Gia as Ai
from .wp_gia import KHOA as KHOA_WP, MAY, TK, Gia as Web

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MA = """import sys, json; sys.path.insert(0, sys.argv[1])
from crm import core, du_an, noi_bo
du_an.nap_api()
if not du_an.DV: import crm.api_don  # như server.py: phần đơn hàng nạp trước
if du_an.D['ket_noi']: import crm.api_nguon
from crm.nguon import lay_khoa, luu_khoa
ra = []
for m, b in json.loads(sys.stdin.read()):
    try:
        if m == 'O': ra.append(lay_khoa(b)); continue
        if m == 'CU': luu_khoa(*b); ra.append(''); continue
        if m == 'GOI':  # gọi ra ngoài thật bằng mã của phần mềm, tới máy giả
            from crm.nguon import goi_lich, pk_chat, wordpress
            try:
                {'lich': lambda: goi_lich.goi('x'), 'noi_lich': lambda: goi_lich.luu(*b[1:]), 'trang': lambda: wordpress.tai(b[1]), 'web': lambda: wordpress.thu(wordpress.doc()), 'page': lambda: pk_chat.Goi(b[1]).post('/page_customers/x/notes', {})}[b[0]]()
                ra.append('')
            except Exception as e: ra.append(type(e).__name__)
            continue
        if m == 'THU':  # dán khóa ở màn của dự án khi bên kia không trả lời: trả [có bị từ chối không, bộ đếm có đổi không]
            import importlib
            from types import SimpleNamespace
            from crm.nguon import nhip_api
            md, ham, he, than = b
            M = du_an._nap(md[3:]) if md.startswith('da.') else importlib.import_module(md)
            M.can_mk = lambda x: None
            cu = nhip_api.xem(he)
            with core.LOCK:
                try: getattr(M, ham)(SimpleNamespace(db=core.db(), user={'id': 'x'}, body=than)); loi = ''
                except core.Loi as e: loi = e.msg
            ra.append([loi, nhip_api.xem(he) == cu]); continue
        if m == 'GET':
            with core.doc() as db: ra.append(noi_bo.DUONG[m, '/noi-bo/khoa'](db, {}, {})); continue
        with core.LOCK:
            db = core.db(); ra.append(noi_bo.DUONG[m, '/noi-bo/khoa'](db, b, {})); db.commit()
    except core.Loi as e: ra.append({'loi': e.msg})
print(json.dumps(ra))"""


def goi(t, env, *ds):
    p = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', MA, ROOT], input=json.dumps(ds), capture_output=True, text=True, encoding='utf-8', timeout=60,
                       env={**os.environ, 'CRM_DU_AN': t.du_an, 'CRM_DB': t.db_path, **env})
    if p.returncode:
        raise RuntimeError(p.stderr[-1500:])
    return json.loads(p.stdout)


def kiem(t):
    ok, ai, pos = t.ok, Ai(), Pos()
    env = dict(PANCAKE_GOC=pos.goc, CLAUDE_GOC=ai.goc, OPENAI_GOC=ai.goc, GEMINI_GOC=ai.goc)
    ok('không vào được bằng đường thường', [t.ql.goi(m, '/noi-bo/khoa', *b)[0] in (403, 404) for m, b in (('GET', ()), ('POST', ({'ma': 'claude', 'viec': 'bo'},)))] == [True] * 2)
    co = [d['ma'] for d in goi(t, env, ['GET', 0])[0]['ds']]
    ok('chỉ hiện kết nối dự án có dùng', set(co) <= {'pancake', 'claude', 'gpt', 'gemini', 'facebook'} and ('pancake' in co) == bool(t.kb.get('ket_noi', {}).get('pancake')) and ('gpt' in co) == ('gemini' in co), co)
    them(t, env)
    khong = next((m for m in ('gpt', 'pancake') if m not in co), 'la')
    r = goi(t, env, ['POST', {'ma': khong, 'viec': 'luu', 'khoa': 'x' * 40}], ['POST', {'ma': 'la', 'viec': 'thu'}], ['POST', {}])
    ok('kết nối dự án không dùng, tên lạ thì từ chối', all('loi' in d for d in r), r)
    dung = {'pancake': (KHOA, 'pancake'), 'claude': (KHOA_TC['claude'], 'claude'), 'gpt': (KHOA_TC['gpt'], 'openai'), 'gemini': (KHOA_TC['gemini'], 'gemini')}
    sai = {'pancake': 'khoa-cua-hang-khac-0123456789', 'claude': 'sk-ant-' + 'z' * 40, 'gpt': 'sk-' + 'z' * 40, 'gemini': 'AIza' + 'z' * 35}
    for ma in [m for m in co if m in dung]:
        k, o = dung[ma]
        r = goi(t, env, ['POST', {'ma': ma, 'viec': 'thu'}], ['CU', [o, k]], ['POST', {'ma': ma, 'viec': 'luu', 'khoa': sai[ma]}], ['POST', {'ma': ma, 'viec': 'luu', 'khoa': 'mat khau tu dien'}],
                ['POST', {'ma': ma, 'viec': 'luu', 'khoa': None}], ['POST', {'ma': ma, 'viec': 'la', 'khoa': k}], ['O', o], ['POST', {'ma': ma, 'viec': 'thu'}])
        ok(f'{ma}: chưa có khóa thì báo rõ', 'Chưa có khóa' in r[0].get('loi', ''), r[0])
        ok(f'{ma}: khóa bên kia không nhận, sai dạng, trống, lệnh lạ đều bị từ chối, khóa đang dùng còn nguyên', all('loi' in d for d in r[2:6]) and r[6] == k, r[2:6])
        ok(f'{ma}: thử khóa đang dùng', r[7].get('chu') and k not in str(r[7]), r[7])
        r = goi(t, env, ['CU', [o, '']], ['POST', {'ma': ma, 'viec': 'luu', 'khoa': f'  {k} '}], ['O', o], ['GET', 0], ['POST', {'ma': ma, 'viec': 'bo'}], ['O', o])
        ok(f'{ma}: lưu được, chỉ trả 4 chữ cuối', r[1].get('chu') and r[2] == k and k not in json.dumps(r[3]) and next(d for d in r[3]['ds'] if d['ma'] == ma) == {'ma': ma, 'co': True, 'duoi': k[-4:]}, (r[1], r[3]))
        ok(f'{ma}: bỏ khóa', r[4].get('chu') and r[5] == '', r[4])
        nk = t.sql("SELECT chi_tiet FROM nhat_ky WHERE viec='Kết nối và khóa'")
        ok(f'{ma}: có nhật ký, không ghi khóa', any(f'Đổi khóa {ma}' in n[0] for n in nk) and any(f'Bỏ khóa {ma}' in n[0] for n in nk) and k[:20] not in str(nk), nk)
    if 'pancake' in co:
        t.sql("INSERT OR REPLACE INTO settings(key,value) VALUES('nguon_pancake',?)", json.dumps({'shop': 'cua-hang-khong-co', 'bat': True}))
        r = goi(t, env, ['CU', ['pancake', 'khoa-dang-chay-0123456789']], ['POST', {'ma': 'pancake', 'viec': 'luu', 'khoa': KHOA}], ['O', 'pancake'], ['POST', {'ma': 'pancake', 'viec': 'bo'}])
        ok('POS: khóa của cửa hàng khác thì không đè khóa đang chạy', 'cửa hàng đang nối' in r[1].get('loi', '') and r[2] == 'khoa-dang-chay-0123456789', r)
        chet = 'http://127.0.0.1:9'
        ds = [['THU', ['crm.api_nguon', 'dat_khoa', 'pancake', {'khoa': KHOA}]]]
        ds += [['THU', ['crm.api_chat', 'luu_page', 'chat', {'id': 'kx-9', 'khoa': KHOA_PAGE}]]] if 'chat' in t.kb.get('ket_noi', {}) else []
        ds += [['THU', ['da.ads_that', 'dat_khoa', 'facebook', {'khoa': 'EAA' + 'b' * 60}]]] if 'facebook' in co else []
        kq = goi(t, {**env, 'PANCAKE_GOC': chet, 'PANCAKE_CHAT_GOC': chet, 'FACEBOOK_GOC': chet}, *ds)
        ok('dán thử khóa ở màn của dự án mà hỏng thì không ghi vào bộ đếm của khóa đang dùng', all(l and y for l, y in kq), kq)
        ok('POS: bỏ khóa thì tắt kết nối', json.loads(t.sql("SELECT value FROM settings WHERE key='nguon_pancake'")[0][0])['bat'] is False)

    thu_sai(t, env, co)
    dung_khoa(t, env, co, ai)
    chi_chu(t, co)


def thu_sai(t, env, co):
    """Dán thử một khóa sai không đổi tình trạng của khóa đang dùng. Khóa đang dùng bị từ chối thật thì báo phải đổi khóa."""
    if 'gpt' not in co:  # chỉ AI của Trợ lý chuyên môn lấy tình trạng từ bộ đếm lượt gọi
        return
    tot, sai = {'claude': KHOA_TC['claude'], 'gpt': KHOA_TC['gpt']}, {'claude': 'sk-ant-' + 'z' * 40, 'gpt': 'sk-' + 'z' * 40}
    ok, o = t.ok, {'claude': 'claude', 'gpt': 'openai'}
    dong = lambda r, ma: next(d for d in r['them'] if d['ma'] == ma)  # noqa: E731
    for ma in tot:
        r = goi(t, env, ['CU', [o[ma], sai[ma]]], ['POST', {'ma': ma, 'viec': 'thu'}], ['GET', 0], ['POST', {'ma': ma, 'viec': 'luu', 'khoa': tot[ma]}], ['GET', 0])
        time.sleep(1.1)  # giờ ghi tới giây: lượt thử sai phải mới hơn hẳn lượt chạy tốt
        r += goi(t, env, ['POST', {'ma': ma, 'viec': 'luu', 'khoa': sai[ma]}], ['GET', 0], ['CU', [o[ma], '']])
        if ma == 'claude':  # gpt còn phải chọn loại AI mới tính là đang nối
            ok('claude: khóa đang dùng bị từ chối thì báo bên kia không nhận khóa', 'loi' in r[1] and (dong(r[2], ma)['muc'], dong(r[2], ma)['noi']) == ('nguy', True) and 'khóa' in dong(r[2], ma)['ct'], dong(r[2], ma))
            ok('claude: đổi sang khóa tốt thì hết báo hỏng ngay', r[3].get('chu') and dong(r[4], ma)['muc'] == 'tot' and dong(r[4], ma)['luc'], (r[3], dong(r[4], ma)))
        ok(f'{ma}: dán thử khóa sai thì khóa đang dùng không bị báo hỏng', 'loi' in r[5] and dong(r[6], ma) == dong(r[4], ma), (r[5], dong(r[6], ma)))


def dung_khoa(t, env, co, ai):
    """Lượt gọi bằng khóa nào thì chỉ nói về khóa đó: lịch chạy không dính khóa Claude, trang công khai không dính khóa website."""
    if 'gpt' not in co:
        return
    ok, dong = t.ok, lambda r, ma: next(d for d in r['them'] if d['ma'] == ma)
    lich, noi = ['GOI', ['lich']], ['GOI', ['noi_lich', 'https://api.anthropic.com/v1/claude_code/routines/trig_01ThuNghiem234/fire', 'sk-ant-' + 'oat01-KhoaGiaDeKiem']]
    ai.tra_mo = (401, {'error': {}})
    truoc = dong(goi(t, env, ['CU', ['claude', KHOA_TC['claude']]], ['GET', 0])[1], 'claude')
    time.sleep(1.1)  # giờ ghi tới giây
    r = goi(t, env, ['GET', 0], noi, lich, ['GET', 0], noi, ['GET', 0])
    ok('lịch bị từ chối khóa: dòng Claude vẫn tốt, dòng Lịch chạy báo phải đổi khóa', r[2] == 'Loi' and truoc['muc'] == 'tot' and dong(r[3], 'claude') == truoc and dong(r[3], 'lich-tro-ly')['muc'] == 'nguy', r[3]['them'])
    ok('nối lại lịch bằng khóa mới: hết báo hỏng, chưa chạy thì không có giờ', (dong(r[5], 'lich-tro-ly')['muc'], dong(r[5], 'lich-tro-ly')['luc']) == ('tot', ''), dong(r[5], 'lich-tro-ly'))
    ai.tra_mo = (504, {})
    r = goi(t, env, lich, ['GET', 0])
    ok('lịch chưa rõ đã nhận chưa thì không tính là hỏng', r[0] == 'ChuaRo' and dong(r[1], 'lich-tro-ly')['muc'] == 'tot', r)
    ai.tra_mo = None
    r = goi(t, env, lich, ['GET', 0], ['CU', ['tro_ly_lich', '']], ['CU', ['claude', '']])
    ok('lịch chạy được: có giờ chạy ở dòng Lịch chạy, không ở dòng Claude', r[0] == '' and dong(r[1], 'lich-tro-ly')['luc'] and dong(r[1], 'claude') == truoc, r)
    w = Web()
    try:
        e2, khoa = {**env, 'HP_NS_KIEM': '1', 'WP_GIA': str(w.cong)}, lambda k: ['CU', ['wordpress', json.dumps(dict(dia_chi='https://' + MAY, tai_khoan=TK, khoa=k))]]
        w.hong = {('GET', '/robots.txt'): 403}
        r = goi(t, e2, khoa(KHOA_WP), ['GOI', ['web']], ['GET', 0])
        time.sleep(1.1)  # giờ ghi tới giây
        r += goi(t, e2, ['GOI', ['trang', f'https://{MAY}/robots.txt']], ['GOI', ['trang', f'https://{MAY}/']], ['GET', 0], khoa('Zz99' * 6), ['GOI', ['web']], ['GET', 0], ['CU', ['wordpress', '']])
        ok('tải trang công khai, được hay bị chặn, không đổi tình trạng khóa website', r[1] == '' and dong(r[2], 'website')['muc'] == 'tot' and dong(r[2], 'website')['luc'] and dong(r[5], 'website') == dong(r[2], 'website'), (r[2], r[5]))
        ok('website từ chối đúng khóa đang dùng thì báo phải đổi khóa', dong(r[8], 'website')['muc'] == 'nguy', dong(r[8], 'website'))
    finally:
        w.tat()


def them(t, env):
    """Khóa không đặt được từ Trung tâm nhưng dự án có giữ: từng Page, AI, website, lịch, khóa phiên. Chỉ tình trạng, không khóa."""
    ok, chat = t.ok, 'chat' in t.kb.get('ket_noi', {})
    ds = goi(t, env, ['GET', 0])[0]['them']
    dv = [d['ma'] for d in ds if d['ma'] != 'chat']
    ok('khóa thêm: dự án Dịch vụ đủ sáu loại, dự án khác không có', dv in ([], ['claude', 'gpt', 'gemini', 'website', 'lich-tro-ly', 'phien-tro-ly']) and bool(dv) == bool(t.sql("SELECT 1 FROM sqlite_master WHERE name='dv_tc_vong'")), ds)
    ok('khóa thêm: chưa có gì thì không báo lỗi, không có giờ chạy', all(d['muc'] == 'tat' and not d['noi'] and not d['luc'] for d in ds if d['ma'] != 'chat'), ds)
    if t.sql("SELECT 1 FROM sqlite_master WHERE name='chat_page'") and chat:
        # Trên bản chép: máy chủ thử đang chạy cũng kéo tin, gặp Page giả chưa có khóa là đánh dấu dừng ngay giữa bài
        tep = os.path.join(_thu_muc(t, 'khoa-page'), 'crm.db')
        with contextlib.closing(sqlite3.connect(t.db_path, timeout=10)) as goc, contextlib.closing(sqlite3.connect(tep)) as chep:
            goc.backup(chep)
        env = {**env, 'CRM_DB': tep}

        def sql(s, *a):
            with contextlib.closing(sqlite3.connect(tep, timeout=10)) as c, c:
                c.execute(s, a)
        sql("INSERT OR REPLACE INTO settings(key,value) VALUES('nguon_chat','{\"bat\": true}')")
        sql("INSERT INTO chat_page(id,ten,bat,luc,loi,dung) VALUES('kx-1','Page thu A',1,?,'',0),('kx-2','Page thu B',1,'','Page không nhận khóa',1),('kx-3','Page thu C',0,'','',0)", time.strftime('%Y-%m-%dT%H:%M:%S'))
        r = goi(t, env, *[['CU', [f'chat:kx-{i}', 'khoa-page-bia-0123456789']] for i in (1, 2, 3)], ['GET', 0], *[['CU', [f'chat:kx-{i}', '']] for i in (1, 2, 3)])[3]
        ok('từng Page: đang chạy, đã dừng, tắt lấy tin mà vẫn trả lời khách được; không lộ khóa', [(d['muc'], d['noi'], d['co'], d.get('chi_gui')) for d in r['them'] if d.get('page', '').startswith('Page thu')] == [('tot', True, True, False), ('nguy', True, True, False), ('tot', True, True, True)] and 'khoa-page-bia' not in json.dumps(r), r['them'])
        for ten, cai, can in (('tắt lấy tin toàn kết nối, vẫn cho trả lời: khóa vẫn đang dùng, Page bị từ chối khóa vẫn báo', {'bat': False}, [('tot', True), ('nguy', True), ('tot', True)]),
                              ('tắt trả lời: Page tắt lấy tin mới là không dùng', {'bat': True, 'gui': False}, [('tot', True), ('nguy', True), ('tat', False)]),
                              ('tắt cả lấy tin và trả lời: không khóa nào đang dùng', {'bat': False, 'gui': False}, [('tat', False)] * 3)):
            sql("UPDATE settings SET value=? WHERE key='nguon_chat'", json.dumps(cai))
            r = goi(t, env, *[['CU', [f'chat:kx-{i}', 'khoa-page-bia-0123456789']] for i in (1, 2, 3)], ['GET', 0], *[['CU', [f'chat:kx-{i}', '']] for i in (1, 2, 3)])[3]
            ok(ten, [(d['muc'], d['noi']) for d in r['them'] if d.get('page', '').startswith('Page thu')] == can, r['them'])
        sql("UPDATE settings SET value='{\"bat\": true}' WHERE key='nguon_chat'")
        pk, p3 = ChatGia(), lambda r: next(d for d in r['them'] if d.get('page') == 'Page thu C')
        pk.page['kx-3'] = ('Page thu C', KHOA_PAGE)
        r = goi(t, {**env, 'PANCAKE_CHAT_GOC': pk.goc}, ['CU', ['chat:kx-3', 'khoa-page-bia-0123456789']], ['GOI', ['page', 'kx-3']], ['GET', 0], ['CU', ['chat:kx-3', KHOA_PAGE]], ['GOI', ['page', 'kx-3']], ['GET', 0], ['CU', ['chat:kx-3', '']])
        ok('Page chỉ còn trả lời khách bị từ chối khóa lúc gửi: báo phải đổi khóa', r[1] == 'LoiPancake' and (p3(r[2])['muc'], p3(r[2])['chi_gui']) == ('nguy', True) and 'khóa' in p3(r[2])['ct'], p3(r[2]))
        ok('gửi được: hết báo, có giờ chạy lần cuối', r[4] == '' and p3(r[5])['muc'] == 'tot' and p3(r[5])['luc'] and not p3(r[5])['ct'], p3(r[5]))


def chi_chu(t, co):
    """Sau Trung tâm: quản lý dự án không phải Chủ thì không đặt, đổi, bỏ được khóa nào, kể cả tự khai cờ. Chủ đi qua được cửa này."""
    ok, db, khoa = t.ok, os.path.join(_thu_muc(t, 'tt-khoa'), 'crm.db'), secrets.token_bytes(32)
    _chep(t.db_path, db).close()
    qid, tep = t.ql.get('me')[1]['user']['id'], os.path.join(os.path.dirname(db), 'bi-mat.json')
    giu = {'pancake': 'p' * 20, 'claude': 'sk-ant-' + 'c' * 40, 'openai': 'g' * 20, 'gemini': 'm' * 20, 'facebook': 'f' * 50, 'chat:page-1': 'k' * 20}
    with open(tep, 'w', encoding='utf-8') as f:
        json.dump(giu, f)
    dang = lambda: json.load(open(tep, encoding='utf-8'))  # noqa: E731
    lenh = []
    c = '/api/chat/cai/'
    if 'pancake' in co:
        lenh += [('/api/nguon/pancake/khoa', {'khoa': 'z' * 20}), ('/api/nguon/pancake/xoa_khoa', {})]
    if 'claude' in co and 'gpt' not in co:
        lenh += [(c + 'page', {'id': 'page-1', 'khoa': 'z' * 40}), (c + 'tai_khoan', {'khoa': 'z' * 40, 'chon': ['page-1']}), (c + 'page_doi', {'id': 'page-1', 'bo': True}),
                 (c + 'ai', {'khoa': 'sk-ant-' + 'z' * 40}), (c + 'ai', {'bo_khoa': True})]
    if 'facebook' in co:
        lenh += [('/api/ads/pos_fb/khoa', {'khoa': 'z' * 50}), ('/api/ads/pos_fb/xoa_khoa', {})]
    if 'gpt' in co:
        lenh += [('/api/dv/tc/cong', {'ma': m, 'khoa': k}) for m in ('claude', 'gpt', 'gemini') for k in ('', 'z' * 50)] + [('/api/dv/tc/cong/phien', {'viec': v}) for v in ('tao', 'bo')]
    with _may_chu(t, db, t.du_an, CRM_KHOA=khoa.hex()) as port:
        def goi_(m, p, body=None, **them):
            nd = base64.urlsafe_b64encode(json.dumps(dict(n=qid, m=m, p=p, h=time.time() + 60, ip='127.0.0.1', **them)).encode()).decode().rstrip('=')
            return type(t.ql)(port).goi(m, p, body, dau={'X-HP-Danh-Tinh': nd + '.' + hmac.new(khoa, nd.encode(), hashlib.sha256).hexdigest()})
        kq = [goi_('POST', p, {**b, 'chu': True}, **k) for p, b in lenh for k in ({}, {'chu': 'true'}, {'chu': 1}, {'mk': True})]
        ok('quản lý không phải Chủ: mọi đường đổi, bỏ khóa đều bị chặn, khóa còn nguyên', all(r[0] == 403 for r in kq) and dang() == giu, [{k: v for k, v in dang().items() if giu.get(k) != v}, *giu.keys() - dang().keys()] + [(p, r[0]) for (p, _), r in zip([x for x in lenh for _ in range(4)], kq) if r[0] != 403])
        kq = [goi_('POST', p, {**b, 'mk': True, **m}, chu=True) for p, b in lenh for m in ({}, {'mat_khau': 'sai'})]
        ok('Chủ chưa gõ lại đúng mật khẩu: mọi đường đổi, bỏ khóa đều bị chặn, khóa còn nguyên', all(r[0] == 400 and 'Mật khẩu' in r[1].get('loi', '') for r in kq) and dang() == giu, [(x[0], r) for x, r in zip([x for x in lenh for _ in range(2)], kq) if r[0] != 400])
        ok('màn biết ai là Chủ', [goi_('GET', '/api/me', **k)[1]['user']['chu'] for k in ({}, {'chu': 1}, {'chu': True})] == [False, False, True])
        if 'pancake' in co:
            r = [goi_('POST', '/api/nguon/pancake/tat', {}, **k)[0] for k in ({}, {'chu': True})]  # từ 31/12/2026 bật tắt là quyền Chủ giữ, xem quyen_chu.py
            ok('quản lý không tắt được kết nối, Chủ tắt được, khóa còn nguyên', r == [403, 200] and dang() == giu, r)
            ok('Chủ bỏ được khóa', goi_('POST', '/api/nguon/pancake/xoa_khoa', {}, chu=True, mk=True)[0] == 200 and 'pancake' not in dang())
        if 'gpt' in co:
            r = goi_('POST', '/api/dv/tc/cong', {'ma': 'gpt', 'khoa': ''}, chu=True, mk=True)
            ok('Chủ bỏ được khóa cổng AI', r[0] == 200 and 'openai' not in dang(), r)


kiem.dich_vu = True
