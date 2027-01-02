"""Kiểm phần điều khiển quảng cáo Facebook: Facebook giả giữ trạng thái ngay trên máy này, dữ liệu bịa, thư mục tạm. Chạy: python -X utf8 -B du_an/msmile/kiem/kiem_fb_lenh.py"""
import base64
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, parse_qsl, urlsplit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kiem_msmile import DA, LOI, ok, so  # noqa: E402

if sys.argv[1:] != ['con']:  # chạy trong tiến trình riêng để đặt được thư mục dữ liệu tạm trước khi nạp CRM
    with tempfile.TemporaryDirectory(prefix='kiem-fb-', ignore_cleanup_errors=True) as tam:
        r = subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.abspath(__file__), 'con'], env={**os.environ, 'CRM_DU_AN': DA, 'CRM_DB': os.path.join(tam, 'thu.db')})
    sys.exit(r.returncode)

KHOA = 'EAA' + 'k' * 60
LOI_FB = {'cho_30': (400, 613, 4841018), 'bon_lan': (400, 613, 1487632), 'het_han': (400, 190, 0), 'quyen': (403, 200, 0), 'su_co': (500, 2, 0)}
TEN_CAP = {'camp': 'campaign', 'nhom': 'adset', 'bai': 'ad'}
_CHUNG = {'id', 'name', 'status', 'effective_status', 'account_id'}
CO_COT = {'camp': _CHUNG | {'daily_budget', 'lifetime_budget', 'objective', 'source_campaign_id'}, 'nhom': _CHUNG | {'daily_budget', 'lifetime_budget', 'end_time', 'start_time', 'campaign_id', 'promoted_object', 'source_adset_id', 'destination_type'},
          'bai': _CHUNG | {'adset_id', 'campaign_id', 'source_ad_id', 'creative{id', 'object_story_id', 'effective_object_story_id}'}}  # hỏi trường không có ở loại đó thì Facebook báo lỗi 100


# ---------- Facebook giả ----------
class Facebook:
    """Camp, nhóm, bài nằm trong bộ nhớ. pha: các luật làm hỏng, mỗi luật là hàm (cách gửi, đường dẫn, thân, số POST) -> kiểu hỏng hoặc None."""
    def __init__(self):
        self.khoa = threading.RLock()
        self.moi()

    def moi(self):
        with self.khoa:
            self.o, self.post, self.get, self.pha, self.so, self.quyen, self.la = {}, [], [], [], 9000, {'ads_read': 'granted', 'ads_management': 'granted'}, []
            self.anh = []  # ảnh mẫu đã bị tải
            self.kho_tinh = set()  # bài mà cách dựng mẫu nào cũng bị từ chối, chỉ còn sao chép được
            self.thu, self.trang, self.mau_cu = [], {'77777': ['ADVERTISE', 'ANALYZE']}, set()  # thu: lần chỉ kiểm; trang: Page khóa được giao; mau_cu: bài có mẫu Facebook không nhận nữa
        # Camp 10: CBO, 2 nhóm bật, 1 nhóm tắt; 20: ABO 3 nhóm bật, 1 tắt; 30: cùng tài khoản; 40: tài khoản khác; 50: tài khoản chưa mở
        self.camp('10', 'Camp CBO', 300000)
        self.nhom('11', '10'); self.nhom('12', '10'); self.nhom('13', '10', tt='PAUSED')
        for i, g, tt in (('111', '11', 1), ('112', '11', 1), ('113', '11', 0), ('121', '12', 1), ('131', '13', 1)):
            self.bai(i, g, 'ACTIVE' if tt else 'PAUSED')
        self.camp('20', 'Camp ABO')
        for g, ns, tt in (('21', 100000, 1), ('22', 70000, 1), ('23', 30000, 1), ('24', 50000, 0)):
            self.nhom(g, '20', ns, 'ACTIVE' if tt else 'PAUSED'); self.bai(g + '1', g)
        self.bai('212', '21')
        self.camp('30', 'Camp khác', 200000); self.nhom('31', '30'); self.bai('311', '31')
        self.camp('40', 'Camp TK 222', 200000, tk='222'); self.nhom('41', '40'); self.bai('411', '41')
        self.camp('50', 'Camp TK 333', 200000, tk='333'); self.nhom('51', '50'); self.bai('511', '51')
        self.camp('60', 'Camp đã xóa', 200000, tt='DELETED'); self.camp('61', 'Camp lưu trữ', 200000, tt='ARCHIVED')
        self.camp('70', 'Camp to', 5000000, tt='PAUSED'); self.nhom('71', '70'); self.bai('711', '71')
        self.camp('80', 'Camp trọn đời'); self.o['80']['lifetime_budget'] = 900000; self.nhom('81', '80'); self.bai('811', '81')

    def camp(self, i, ten, ns=0, tk='111', tt='ACTIVE'):
        self.o[i] = dict(cap='camp', id=i, name=ten, status=tt, account_id=tk, daily_budget=ns)

    def nhom(self, i, c, ns=0, tt='ACTIVE'):
        self.o[i] = dict(cap='nhom', id=i, name='Nhóm ' + i, status=tt, account_id=self.o[c]['account_id'], daily_budget=ns, campaign_id=c, promoted_object={'page_id': '77777'})

    def bai(self, i, g, tt='ACTIVE'):
        self.o[i] = dict(cap='bai', id=i, name='Bài ' + i, status=tt, account_id=self.o[g]['account_id'], adset_id=g, campaign_id=self.o[g]['campaign_id'], mau='7' + i, story='77777_' + i)

    def con(self, cap, **loc):
        return [v for v in list(self.o.values()) if v['cap'] == cap and v['status'] not in ('DELETED', 'ARCHIVED') and all(v.get(k) == x for k, x in loc.items())]

    def ma(self):
        self.so += 1
        return str(self.so)

    @staticmethod
    def loc(v, cot):
        d = {k: v[k] for k in cot.split(',') if v.get(k)}
        if 'effective_status' in cot:
            d['effective_status'] = v['status']
        if 'creative{' in cot:
            d = {k: x for k, x in d.items() if 'story' not in k} | dict(creative=dict(id=v['mau'], object_story_id=v['story'], effective_object_story_id=v['story']))
        return {k: str(x) if k.endswith('_budget') else x for k, x in d.items()} | {'id': v['id']}

    def sau(self, v, cot):
        """Trả cả cây con khi hỏi kiểu adsets.limit(n){...},ads.limit(n){...}."""
        d = self.loc(v, 'id,name,status,effective_status,account_id,campaign_id,adset_id,objective,daily_budget,lifetime_budget')
        for k, cap, khoa in (('adsets.', 'nhom', 'campaign_id'), ('ads.', 'bai', 'campaign_id')):
            if k in cot:
                d[k[:-1]] = {'data': [self.sau(c, 'creative' if cap == 'bai' else '') for c in self.con(cap, **{khoa: v['id']})]}
        if 'creative' in cot and v['cap'] == 'bai':
            d['creative'] = dict(id=v['mau'], title='Tiêu đề ' + v['id'], body='Chữ mẫu ' + v['id'], object_type='VIDEO', call_to_action_type='MESSAGE_PAGE', effective_object_story_id=v['story'], thumbnail_url=f'{fb.goc()}/anh/{v["id"]}.jpg')
        return d

    def tra_get(self, p, q):
        if p == '/me/permissions':
            return {'data': [dict(permission=k, status=v) for k, v in self.quyen.items()]}
        if p == '/me/accounts':
            return {'data': [dict(id=k, name='Page ' + k, tasks=v) for k, v in self.trang.items()]}
        if p == '/me':
            return dict(id='1', name='Máy CRM')
        if p == '/77777':
            return dict(id='77777', name='Page 77777')
        cot = q.get('fields', 'id')
        if p == '/' and 'ids' in q:  # hỏi nhiều ID một lần: một ID hỏng là hỏng cả câu, như Facebook thật
            ids = q['ids'].split(',')
            if any(i not in self.o for i in ids):
                return 'Some of the aliases you requested do not exist'
            return {i: self.sau(self.o[i], cot) for i in ids}
        m = p.strip('/').split('/')
        if len(m) == 1 and m[0] in self.o and 'adsets.' in cot:
            return self.sau(self.o[m[0]], cot)
        if len(m) == 1 and m[0] in self.o:
            return self.loc(self.o[m[0]], cot) if set(cot.split(',')) <= CO_COT[self.o[m[0]]['cap']] else 'Tried accessing nonexisting field'
        if len(m) == 2 and m[1] in ('adsets', 'ads', 'campaigns'):
            cap = {'adsets': 'nhom', 'ads': 'bai', 'campaigns': 'camp'}[m[1]]
            if not set(cot.split(',')) <= CO_COT[cap]:
                return 'Tried accessing nonexisting field'
            khoa = 'account_id' if m[0].startswith('act_') else TEN_CAP[self.o[m[0]]['cap']] + '_id'
            ds, dau = [self.loc(v, cot) for v in self.con(cap, **{khoa: m[0].replace('act_', '')})], int(q.get('after') or 0)
            return {'data': ds[dau:dau + 3], 'paging': dict(cursors=dict(after=str(dau + 3)), **({'next': 'http://x/?access_token=lo'} if len(ds) > dau + 3 else {}))}
        return None

    def tra_post(self, p, d):
        """Làm thật trong bộ nhớ. Trả (nội dung) hoặc chuỗi lỗi."""
        m = p.strip('/').split('/')
        if p.startswith('/act_'):
            g, c = self.o[d['adset_id']], json.loads(d['creative'])
            if not self.trang.get('77777'):
                return dict(code=100, error_subcode=1885557, error_user_title="Post not owned by ad's Page", error_user_msg="Post 1 isn't owned by the Page of your ad.")
            goc = next((v for v in self.o.values() if v['cap'] == 'bai' and (v.get('mau') == c.get('creative_id') or v.get('story') == c.get('object_story_id'))), None)
            if goc and goc['id'] in self.mau_cu and 'creative_id' in c:
                return dict(code=100, error_subcode=3858504, message='standard enhancements deprecated')
            if (goc and goc['id'] in self.kho_tinh) or (g.get('destination_type') == 'MESSENGER' and 'object_story_id' in c and c.get('call_to_action') != {'type': 'MESSAGE_PAGE', 'value': {'app_destination': 'MESSENGER'}}):
                return dict(code=100, error_subcode=1487891, error_user_title='Invalid creative for objective', error_user_msg="The ad's creative is incompatible with the objective of the campaign that the ad belongs to.")
            if 'execution_options' in d:
                return {'success': True}
            i = self.ma()
            self.o[i] = dict(cap='bai', id=i, name=d['name'], status=d['status'], account_id=g['account_id'], adset_id=g['id'], campaign_id=g['campaign_id'], mau=(goc or {}).get('mau', '7' + i), story=(goc or {}).get('story') or c['object_story_id'],
                             **({'source_ad_id': goc['id'], 'bang': next(iter(c))} if goc else {}))
            return {'id': i}
        v = self.o.get(m[0])
        if not v or v['status'] in ('DELETED', 'ARCHIVED'):
            return 'Không có đối tượng'
        if len(m) == 1:
            if 'daily_budget' in d and not v.get('daily_budget'):
                return 'Ngân sách không nằm ở cấp này'
            v.update({k: int(x) if k == 'daily_budget' else x for k, x in d.items()})
            return {'success': True}
        ten, n = json.loads(d['rename_options']), v['name']
        moi = {k: x for k, x in v.items() if not k.startswith('source_')} | dict(id=self.ma(), status=d['status_option'], name=n if ten['rename_strategy'] == 'NO_RENAME' else n + ten['rename_suffix'])
        moi[f"source_{TEN_CAP[v['cap']]}_id"] = v['id']
        if v['cap'] == 'camp' and d.get('deep_copy') != 'false':
            return 'Bài kiểm không cho chép cả cây'
        cha = self.o.get(d.get({'nhom': 'campaign_id', 'bai': 'adset_id'}.get(v['cap'])) or '')
        if v['cap'] != 'camp':
            if not cha or cha['account_id'] != v['account_id']:
                return 'Khác tài khoản quảng cáo'
            moi.update({'campaign_id': cha['id']} if v['cap'] == 'nhom' else {'adset_id': cha['id'], 'campaign_id': cha['campaign_id']})
        if d.get('start_time'):
            moi['start_time'] = d['start_time']
        self.o[moi['id']] = moi
        return {f"copied_{TEN_CAP[v['cap']]}_id": moi['id']}

    def nhan(self, cach, p, d):
        """(mã HTTP, nội dung) hoặc None là cắt kết nối."""
        with self.khoa:
            thu = 'execution_options' in d  # chỉ kiểm thì không tính là lệnh
            (self.thu if thu else self.post if cach == 'POST' else self.get).append((p, d))
            hong = next((k for f in self.pha if (k := f('THU' if thu else cach, p, d, len(self.post)))), None)
            loi = lambda c: (LOI_FB[c][0], {'error': dict(code=LOI_FB[c][1], error_subcode=LOI_FB[c][2], message='Hỏng ' + KHOA)})  # noqa: E731
            if hong in LOI_FB:
                return loi(hong)
            if hong == 'lam_ngo':
                return 200, {'success': True}
            kq = self.tra_post(p, d) if cach == 'POST' else self.tra_get(p, d)
            if hong == 'sau':
                return loi('su_co')
            if hong == 'cat':
                return None
            if hong == 'thieu_ma':
                return 200, {'success': True}
            if isinstance(kq, dict) and 'code' in kq:
                return 400, {'error': kq}
            if not isinstance(kq, dict):
                return 400, {'error': dict(code=100, message=str(kq or 'Không có') + ' ' + KHOA)}
            return 200, kq


F = Facebook()
ANH = base64.b64decode('/9j/4AAQSkZJRgABAQEASABIAAD/2wBDAP//////////////////////////////////////////////////////////////////////////////////////wgALCAABAAEBAREA/8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQABPxA=')


class Gia(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def tra(self, cach, d):
        u = urlsplit(self.path)
        if self.headers.get('Authorization') != 'Bearer ' + KHOA or KHOA in self.path or 'access_token' in json.dumps(d):
            F.la.append(self.path)
        kq = F.nhan(cach, u.path, {k: v[0] for k, v in parse_qs(u.query).items()} if cach == 'GET' else d)
        if kq is None:
            self.close_connection = True
            return self.connection.close()
        b = json.dumps(kq[1]).encode()
        self.send_response(kq[0]); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        if self.path.startswith('/anh/'):
            F.anh.append(self.path)
            b = ANH
            self.send_response(200); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
            return
        self.tra('GET', {})

    def do_POST(self):
        self.tra('POST', dict(parse_qsl(self.rfile.read(int(self.headers['Content-Length'])).decode(), keep_blank_values=True)))


sv = ThreadingHTTPServer(('127.0.0.1', 0), Gia)
threading.Thread(target=sv.serve_forever, daemon=True).start()
os.environ['FACEBOOK_GOC'] = f'http://127.0.0.1:{sv.server_port}'
sys.path.insert(0, LOI)
from crm import core, du_an  # noqa: E402
du_an.nap_api()
from crm.nguon import cau_hinh, facebook as fb, ghi_cau_hinh, luu_khoa  # noqa: E402
from da import ads_that, fb_lenh as L  # noqa: E402
assert fb.goc().startswith('http://127.0.0.1:') and 'kiem-fb-' in core.DB_PATH

CHU, QL, CAMP, XEM = ({'cd_tien', 'cd_du_lieu', 'ms_camp', 'ghi'}, 1), ({'cd_du_lieu', 'ms_camp', 'ghi'}, 1), ({'ms_camp', 'ghi'}, 2), ({'ghi'}, 3)
db = core.db()
db.execute('PRAGMA synchronous=OFF')
for i in (1, 2, 3):
    db.execute("INSERT OR IGNORE INTO users(id,name,username,role,active) VALUES(?,?,?,'sale',1)", (i, f'Thử {i}', f'thu{i}'))
db.commit()
NGAY = core.hom_nay()


def api(cach, duong, d=None, ai=QL):
    """Gọi như loi/server.py: kiểm quyền; POST giữ khóa ghi, có lỗi thì trả lại dữ liệu; GET dùng kết nối chỉ đọc. Trả (mã, kết quả hoặc lời báo)."""
    fn, can, _ = core.ROUTES[(cach, '/api/fb/' + duong)]
    us = dict(id=ai[1], quyen=ai[0], role='sale')
    try:
        if can and not core.quyen.co(us, *can):
            raise core.Loi('Chưa được mở chức năng này', 403)
        if cach == 'GET':
            with core.doc() as c:
                return 200, json.loads(json.dumps(fn(core.Ctx(c, us, {}, d or {}, b'', ''))))
        with core.LOCK:
            c = core.db()
            try:
                kq = fn(core.Ctx(c, us, dict(d or {}), {}, b'', ''))
                c.commit()
                return 200, json.loads(json.dumps(kq))
            except BaseException:
                c.rollback()
                raise
    except core.Loi as e:
        return e.code, e.msg
    except Exception as e:
        return 500, repr(e)


dem = [0]


def ma():
    dem[0] += 1
    return f'lenh-{dem[0]:06d}'


def q(s, *a):
    with core.LOCK:
        return [tuple(r) for r in core.db().execute(s, a)]


def ghi(s, *a):
    with core.LOCK:
        core.db().execute(s, a); core.db().commit()


def dat(tk=('111', '222'), **k):
    with core.LOCK:
        ghi_cau_hinh(core.db(), 'ads_that', dict(nguon='fb', tk=[dict(id='111', ten='TK1 MSmile'), dict(id='222', ten='TK2 MSmile'), dict(id='333', ten='TK3 MSmile')]))
        ghi_cau_hinh(core.db(), 'fb_lenh', dict(bat=True, tk=list(tk), tran=1000000, ai='quan_ly') | k); core.db().commit()


def lam_moi():
    """Facebook giả và số của CRM về ban đầu."""
    F.moi()
    with core.LOCK:
        c = core.db()
        for b in ('fb_lenh', 'fb_camp', 'fb_nhom', 'fb_qc', 'fb_qc_ngay', 'camp_lenh', 'camp_ke_hoach', 'nhat_ky'):
            c.execute('DELETE FROM ' + b)
        for v in F.o.values():
            if v['cap'] == 'camp':
                c.execute('INSERT INTO fb_camp(id,ten,tk,tk_id,bat,ngan_sach,ma,page) VALUES(?,?,?,?,?,?,?,?)', (v['id'], v['name'], f"TK{v['account_id'][0]}", v['account_id'], int(v['status'] == 'ACTIVE'), v['daily_budget'], 'BD577', 'Page 2'))
            elif v['cap'] == 'nhom':
                c.execute('INSERT INTO fb_nhom(id,ten,camp_id,bat,ngan_sach) VALUES(?,?,?,?,?)', (v['id'], v['name'], v['campaign_id'], int(v['status'] == 'ACTIVE'), v['daily_budget']))
            elif v['cap'] == 'bai':
                c.execute('INSERT INTO fb_qc(id,ten,nhom_id,camp_id) VALUES(?,?,?,?)', (v['id'], v['name'], v['adset_id'], v['campaign_id']))
                c.execute('INSERT INTO fb_qc_ngay(ngay,qc_id,nhom_id,camp_id,chi) VALUES(?,?,?,?,50000)', (core.cong_ngay(NGAY, -1), v['id'], v['adset_id'], v['campaign_id']))
        c.commit()
    dat()


def cho(han=15):
    het = time.time() + han
    while L._dang and time.time() < het:
        time.sleep(.003)
    assert not L._dang, 'việc nền không dừng'


def lenh(cap, id_, viec, ai=QL, **k):
    return api('POST', 'lenh', dict(cap=cap, id=id_, viec=viec, ma=k.pop('ma', None) or ma(), **k), ai)


def nhan_ban(id_, ten='Camp mới', ai=QL, **k):
    r = api('POST', 'nhan_ban', dict(id=id_, ten=ten, ma=k.pop('ma', None) or ma(), **k), ai)
    cho()
    return r


def viec(lid):
    return next(r for r in api('GET', 'trang_thai')[1]['ds'] if r['id'] == lid)


GOC_ID = set(F.o)


def moi(cap):
    return [v for v in F.o.values() if v['id'] not in GOC_ID and v['cap'] == cap]


def cay(c):
    """{nhóm gốc: [bài gốc]} của một camp trên Facebook giả."""
    return {g.get('source_adset_id'): sorted(a.get('source_ad_id') or 'mới' for a in F.con('bai', adset_id=g['id'])) for g in F.con('nhom', campaign_id=c)}


# ---------- Mở, khóa, quyền ----------
luu_khoa(fb.NGUON, KHOA)
lam_moi()
with core.LOCK:
    ghi_cau_hinh(db, 'fb_lenh', {}); db.commit()
ok('mặc định khóa', lenh('camp', '10', 'tat')[0] == 409 and api('GET', 'cay', dict(id='10'))[0] == 409 and nhan_ban('10', ngan_sach=300000)[0] == 409 and not F.post and not F.get)
s, d = api('GET', 'trang_thai', ai=CAMP)
ok('trang_thai đủ trường, không hỏi mạng', s == 200 and set(d) == {'bat', 'duoc', 'mo', 'mo_tien', 'co_khoa', 'ai', 'tran', 'it_nhat', 'tk', 'ds', 'dang'} and not d['bat'] and not d['duoc'] and not d['mo'] and not F.get, d)
CD = dict(bat=1, tk=['111', '222'], tran=1000000, ai='quan_ly')
s, d = api('POST', 'cai_dat', CD)
ok('quản lý chưa được Chủ cấp quyền thì không mở, không đổi trần được', s == 403 and 'Chủ hệ thống' in d and not L._ch(db)['bat'] and not F.get, d)
F.quyen['ads_management'] = 'declined'
s, d = api('POST', 'cai_dat', CD, CHU)
ok('khóa thiếu ads_management không mở được', s == 400 and 'ads_management' in d and not L._ch(db)['bat'], d)
F.quyen.pop('ads_management'); ok('khóa không có dòng ads_management cũng không mở được', api('POST', 'cai_dat', CD, CHU)[0] == 400)
F.pha = [lambda c, p, *a: 'het_han' if 'permissions' in p else None]; ok('khóa hết hạn không mở được', api('POST', 'cai_dat', CD, CHU)[0] == 400 and not L._ch(db)['bat'])
F.moi()
ok('không phải quản lý thì không mở được', api('POST', 'cai_dat', CD, CAMP)[0] == 403)
ok('tài khoản lạ, chưa chọn, sai người bấm, sai trần đều bị từ chối', [api('POST', 'cai_dat', {**CD, **k}, CHU)[0] for k in (dict(tk=['999']), dict(tk=[]), dict(tk='111'), dict(ai='ai cũng được'), dict(tran=10), dict(tran=10**9))] == [400] * 6 and not L._ch(db)['bat'])
ok('mở được', api('POST', 'cai_dat', CD, CHU) == (200, dict(ok=True, chac=True)) and L._ch(db)['bat'])
ok('quản lý vẫn khóa lại được để dừng tiêu tiền', api('POST', 'cai_dat', dict(bat=0))[0] == 200 and not L._ch(db)['bat'])
for ai in ('quan_ly', 'camp'):
    lam_moi(); dat(ai=ai)
    kq = [f(XEM)[0] for f in (lambda a: lenh('camp', '10', 'tat', a), lambda a: nhan_ban('10', ai=a, ngan_sach=300000), lambda a: api('POST', 'hoan_tac', dict(id=1, ma=ma()), a), lambda a: api('POST', 'tiep', dict(id=1), a),
                              lambda a: api('POST', 'len', dict(ids=[1], ma=ma()), a), lambda a: api('GET', 'cay', dict(id='10'), a), lambda a: api('GET', 'trang_thai', None, a), lambda a: api('POST', 'cai_dat', CD, a))]
    ok(f'người không có quyền không làm được gì (ai={ai})', kq == [403] * 8 and not F.post and not F.get, kq)
    s = lenh('camp', '10', 'tat', CAMP)[0]
    ok(f'người lên camp (ai={ai})', s == (200 if ai == 'camp' else 403) and len(F.post) == (ai == 'camp'), s)
lam_moi()
for cap, i in (('camp', '50'), ('nhom', '51'), ('bai', '511')):
    ok(f'{cap} của tài khoản chưa mở bị từ chối dù gửi thẳng ID', lenh(cap, i, 'tat')[0] == 400 and nhan_ban(i, cap=cap, ngan_sach=300000)[0] == 400 and not F.post)
ok('cây của tài khoản chưa mở cũng bị từ chối', api('GET', 'cay', dict(id='50'))[0] == 400)
ok('đã xóa, lưu trữ bị từ chối', [lenh('camp', i, 'bat')[0] for i in ('60', '61')] == [400] * 2 and nhan_ban('60', ngan_sach=300000)[0] == 400 and not F.post)
ok('ID, mã lệnh, việc sai bị từ chối', [lenh('camp', i, 'tat')[0] for i in ('10/copies', '../10', '', '１０')] + [lenh('camp', '10', v)[0] for v in ('xoa', None, 'DELETED')] + [lenh('bai', '111', 'ngan_sach', ngan_sach=50000)[0], lenh('la', '10', 'tat')[0], api('POST', 'lenh', dict(cap='camp', id='10', viec='tat'))[0]] == [400] * 10 and not F.post)
with core.LOCK:
    ghi_cau_hinh(db, 'ads_that', dict(tk=[dict(id='222', ten='TK2')])); db.commit()
ok('tài khoản đã bỏ khỏi CRM thì hết ra lệnh được', lenh('camp', '10', 'tat')[0] == 400 and not F.post)

# ---------- Bật, tắt, ngân sách ----------
lam_moi()
m1 = ma()
s, d = lenh('camp', '10', 'tat', ma=m1, thay=dict(bat=True), danh_dau=dict(camp='Camp CBO', tk='TK1', hanh_dong='tat'))
ok('tắt camp', s == 200 and F.o['10']['status'] == 'PAUSED' and F.post == [('/10', {'status': 'PAUSED'})], (s, d))
ok('tắt camp ghi đủ: sổ lệnh, nhật ký, số CRM, Đã làm', q('SELECT loai,cap,doi_tuong,tt,loi,user_id FROM fb_lenh') == [('tat', 'camp', '10', 'xong', '', 1)] and q("SELECT COUNT(*) FROM nhat_ky WHERE viec='Lệnh Facebook'") == [(1,)]
   and q("SELECT bat FROM fb_camp WHERE id='10'") == [(0,)] and q('SELECT camp,tk,hanh_dong,da_lam FROM camp_lenh') == [('Camp CBO', 'TK1', 'tat', 1)])
F.o['10']['status'] = 'ACTIVE'
ok('gửi lại cùng mã lệnh thì không chạy nữa', lenh('camp', '10', 'tat', ma=m1)[0] == 409 and len(F.post) == 1)
lam_moi(); m1, kq = ma(), []
ds = [threading.Thread(target=lambda: kq.append(lenh('camp', '10', 'tat', ma=m1)[0])) for _ in range(5)]
[t.start() for t in ds]; [t.join() for t in ds]
ok('bấm đúp cùng lúc chỉ một POST', sorted(kq) == [200] + [409] * 4 and len(F.post) == 1, (kq, F.post))
lam_moi(); kq = []
ds = [threading.Thread(target=lambda n=n: kq.append(lenh('camp', '10', 'ngan_sach', ngan_sach=n)[0])) for n in (400000, 500000)]
[t.start() for t in ds]; [t.join() for t in ds]
ok('hai người cùng đổi một camp: số cuối khớp với CRM', 200 in kq and 500 not in kq and q("SELECT ngan_sach FROM fb_camp WHERE id='10'") == [(F.o['10']['daily_budget'],)], kq)
lam_moi()
ok('bật nhóm, tắt bài', lenh('nhom', '13', 'bat')[0] == 200 and lenh('bai', '111', 'tat')[0] == 200 and F.o['13']['status'] == 'ACTIVE' and F.o['111']['status'] == 'PAUSED' and q("SELECT bat FROM fb_nhom WHERE id='13'") == [(1,)])
n = len(F.post)
ok('đang bật rồi thì báo, không gửi', lenh('camp', '10', 'bat')[0] == 409 and len(F.post) == n)
ok('khác số đang thấy thì dừng 409, không gửi', [lenh('camp', '10', 'ngan_sach', ngan_sach=400000, thay=t)[0] for t in (dict(ngan_sach=200000), dict(ngan_sach=300000, bat=False))] + [lenh('camp', '20', 'ngan_sach', ngan_sach=400000, thay=dict(ngan_sach=250000))[0], lenh('nhom', '21', 'ngan_sach', ngan_sach=400000, thay=dict(ngan_sach=1))[0],
   lenh('camp', '70', 'bat', thay=dict(ngan_sach=200000))[0]] == [409] * 5 and len(F.post) == n)
ok('vượt trần, quá thấp, số lạ, đúng số cũ: không gửi', [lenh('camp', '10', 'ngan_sach', ngan_sach=v)[0] for v in (1000001, 3000000, 19999, 0, -5, '4e5', 'abc', None, 300000)] == [400] * 9 and len(F.post) == n)
ok('camp vượt trần không bật được', lenh('camp', '70', 'bat')[0] == 400 and len(F.post) == n)
ok('ngân sách trọn đời không đổi được', lenh('camp', '80', 'ngan_sach', ngan_sach=300000)[0] == 400 and len(F.post) == n)
ok('nhóm trong camp CBO không đổi ngân sách riêng được', lenh('nhom', '11', 'ngan_sach', ngan_sach=300000)[0] == 400 and len(F.post) == n)
s, d = lenh('camp', '10', 'ngan_sach', ngan_sach='450000', thay=dict(bat=True, ngan_sach=300000))
ok('đổi ngân sách CBO', s == 200 and F.o['10']['daily_budget'] == 450000 and F.post[n:] == [('/10', {'daily_budget': '450000'})] and q("SELECT ngan_sach FROM fb_camp WHERE id='10'") == [(450000,)], (s, d))
ok('đổi ngân sách nhóm', lenh('nhom', '21', 'ngan_sach', ngan_sach=120000)[0] == 200 and F.o['21']['daily_budget'] == 120000 and q("SELECT ngan_sach FROM fb_nhom WHERE id='21'") == [(120000,)])
ok('một nhóm làm cả camp ABO vượt trần thì chặn', lenh('nhom', '21', 'ngan_sach', ngan_sach=950000)[0] == 400 and F.o['21']['daily_budget'] == 120000)
F.o['24']['daily_budget'] = 900000
ok('bật nhóm làm camp ABO vượt trần thì chặn', lenh('nhom', '24', 'bat')[0] == 400 and F.o['24']['status'] == 'PAUSED')
abo = lambda: [F.o[i]['daily_budget'] for i in ('21', '22', '23', '24')]  # noqa: E731
for so_moi in (60000, 61000, 65000, 69500, 100000, 100500, 199999, 333000, 777000, 1000000):
    lam_moi()
    s, d = lenh('camp', '20', 'ngan_sach', ngan_sach=so_moi, thay=dict(ngan_sach=200000)); v = abo()
    ok(f'ABO chia {so_moi}', s == 200 and sum(v[:3]) == so_moi and min(v[:3]) >= 20000 and v[3] == 50000 and sum(x % 1000 != 0 for x in v) <= (so_moi % 1000 != 0) and v[0] == max(v[:3])
       and q("SELECT ngan_sach FROM fb_nhom WHERE camp_id='20' ORDER BY id") == [(x,) for x in v], (s, d, v))
lam_moi()
ok('ABO chia không đủ mức thấp nhất thì không gửi', lenh('camp', '20', 'ngan_sach', ngan_sach=59000)[0] == 400 and not F.post)

# Facebook trục trặc
for kieu, ma_ in (('cho_30', 502), ('bon_lan', 400), ('het_han', 400), ('quyen', 400)):
    lam_moi(); F.pha = [lambda c, *a, k=kieu: k if c == 'POST' else None]
    s, d = lenh('camp', '10', 'tat', danh_dau=dict(camp='Camp CBO', tk='TK1', hanh_dong='tat'))
    ok(f'lỗi {kieu}: báo đúng, một POST, còn dòng ghi, không đánh dấu Đã làm', s == ma_ and len(F.post) == 1 and q('SELECT tt,loi FROM fb_lenh') == [('hong', d)] and not q('SELECT 1 FROM camp_lenh') and q("SELECT bat FROM fb_camp WHERE id='10'") == [(1,)] and q("SELECT COUNT(*) FROM nhat_ky WHERE viec='Lệnh Facebook chưa được'") == [(1,)], (s, d))
for kieu in ('sau', 'cat'):
    lam_moi(); F.pha = [lambda c, p, d, n, k=kieu: k if c == 'POST' and n == 1 else None]
    ok(f'hỏng sau khi đã làm ({kieu}): đọc lại thấy xong, không gửi lần hai', lenh('camp', '10', 'tat')[0] == 200 and len(F.post) == 1, F.post)
lam_moi(); F.pha = [lambda c, p, d, n: 'su_co' if c == 'POST' and n == 1 else None]
ok('hỏng trước khi làm: đọc lại thấy chưa, gửi thêm một lần', lenh('camp', '10', 'tat')[0] == 200 and len(F.post) == 2 and F.o['10']['status'] == 'PAUSED')
lam_moi(); F.pha = [lambda c, *a: 'lam_ngo' if c == 'POST' else None]
s, d = lenh('camp', '10', 'tat'); ok('Facebook nhận mà không đổi: báo hỏng, không gửi dồn', s == 502 and len(F.post) == 1 and q('SELECT tt FROM fb_lenh') == [('hong',)] and q("SELECT bat FROM fb_camp WHERE id='10'") == [(1,)], (s, d))
lam_moi(); F.pha = [lambda c, *a: 'su_co' if c == 'GET' and F.post else None]
s, d = lenh('camp', '10', 'tat'); ok('gửi được mà không đọc lại được: nói rõ là chưa chắc', s == 502 and 'chưa đọc lại được' in d, (s, d))
for n in (2, 3):
    lam_moi(); F.pha = [lambda c, p, d, k, n=n: 'quyen' if c == 'POST' and k >= n else None]
    s, d = lenh('camp', '20', 'ngan_sach', ngan_sach=400000)
    ok(f'ABO hỏng ở nhóm thứ {n}: báo đúng số nhóm, dòng ghi còn, số CRM khớp Facebook', s == 400 and f'{n - 1}/3 nhóm' in d and q('SELECT tt,loi FROM fb_lenh') == [('hong', d)] and q("SELECT ngan_sach FROM fb_nhom WHERE camp_id='20' ORDER BY id") == [(v,) for v in abo()] and abo() != [100000, 70000, 30000, 50000], (s, d, abo()))

# ---------- Hoàn tác ----------
ht = lambda i, **k: api('POST', 'hoan_tac', dict(id=i, ma=ma()) | k)  # noqa: E731
lam_moi(); i = lenh('camp', '10', 'tat')[1]['id']
ok('lệnh vừa xong hoàn tác được', viec(i)['lai'] and not viec(i)['tiep'])
s, d = ht(i); ok('hoàn tác tắt', s == 200 and F.o['10']['status'] == 'ACTIVE' and q('SELECT loai,hoan_tac FROM fb_lenh WHERE id=?', i) == [('tat', d['id'])] and q("SELECT bat FROM fb_camp WHERE id='10'") == [(1,)] and not viec(i)['lai'], (s, d))
lam_moi(); i = lenh('camp', '10', 'tat', danh_dau=dict(camp='Camp CBO', tk='TK1', hanh_dong='tat'))[1]['id']; dl = [q('SELECT da_lam FROM camp_lenh'), ht(i)[0], q('SELECT da_lam FROM camp_lenh')]
ok('hoàn tác thì bỏ luôn dấu Đã làm', dl == [[(1,)], 200, [(0,)]], dl)
F.o['10'].update(status='PAUSED', daily_budget=0, lifetime_budget=9000000); n = len(F.post)
ok('camp ngân sách trọn đời thì không bật từ CRM', lenh('camp', '10', 'bat')[0] == 400 and len(F.post) == n)
lam_moi(); i = lenh('camp', '10', 'tat')[1]['id']; ht(i)
n = len(F.post); ok('không hoàn tác hai lần', ht(i)[0] == 409 and len(F.post) == n)
i = lenh('camp', '20', 'ngan_sach', ngan_sach=400000)[1]['id']; giua = abo()
ok('hoàn tác ngân sách ABO về đúng từng nhóm', ht(i)[0] == 200 and abo() == [100000, 70000, 30000, 50000] != giua, abo())
i = lenh('camp', '10', 'ngan_sach', ngan_sach=400000)[1]['id']; F.o['10']['daily_budget'] = 500000; n = len(F.post)
ok('đã có người đổi tiếp thì không trả lại', ht(i)[0] == 409 and len(F.post) == n)
F.o['10']['daily_budget'] = 400000; ghi('UPDATE fb_lenh SET luc=? WHERE id=?', ads_that._sau(-86500), i)
ok('quá 24 giờ thì thôi', ht(i)[0] == 409 and len(F.post) == n and not viec(i)['lai'])
lam_moi(); i, kq = lenh('camp', '10', 'tat')[1]['id'], []
ds = [threading.Thread(target=lambda: kq.append(ht(i)[0])) for _ in range(4)]
[t.start() for t in ds]; [t.join() for t in ds]
ok('bốn người hoàn tác cùng lúc chỉ chạy một', sorted(kq) == [200, 409, 409, 409] and len(F.post) == 2, (kq, F.post))
lam_moi(); i = lenh('camp', '20', 'ngan_sach', ngan_sach=400000)[1]['id']; F.pha = [lambda c, p, d, n: 'quyen' if c == 'POST' and n == 5 else None]
kq = [ht(i)[0], viec(i)['lai'], ht(i)[0]]; ok('hoàn tác đứt giữa chừng thì bấm lại làm nốt', kq == [400, True, 200] and abo()[:3] == [100000, 70000, 30000], (kq, abo()))
lam_moi(); i = lenh('camp', '10', 'tat')[1]['id']; F.o['10']['daily_budget'] = 4000000; n = len(F.post)
ok('hoàn tác không bật lại camp đã bị đặt vượt trần', ht(i)[0] == 400 and len(F.post) == n)

# ---------- Nhân bản ----------
MAI = core.cong_ngay(NGAY, 1)


def du_camp(ten, tong, abo_, cay_, bat, dau=None, them=0):
    """Đúng một camp mới, đúng cây, đúng tiền, không có gì thừa ngoài nó. Trả '' hoặc lời mô tả chỗ sai."""
    c = moi('camp')
    if len(c) != 1:
        return f'{len(c)} camp mới'
    c = c[0]
    g = F.con('nhom', campaign_id=c['id'])
    sai = dict(ten=c['name'] != ten, bat=c['status'] != ('ACTIVE' if bat else 'PAUSED'), cay=cay(c['id']) != cay_, thua=len(moi('nhom')) != len(cay_) or len(moi('bai')) != sum(map(len, cay_.values())), nhom_tat=any(x['status'] != 'ACTIVE' for x in g + F.con('bai', campaign_id=c['id'])),
               tien=(sum(x['daily_budget'] for x in g) if abo_ else c['daily_budget']) != tong or bool(abo_ and min(x['daily_budget'] for x in g) < 20000), dau=any(x.get('start_time') != dau for x in g))
    return ' '.join(k for k, v in sai.items() if v) and json.dumps([sai, cay(c['id']), c], ensure_ascii=False)


def bat_cuoi():
    """Camp mới chỉ được bật ở đúng lệnh cuối cùng."""
    ids = {v['id'] for v in moi('camp')}
    vi_tri = [i for i, (p, d) in enumerate(F.post) if d.get('status') == 'ACTIVE' and p.strip('/') in ids]
    return vi_tri == [len(F.post) - 1]


CBO, ABO = {'11': ['111', '112'], '12': ['121']}, {'21': ['211', '212'], '22': ['221'], '23': ['231']}
for ten, goc, tong, cay_, abo_ in (('CBO', '10', 350000, CBO, False), ('ABO', '20', 301000, ABO, True)):
    for chay in ('tat', 'ngay', 'hen'):
        lam_moi(); m1 = ma()
        s, d = nhan_ban(goc, f'Bản {ten} mới', ngan_sach=tong, chay=chay, ngay=MAI, ma=m1); v = viec(d['id']) if s == 200 else d
        sai = du_camp(f'Bản {ten} mới', tong, abo_, cay_, chay != 'tat', MAI + 'T00:00:00+0700' if chay == 'hen' else None)
        ok(f'nhân bản {ten}, chạy={chay}', s == 200 and v['tt'] == 'xong' and v['xong_buoc'] == v['tong_buoc'] and not v['lai'] and not v['tiep'] and not sai and F.post[0][1]['status_option'] == 'PAUSED' and (bat_cuoi() if chay != 'tat' else all(x[1].get('status') != 'ACTIVE' for x in F.post if not x[0].endswith('/ads'))), (s, v, sai))
        c = moi('camp')[0]
        ok(f'nhân bản {ten}, chạy={chay}: số CRM có camp, nhóm mới', q('SELECT ten,tk,tk_id,bat,ngan_sach FROM fb_camp WHERE id=?', c['id']) == [(c['name'], 'TK1', '111', int(chay != 'tat'), 0 if abo_ else tong)] and q('SELECT COUNT(*),SUM(ngan_sach) FROM fb_nhom WHERE camp_id=?', c['id']) == [(len(cay_), tong if abo_ else 0)])
        n = len(F.post); ok('gửi lại cùng mã thì không nhân bản nữa', nhan_ban(goc, ngan_sach=tong, ma=m1)[0] == 409 and len(F.post) == n)
        ok('camp gốc còn nguyên', F.o[goc]['name'] in ('Camp CBO', 'Camp ABO') and F.o[goc]['status'] == 'ACTIVE' and abo() == [100000, 70000, 30000, 50000])
lam_moi(); m1, kq = ma(), []
ds = [threading.Thread(target=lambda: kq.append(api('POST', 'nhan_ban', dict(id='10', ten='Đúp', ngan_sach=300000, ma=m1))[0])) for _ in range(4)]
[t.start() for t in ds]; [t.join() for t in ds]; cho()
ok('bấm đúp nhân bản cùng lúc chỉ ra một camp', sorted(kq) == [200, 409, 409, 409] and len(moi('camp')) == 1, kq)
lam_moi(); s, d = nhan_ban('10', 'Chọn bài', ngan_sach=300000, bai=['112', '113', '311', '311'])
ok('chỉ chép bài đã chọn, bài ở camp khác cùng tài khoản được', s == 200 and not du_camp('Chọn bài', 300000, False, {'11': ['112', '113', '311']}, False) and viec(d['id'])['xong_buoc'] == viec(d['id'])['tong_buoc'], (d, du_camp('Chọn bài', 300000, False, {'11': ['112', '113', '311']}, False)))
lam_moi(); ok('bài khác tài khoản, chưa mở, không có, bị chặn', [nhan_ban('10', ngan_sach=300000, bai=['111', i])[0] for i in ('411', '511', '99999', '11')] == [400] * 4 and not F.post)
ok('nhân bản sai: vượt trần, trọn đời, hẹn lạ, thiếu tên', [nhan_ban('10', ngan_sach=1000001)[0], nhan_ban('80', ngan_sach=300000)[0], *[nhan_ban('10', ngan_sach=300000, chay='hen', ngay=v)[0] for v in (NGAY, core.cong_ngay(NGAY, 15), '', 'mai')], nhan_ban('10', ngan_sach=300000, chay='la')[0], nhan_ban('10', '  ', ngan_sach=300000)[0], nhan_ban('10', ngan_sach=300000, bai=[str(i) for i in range(1, 32)])[0]] == [400] * 9 and not F.post, F.post)
ok('gửi nhầm loại ID bị từ chối', [lenh('camp', '11', 'tat')[0], lenh('bai', '10', 'tat')[0], lenh('nhom', '10', 'tat')[0], nhan_ban('21', cap='camp', ngan_sach=300000)[0]] == [400] * 4 and not F.post)
F.o['11']['end_time'] = '2030-01-01T00:00:00+0700'; ok('nhóm có ngày kết thúc thì không nhân bản', nhan_ban('10', ngan_sach=300000)[0] == 400 and not F.post)
F.o['11']['end_time'] = '1970-01-01T07:00:00+0700'; ok('mốc 1970 nghĩa là không có ngày kết thúc', nhan_ban('10', ngan_sach=300000)[0] == 200)
BV = {'77777_1234567': '77777_1234567', '1234567': '77777_1234567', 'https://www.facebook.com/msmile/posts/1234567': '77777_1234567', 'https://www.facebook.com/msmile/posts/ten-bai/1234567/?x=1': '77777_1234567', 'https://www.facebook.com/msmile/videos/1234567/': '77777_1234567',
      'https://www.facebook.com/reel/1234567': '77777_1234567', 'https://www.facebook.com/permalink.php?story_fbid=1234567&id=77777': '77777_1234567', 'https://m.facebook.com/story.php?story_fbid=1234567&id=77777&x=2': '77777_1234567'}
for v, dung in BV.items():
    lam_moi(); s, d = nhan_ban('10', 'Bài Page', ngan_sach=300000, chay='ngay', bai=[], bai_viet=v)
    mau = [x['story'] for x in F.o.values() if x['cap'] == 'bai' and x['id'] not in GOC_ID]
    ok(f'bài viết Page: {v}', s == 200 and mau == [dung] and not du_camp('Bài Page', 300000, False, {'11': ['mới']}, True) and bat_cuoi(), (s, d, mau, du_camp('Bài Page', 300000, False, {'11': ['mới']}, True)))
lam_moi(); ok('bài viết khác Page, không đọc được mã thì báo', [nhan_ban('10', ngan_sach=300000, bai_viet=v)[0] for v in ('88888_1234567', 'https://www.facebook.com/msmile/posts/pfbid0AbC', 'https://xau.example/1', 'https://www.facebook.com/permalink.php?story_fbid=1234567&id=88888')] == [400] * 4 and not F.post)
for cap, i, cha in (('nhom', '21', 'nhom'), ('nhom', '11', 'nhom'), ('bai', '111', 'bai')):
    for chay in ('tat', 'ngay'):
        lam_moi(); s, d = nhan_ban(i, 'Bản lẻ', cap=cap, ngan_sach=150000, chay=chay); x = moi(cap)
        ok(f'nhân bản {cap} {i}, chạy={chay}', s == 200 and viec(d['id'])['tt'] == 'xong' and viec(d['id'])['xong_buoc'] == viec(d['id'])['tong_buoc'] and len(x) == 1 and x[0]['name'] == 'Bản lẻ' and x[0]['campaign_id'] == F.o[i]['campaign_id'] and x[0]['status'] == ('PAUSED' if chay == 'tat' else 'ACTIVE') and not moi('camp')
           and (cap == 'bai' or (x[0]['daily_budget'] == (150000 if i == '21' else 0) and len(moi('bai')) == 2 and q('SELECT bat,ngan_sach FROM fb_nhom WHERE id=?', x[0]['id']) == [(int(chay == 'ngay'), x[0]['daily_budget'])])), (s, d, x))
lam_moi(); ok('thêm nhóm làm camp ABO vượt trần thì chặn; bài không hẹn giờ được', nhan_ban('21', cap='nhom', ngan_sach=900000, chay='ngay')[0] == 400 and nhan_ban('111', cap='bai', chay='hen', ngay=MAI)[0] == 400 and not F.post)
lam_moi(); s, d = nhan_ban('21', 'Nhóm hẹn', cap='nhom', ngan_sach=100000, chay='hen', ngay=MAI); x = moi('nhom')
ok('nhóm hẹn giờ: bật sẵn, tới giờ mới chạy', s == 200 and viec(d['id'])['tt'] == 'xong' and len(x) == 1 and x[0]['status'] == 'ACTIVE' and x[0].get('start_time') == MAI + 'T00:00:00+0700', (s, d, x))


# ---------- Đứt ở từng bước ----------
class Chet:
    """Tiến trình chết ngay sau khi POST thứ n đã tới Facebook (hoặc ngay trước khi gửi)."""
    goc = fb.GoiLenh.post

    def __init__(self, n, sau):
        self.n, self.sau = n, sau

    def __enter__(self):
        ta = self

        def post(goi, duong, **d):
            if len(F.post) + 1 == ta.n and not ta.sau:
                raise SystemExit
            kq = Chet.goc(goi, duong, **d)
            if len(F.post) == ta.n:
                raise SystemExit
            return kq
        fb.GoiLenh.post = post

    def __exit__(self, *a):
        fb.GoiLenh.post = Chet.goc


def tat_som():
    """Không lần nào camp mới bật khi chưa đủ nhóm, đủ bài: soi mọi lệnh bật và mọi lệnh tạo sau nó."""
    ids = {v['id'] for v in moi('camp')}
    bat = [i for i, (p, d) in enumerate(F.post) if d.get('status') == 'ACTIVE' and p.strip('/') in ids]
    return not bat or not any('/copies' in p or p.startswith('/act_') for p, _ in F.post[bat[0]:])


KICH = {'CBO': dict(id='10', ten='Đứt CBO', ngan_sach=350000, chay='ngay'), 'ABO': dict(id='20', ten='Đứt ABO', ngan_sach=301000, chay='hen', ngay=MAI), 'Page': dict(id='10', ten='Đứt Page', ngan_sach=350000, chay='ngay', bai=['111'], bai_viet='1234567')}
DUNG = {'CBO': ('Đứt CBO', 350000, False, CBO, True), 'ABO': ('Đứt ABO', 301000, True, ABO, True, MAI + 'T00:00:00+0700'), 'Page': ('Đứt Page', 350000, False, {'11': ['111', 'mới']}, True)}
sai, luot, dut = [], 0, 0
for ten, k in KICH.items():
    lam_moi(); nhan_ban(**{'id_': k['id'], **{a: b for a, b in k.items() if a != 'id'}}); tong_post = len(F.post)
    for n in range(1, tong_post + 1):
        for kieu in ('su_co', 'sau', 'cat', 'cho_30', 'quyen', 'mat_truoc', 'mat_sau', 'chet_truoc', 'chet_sau', 'thieu_ma') if ten == 'Page' else ('su_co', 'mat_truoc', 'mat_sau', 'chet_sau')[2 * (ten == 'ABO'):]:
            lam_moi(); luot += 1
            if kieu.startswith('mat'):  # POST hỏng rồi mất luôn đường đọc: không biết đã có bản sao chưa
                F.pha = [lambda c, p, d, m, n=n, h=kieu: (('su_co' if h == 'mat_truoc' else 'sau') if m == n else None) if c == 'POST' else 'su_co' if m >= n else None]
            elif not kieu.startswith('chet'):
                F.pha = [lambda c, p, d, m, n=n, h=kieu: h if c == 'POST' and m == n else None]
            than = dict(k, ma=ma())
            with Chet(n, kieu == 'chet_sau') if kieu.startswith('chet') else open(os.devnull):
                s, d = api('POST', 'nhan_ban', than); cho()
            v = viec(d['id']) if s == 200 else {'tt': d}
            bat = any(c['status'] == 'ACTIVE' for c in moi('camp'))
            if bat and v['tt'] != 'xong' and ('chưa tiêu tiền' in v['loi'] or (kieu.startswith('mat') and 'có thể đã bật' not in v['loi'])):
                sai.append((ten, n, kieu, 'camp đang chạy mà báo đang tắt', v['loi']))
            if n < tong_post and bat and v['tt'] != 'xong':
                sai.append((ten, n, kieu, 'camp dở mà đang bật'))
            if v['tt'] == 'hong':
                dut += 1
                if not v['tiep']:
                    sai.append((ten, n, kieu, 'không làm tiếp được', v))
                F.pha = []; r = api('POST', 'tiep', dict(id=d['id'])); cho(); v = viec(d['id'])
                if r[0] != 200:
                    sai.append((ten, n, kieu, r))
            loi = du_camp(*DUNG[ten])
            if v['tt'] != 'xong' or loi or not tat_som() or v['xong_buoc'] != v['tong_buoc']:
                sai.append((ten, n, kieu, v['tt'], v['loi'], loi, tat_som()))
ok(f'đứt ở từng bước rồi làm tiếp: luôn đúng một camp đủ nhóm đủ bài ({luot} lượt, {dut} lượt phải làm tiếp)', not sai and dut > 40, sai[:4])
sai = []
for cap, i, tien in (('nhom', '21', 150000), ('bai', '111', 0)):
    lam_moi(); nhan_ban(i, 'Lẻ', cap=cap, ngan_sach=150000, chay='ngay')
    for n in range(1, len(F.post) + 1):
        for kieu in ('su_co', 'sau', 'mat_sau', 'chet_sau'):
            lam_moi()
            if kieu == 'mat_sau':
                F.pha = [lambda c, p, d, m, n=n: ('sau' if m == n else None) if c == 'POST' else 'su_co' if m >= n else None]
            elif kieu != 'chet_sau':
                F.pha = [lambda c, p, d, m, n=n, h=kieu: h if c == 'POST' and m == n else None]
            with Chet(n, True) if kieu == 'chet_sau' else open(os.devnull):
                s, d = api('POST', 'nhan_ban', dict(id=i, ten='Lẻ', cap=cap, ngan_sach=150000, chay='ngay', ma=ma())); cho()
            F.pha = []
            if viec(d['id'])['tt'] == 'hong':
                api('POST', 'tiep', dict(id=d['id'])); cho()
            x = moi(cap)
            if viec(d['id'])['tt'] != 'xong' or len(x) != 1 or x[0]['name'] != 'Lẻ' or x[0]['status'] != 'ACTIVE' or (cap == 'nhom' and (x[0]['daily_budget'] != tien or len(moi('bai')) != 2)):
                sai.append((cap, n, kieu, viec(d['id']), x))
ok('nhân bản nhóm, bài đứt ở từng bước cũng không ra bản thừa', not sai, sai[:3])

# Tiến trình chết, làm tiếp hai lần cùng lúc
lam_moi()
with Chet(4, True):
    i = api('POST', 'nhan_ban', dict(id='10', ten='Chết', ngan_sach=300000, chay='ngay', ma=ma()))[1]['id']; cho()
v = viec(i); ok('chết giữa chừng: báo hỏng, làm tiếp được', q('SELECT tt FROM fb_lenh') == [('dang',)] and v['tt'] == 'hong' and v['tiep'] and 'ngắt giữa chừng' in v['loi'] and api('GET', 'trang_thai')[1]['dang'] == 0, v)
kq = []; ds = [threading.Thread(target=lambda: kq.append(api('POST', 'tiep', dict(id=i))[0])) for _ in range(4)]
[t.start() for t in ds]; [t.join() for t in ds]; cho()
ok('làm tiếp bốn lần cùng lúc chỉ chạy một', sorted(kq) == [200, 409, 409, 409] and not du_camp('Chết', 300000, False, CBO, True) and bat_cuoi(), kq)
ok('xong rồi thì không làm tiếp nữa', api('POST', 'tiep', dict(id=i))[0] == 409)
lam_moi(); F.pha = [lambda c, p, d, n: dat(bat=False) if c == 'POST' and n == 3 else None]
s, d = nhan_ban('10', 'Khóa giữa chừng', ngan_sach=300000, chay='ngay'); dat(); v = viec(d['id'])
ok('quản lý khóa trong lúc đang nhân bản: dừng, camp mới vẫn tắt, mở lại thì làm tiếp', v['tt'] == 'hong' and 'đã bị khóa' in v['loi'] and moi('camp')[0]['status'] == 'PAUSED' and api('POST', 'tiep', dict(id=d['id']))[0] == 200 and (cho() or not du_camp('Khóa giữa chừng', 300000, False, CBO, True)), v)
lam_moi(); F.pha = [lambda c, p, d, n: 'quyen' if c == 'POST' and n == 3 else None]
s, d = nhan_ban('10', 'Thiếu', ngan_sach=300000, chay='ngay'); c = moi('camp')[0]['id']; F.pha = []; F.o['8888'] = dict(F.o['11'], id='8888', campaign_id=c)
api('POST', 'tiep', dict(id=d['id'])); cho(); v = viec(d['id'])
ok('soát thấy camp mới thừa nhóm thì không bật', v['tt'] == 'hong' and '3/2 nhóm' in v['loi'] and 'đang tắt' in v['loi'] and F.o[c]['status'] == 'PAUSED', v)

# ---------- Đưa lên từ kế hoạch ----------


def kh(**k):
    d = dict(ngay=MAI, stt=1, ma='BD577', tk='TK1', page='Page 2', loai='CBO', ngan_sach=250000, kieu='nb', camp_goc='Camp CBO', ten_camp='KH mới', tt='duyet') | k
    with core.LOCK:
        i = core.chen(core.db(), 'camp_ke_hoach', d); core.db().commit()
    return i


lam_moi(); i = kh()
s, d = api('GET', 'khung', dict(ke_hoach=str(i)))
ok('khung: camp gốc đứng đầu, có bài để chọn', s == 200 and set(d) == {'dong', 'camp', 'bai', 'khop', 'tran'} and d['khop'] and [c['id'] for c in d['camp']] == ['10'] and {b['id'] for b in d['bai']} == {'111', '112', '113', '121', '131'} and not F.get, d)
i2 = kh(kieu='moi', camp_goc='', stt=2); s, d = api('GET', 'khung', dict(ke_hoach=str(i2)))
ok('khung cho camp làm mới: mọi camp cùng tài khoản', s == 200 and not d['khop'] and {'10', '20', '30'} <= {c['id'] for c in d['camp']} and not {'40', '50'} & {c['id'] for c in d['camp']}, d)
s, d = api('GET', 'khung', dict(ke_hoach=str(kh(tk='TK3')))); ok('khung: tài khoản chưa mở thì nói rõ', s == 400 and 'chưa mở quyền' in d, d)
s, d = nhan_ban('10', 'KH mới', ke_hoach=i, ngan_sach=250000, chay='ngay')
ok('đưa một dòng lên: thành Đã lên', s == 200 and q('SELECT tt,ten_camp,ngan_sach,du_phong FROM camp_ke_hoach WHERE id=?', i) == [('da_len', 'KH mới', 250000, 0)] and q('SELECT len_luc FROM camp_ke_hoach WHERE id=?', i)[0][0] and not du_camp('KH mới', 250000, False, CBO, True), (s, d))
n = len(F.post); ok('không lên hai lần', nhan_ban('10', ke_hoach=i, ngan_sach=250000)[0] == 409 and api('GET', 'khung', dict(ke_hoach=str(i)))[0] == 409 and len(F.post) == n)
lam_moi(); n = len(F.post)
ok('dòng chưa duyệt, camp khác tài khoản đề xuất thì không lên', [nhan_ban('10', ke_hoach=kh(tt='de_xuat'), ngan_sach=250000)[0], nhan_ban('10', ke_hoach=kh(tk='TK2', stt=2), ngan_sach=250000)[0]] == [400, 400] and len(F.post) == n)
# ---------- Ca golden TC-15: tiền quảng cáo chỉ đổi khi có người được phép bấm ----------
lam_moi(); n = len(F.post); D15 = dict(tien=300000, cu=250000)
ok('TC-15: người không có quyền thì không đổi được ngân sách', lenh('camp', '10', 'ngan_sach', ai=XEM, **D15)[0] == 403 and len(F.post) == n)
dat(bat=False); r15 = lenh('camp', '10', 'ngan_sach', **D15)[0], nhan_ban('10', ngan_sach=300000)[0]; dat()
ok('TC-15: chưa bật điều khiển Facebook thì không lệnh nào đi', r15 == (409, 409) and len(F.post) == n, r15)
ok('TC-15: kế hoạch chưa duyệt thì không lên', nhan_ban('10', ke_hoach=kh(tt='de_xuat', stt=15), ngan_sach=250000)[0] == 400 and len(F.post) == n)
# ---------- Quyền Page, mẫu quảng cáo ----------
lam_moi(); d = nhan_ban('10', 'Mẫu', ngan_sach=300000)[1]; b_ = F.con('bai', campaign_id=viec(d['id'])['moi_id'])
ok('bài mới dùng đúng mẫu của bài gốc, kiểm trước mọi bài', len(b_) == len(F.thu) == 3 and {x['bang'] for x in b_} == {'creative_id'} and all(x['mau'] == F.o[x['source_ad_id']]['mau'] for x in b_), (b_, F.thu))
lam_moi(); F.mau_cu = {'111'}; d = nhan_ban('10', 'Mẫu cũ', ngan_sach=300000)[1]
ok('mẫu có gói Facebook đã bỏ thì dựng lại từ chính bài viết đó', viec(d['id'])['tt'] == 'xong' and [x['bang'] for x in F.con('bai', campaign_id=viec(d['id'])['moi_id']) if x['source_ad_id'] == '111'] == ['object_story_id'], viec(d['id']))
def tin_nhan():
    for g in F.con('nhom'):
        g['destination_type'] = 'MESSENGER'


lam_moi(); tin_nhan(); F.mau_cu = {'111'}; d = nhan_ban('10', 'Tin nhắn', ngan_sach=300000)[1]; v = viec(d['id'])
t_ = [json.loads(x['creative']) for p, x in F.post if p.startswith('/act_') and 'call_to_action' in x['creative']]
ok('nhóm tin nhắn: mẫu gốc bị từ chối thì chạy bài viết kèm nút nhắn tin', v['tt'] == 'xong' and t_ == [{'object_story_id': '77777_111', 'call_to_action': {'type': 'MESSAGE_PAGE', 'value': {'app_destination': 'MESSENGER'}}}], (v, t_))
lam_moi(); tin_nhan(); F.kho_tinh = {'111'}; d = nhan_ban('10', 'Khó tính', ngan_sach=300000)[1]; v = viec(d['id'])
b_, c_ = F.con('bai', campaign_id=v['moi_id']), json.loads(q('SELECT buoc FROM fb_lenh WHERE id=?', d['id'])[0][0])
ok('mọi cách dựng mẫu bị từ chối: để Facebook tự sao chép, ghi lại từng cách đã thử', v['tt'] == 'xong' and len(b_) == 3 and [p for p, _ in F.post].count('/111/copies') == 1 and [x['mau'] for x in c_['da_thu']] == ['creative_id', 'object_story_id+call_to_action', 'object_story_id'] and all('1487891' in x['loi'] for x in c_['da_thu']), (v, c_))
lam_moi(); F.kho_tinh = {'111'}; cat_ = []
F.pha = [lambda c, p, *a: 'cat' if c == 'POST' and p == '/111/copies' and not cat_ and not cat_.append(1) else None]
d = nhan_ban('111', 'Bài chép', cap='bai')[1]; v = viec(d['id']); F.pha = []
ok('sao chép một bài bị cắt mạng giữa chừng: không ra hai bài, đúng tên, để tắt', v['tt'] == 'xong' and [(x['name'], x['status']) for x in moi('bai')] == [('Bài chép', 'PAUSED')], (v, moi('bai')))
for tr, ten in (({'88': ['ADVERTISE']}, 'không thấy Page'), ({'88': ['ADVERTISE'], '77777': []}, 'chỉ thấy tên Page')):
    lam_moi(); F.trang = tr
    d = nhan_ban('10', 'Page', ngan_sach=300000)[1]; v = viec(d['id']) if isinstance(d, dict) else {}
    ok(f'khóa {ten}: chưa tạo gì, nói rõ thiếu quyền Page', v.get('tt') == 'hong' and 'chưa được chạy quảng cáo cho Page' in v['loi'] and 'Chưa tạo gì' in v['loi'] and not F.post, (v, F.post))
    F.trang = {'77777': ['ADVERTISE']}; api('POST', 'tiep', dict(id=d['id'])); cho()
    ok('giao Page xong bấm Làm tiếp là chạy', viec(d['id'])['tt'] == 'xong' and len(moi('camp')) == 1, viec(d['id']))
F.trang = {}; s, d = api('GET', 'quyen_trang')
ok('kiểm quyền Page: nói đúng Page nào chưa được', s == 200 and [(t['ten'], t['duoc']) for t in d['trang']] == [('Page 77777', False)] and 'pages_manage_ads' in d['thieu'], (s, d))
ok('người lên camp không xem được phần kiểm quyền', api('GET', 'quyen_trang', ai=CAMP)[0] == 403)
lam_moi(); i, kq = kh(), []
ds = [threading.Thread(target=lambda: kq.append(api('POST', 'nhan_ban', dict(id='10', ten='KH', ke_hoach=i, ngan_sach=250000, ma=ma()))[0])) for _ in range(4)]
[t.start() for t in ds]; [t.join() for t in ds]; cho()
ok('bốn người đưa cùng một dòng lên: chỉ một camp', sorted(kq) == [200, 409, 409, 409] and len(moi('camp')) == 1, kq)
lam_moi(); i = kh(); F.pha = [lambda c, *a: 'quyen' if c == 'POST' else None]
a = nhan_ban('10', 'KH', ke_hoach=i, ngan_sach=250000)[1]['id']; F.pha = []
kq = [q('SELECT tt FROM camp_ke_hoach')[0][0], nhan_ban('10', 'KH', ke_hoach=i, ngan_sach=250000)[0], api('POST', 'tiep', dict(id=a))[0]]; cho()
ok('lên hỏng thì dòng còn nguyên, lên lại được, việc cũ không chạy đè thành camp thứ hai', kq == ['duyet', 200, 409] and len(moi('camp')) == 1, kq)
lam_moi()
with core.LOCK:
    db.execute("INSERT INTO fb_camp(id,ten,tk,tk_id,bat) VALUES('90','Trùng','TK1','111',1),('91','Trùng','TK1','111',1)"); db.commit()
ids = [kh(ten_camp='L1'), kh(ten_camp='L2', camp_goc='Camp ABO', stt=2), kh(kieu='moi', stt=3), kh(tt='de_xuat', stt=4), kh(camp_goc='Trùng', stt=5), kh(camp_goc='Không có', stt=6), kh(camp_goc='Camp TK 222', stt=7), kh(tt='da_len', stt=8), kh(ngan_sach=3000000, stt=9), 987654]
m1 = ma(); s, d = api('POST', 'len', dict(ids=ids + [ids[0]], chay='hen', ngay=MAI, ma=m1)); cho()
ok('lên nhiều dòng: đúng dòng lên, dòng khác bỏ qua kèm lý do', s == 200 and d['xong'] == ids[:2] and [b['id'] for b in d['bo']] == ids[2:] and all(b['loi'] for b in d['bo']) and len(moi('camp')) == 2 and {c['name'] for c in moi('camp')} == {'L1', 'L2'} and all(c['status'] == 'ACTIVE' for c in moi('camp'))
   and all(g['start_time'].startswith(MAI + 'T00:00:00+0700') for g in moi('nhom')), d)
s, d = api('POST', 'len', dict(ids=ids[:2], chay='hen', ngay=MAI, ma=m1)); ok('bấm lại cả lượt thì không lên nữa', d['xong'] == [] and len(d['bo']) == 2 and len(moi('camp')) == 2, d)
lam_moi(); ids = [kh(ten_camp=f'M{n}', stt=n) for n in range(3)]; F.pha = [lambda c, *a: 'su_co']
s, d = api('POST', 'len', dict(ids=ids, ma=ma())); ok('Facebook sự cố khi lên nhiều: dừng hỏi, dòng chưa tới cũng nêu lý do', s == 200 and not d['xong'] and [b['id'] for b in d['bo']] == ids and not F.post and len(F.get) == 3, d)
ok('danh sách lên sai dạng', [api('POST', 'len', dict(ids=v, ma=ma()))[0] for v in ([], None, list(range(31)))] == [400] * 3 and api('POST', 'len', dict(ids=[[1], {}], ma=ma()))[0] == 200)

# ---------- Cây ----------
lam_moi()
s, d = api('GET', 'cay', dict(camp='camp cbo', tk='TK1'))
ok('cây CBO', s == 200 and {'id', 'ten', 'tk_id', 'bat', 'tt', 'ngan_sach', 'abo', 'tron_doi', 'tran', 'chi', 'don', 'dt', 'roas', 'kq', 'nhom'} == set(d) and (d['id'], d['bat'], d['ngan_sach'], d['abo'], d['chi']) == ('10', True, 300000, False, 250000) and [len(g['bai']) for g in d['nhom']] == [3, 1, 1] and set(d['nhom'][0]) == {'id', 'ten', 'bat', 'tt', 'ngan_sach', 'bai', 'chi', 'don', 'dt', 'roas', 'kq'}, d)
s, d = api('GET', 'cay', dict(id='20')); ok('cây ABO', d['abo'] and d['ngan_sach'] == 200000 and [g['ngan_sach'] for g in d['nhom'] if not g['bat']] == [50000], d)
ghi("INSERT INTO fb_camp(id,ten,tk,tk_id,bat) VALUES('90','Camp CBO','TK1','111',1)")
s, d = api('GET', 'cay', dict(camp='Camp CBO', tk='TK1')); ok('trùng tên thì đưa danh sách để chọn', {c['id'] for c in d['chon']} == {'10', '90'}, d)
ok('không thấy camp thì 404', api('GET', 'cay', dict(camp='Không có'))[0] == 404 and not F.post)

# ---------- Lớp GoiLenh ----------
lam_moi(); g, chan = fb.GoiLenh(KHOA, 10), []
XAU = [('/10', dict(status='DELETED')), ('/10', dict(status='ARCHIVED')), ('/10', dict(status='')), ('/10', dict(status=None)), ('/10', dict(method='delete')), ('/10', dict(lifetime_budget=1)), ('/10', dict(status='PAUSED', bid_amount=1)), ('/10', dict(access_token='x')), ('/10/copies', dict(status_option='INHERITED_FROM_SOURCE')),
       ('/10/copies', dict(end_time='x')), ('/10/copies/', {}), ('/10/', dict(status='PAUSED')), ('/10?x=1', dict(status='PAUSED')), ('/10\n', dict(status='PAUSED')), ('/act_111', dict(name='x')), ('/act_111/campaigns', dict(name='x')), ('/act_111/adsets', dict(name='x')), ('/act_111/ads', dict(name='x', status='DELETED')),
       ('/act_111/adcreatives', dict(name='x')), ('/act_111/ads', dict(name='x', creative={'image_hash': 'x'})), ('/act_111/ads', dict(name='x', creative={'object_story_id': '1_2', 'call_to_action': {'type': 'SHOP_NOW', 'value': {'link': 'http://x'}}})), ('/act_111/ads', dict(creative={'creative_id': '1'}, execution_options=['synchronous_ad_review'])), ('/me/feed', dict(name='x')), ('/', dict(status='PAUSED')), ('', dict(status='PAUSED')), ('/../10', dict(status='PAUSED')), ('/１０', dict(status='PAUSED')), ('/10/ads', dict(name='x')), ('/10/copies', dict(status='ACTIVE'))]
for p, d in XAU:
    try:
        g.post(p, **d); chan.append((p, d))
    except ValueError:
        pass
ok('mọi lệnh ngoài danh sách bị chặn trước khi ra mạng', not chan and not F.post and not F.get, chan)
ok('không có đường xóa', not [k for k in dir(fb.GoiLenh) if 'delete' in k.lower() or 'xoa' in k])
lo = []
for kieu in LOI_FB:
    F.pha = [lambda *a, k=kieu: k]
    for f in (lambda: g.post('/10', status='PAUSED'), lambda: g.get('/10')):
        try:
            f(); lo.append(kieu)
        except fb.LoiFacebook as e:
            lo += [kieu] if KHOA in e.msg + str(e) + repr(e) else []
F.pha = []
try:
    g.post('/99999', status='PAUSED')
except fb.LoiFacebook as e:
    lo += ['100'] if KHOA in e.msg or 'Không có' not in e.msg else []
ok('lỗi không lộ khóa', not lo, lo)
# ---------- Kho quảng cáo, nhân nhiều bản ----------
lam_moi()
s, d = api('GET', 'kho', dict(ky='7'))
ok('kho: đủ camp của tài khoản đã mở, chưa hỏi Facebook', s == 200 and {r['id'] for r in d['ds']} >= {'10', '20', '30', '40'} and '50' not in {r['id'] for r in d['ds']} and not F.get and next(r for r in d['ds'] if r['id'] == '10')['chi'] == 250000, d)
ok('kho: khoảng ngày lạ, người không có quyền bị từ chối', api('GET', 'kho', dict(ky='5'))[0] == 400 and api('GET', 'kho', ai=XEM)[0] == 403)
s, d = api('GET', 'kho_cay', dict(ids='10,20'))
c10 = d['cay']['10'] if s == 200 else {}
ok('kho_cay: đủ nhóm, bài, chữ của mẫu trong một lần hỏi', s == 200 and len(F.get) == 1 and not d['hong'] and [len(g['bai']) for g in c10['nhom']] == [3, 1, 1] and c10['nhom'][0]['bai'][0]['chu'] == 'Chữ mẫu 111' and c10['ngan_sach'] == 300000 and not c10['abo'] and d['cay']['20']['abo'] and d['cay']['20']['ngan_sach'] == 200000, d)
s, d = api('GET', 'kho_cay', dict(ids='10,50,99999'))
ok('kho_cay: camp hỏng, camp tài khoản chưa mở thì nêu riêng, camp còn lại vẫn có', s == 200 and list(d['cay']) == ['10'] and d['hong'] == ['50', '99999'], d)
ok('kho_cay: quá 10 camp, ID lạ bị từ chối', api('GET', 'kho_cay', dict(ids=','.join(map(str, range(1, 12)))))[0] == 400 and api('GET', 'kho_cay', dict(ids='10,../me'))[0] == 400 and api('GET', 'kho_cay', dict(ids=''))[0] == 400)
s, d = api('POST', 'anh_mau', dict(ids=['111', '112', '511']))
s2, d2 = api('POST', 'anh_mau', dict(ids=['111', '112']))
ok('anh_mau: tải mỗi ảnh một lần, bài tài khoản chưa mở thì không, lần sau dùng ảnh đã cất', s == s2 == 200 and set(d['anh']) == {'111', '112'} == set(d2['anh']) and len(F.anh) == 2, (d, F.anh))
ok('anh_mau: cây có luôn ảnh đã cất', api('GET', 'kho_cay', dict(ids='10'))[1]['cay']['10']['nhom'][0]['bai'][0]['anh'] == d['anh'].get('111'))


def nhieu(viec_, ai=QL, **k):
    r = api('POST', 'nhan_nhieu', dict(viec=viec_, ma=k.pop('ma', None) or ma(), **k), ai)
    cho()
    return r


def moi_ten():
    return {v['name']: v for v in F.o.values() if v['id'] not in GOC_ID}


s, d = nhieu([dict(cap='camp', id='10', ten=f'Nhân {i}', bai=['111', '121'], ngan_sach=300000 + i * 1000) for i in (1, 2, 3)])
t = moi_ten()
ok('nhân 3 bản một camp: đủ 3 camp, đúng bài, đúng tiền từng bản, đều tắt', s == 200 and len(d['xong']) == 3 and not d['bo'] and [cay(t[f'Nhân {i}']['id']) for i in (1, 2, 3)] == [{'11': ['111'], '12': ['121']}] * 3 and [t[f'Nhân {i}']['daily_budget'] for i in (1, 2, 3)] == [301000, 302000, 303000] and all(viec(i)['tt'] == 'xong' for i in d['xong']) and all(t[f'Nhân {i}']['status'] == 'PAUSED' for i in (1, 2, 3)), (d, t))
lam_moi()
s, d = nhieu([dict(cap='camp', id='20', ten='Tách', tach=True, bai=['211', '212', '221'], ngan_sach=270000)])
c = moi_ten().get('Tách'); g = F.con('nhom', campaign_id=c['id']) if c else []
ok('mỗi bài một nhóm: 3 nhóm, mỗi nhóm một bài, tên theo bài, tiền chia theo nhóm gốc cộng đúng', s == 200 and len(g) == 3 and all(len(F.con('bai', adset_id=v['id'])) == 1 for v in g) and sorted(v['name'] for v in g) == ['Bài 211 - Nhóm 21', 'Bài 212 - Nhóm 21', 'Bài 221 - Nhóm 22'] and sum(v['daily_budget'] for v in g) == 270000 and viec(d['xong'][0])['tt'] == 'xong', (d, g, [viec(i)['loi'] for i in d['xong']] if s == 200 else ''))
lam_moi()
F.pha = [lambda cach, p, d_, n: 'sau' if cach == 'POST' and p.endswith('/copies') and n in (4, 6) else None]
s, d = nhieu([dict(cap='camp', id='10', ten='Tách đứt', tach=True, bai=['111', '112', '121'], ngan_sach=300000)])
if viec(d['xong'][0])['tiep']:
    F.pha = []; api('POST', 'tiep', dict(id=d['xong'][0])); cho()
c = moi_ten()['Tách đứt']
ok('mỗi bài một nhóm mà Facebook báo lỗi giữa chừng: vẫn đúng 3 nhóm, 3 bài, không thừa', viec(d['xong'][0])['tt'] == 'xong' and len(F.con('nhom', campaign_id=c['id'])) == 3 and [len(F.con('bai', adset_id=v['id'])) for v in F.con('nhom', campaign_id=c['id'])] == [1, 1, 1], viec(d['xong'][0]))
lam_moi()
s, d = nhieu([dict(cap='camp', id='10', nhom='12', ten='Gộp', bai=['111', '121', '311'], ngan_sach=300000)])
ok('gộp bài của nhiều camp vào một nhóm', s == 200 and cay(moi_ten()['Gộp']['id']) == {'12': ['111', '121', '311']}, d)
lam_moi()
s, d = nhieu([dict(cap='nhom', id='11', ten='Nhóm sang 30', dich='30', bai=['111']), dict(cap='bai', id='111', ten='Bài sang 31', dich='31'), dict(cap='bai', id='112', ten='Bài tại chỗ')])
t = moi_ten()
ok('thêm nhóm vào camp khác, bài vào nhóm khác, bài tại chỗ', s == 200 and not d['bo'] and t['Nhóm sang 30']['campaign_id'] == '30' and t['Bài sang 31']['adset_id'] == '31' and t['Bài tại chỗ']['adset_id'] == '11', (d, {k: v for k, v in t.items()}))
lam_moi()
s, d = nhieu([dict(cap='nhom', id='11', ten='x', dich='40', bai=['111']), dict(cap='nhom', id='11', ten='x', dich='20', bai=['111']), dict(cap='bai', id='111', ten='x', dich='41'), dict(cap='camp', id='50', ten='x', ngan_sach=300000), dict(cap='camp', id='10', ten='x', ngan_sach=99000000), dict(cap='camp', id='10', nhom='11', ten='x', bai=['411'], ngan_sach=300000), dict(cap='camp', id='10', ten='Đúng', ngan_sach=300000)])
ok('việc sai bỏ riêng kèm lý do: khác tài khoản, khác kiểu ngân sách, chưa mở, quá trần; việc đúng vẫn chạy', s == 200 and len(d['xong']) == 1 and [b['stt'] for b in d['bo']] == [0, 1, 2, 3, 4, 5] and all(b['loi'] for b in d['bo']) and [v['name'] for v in moi('camp')] == ['Đúng'], d)
lam_moi()
s, d = nhieu([dict(cap='nhom', id='21', ten=f'Cộng {i}', bai=['211'], ngan_sach=300000) for i in range(3)], chay='ngay')
ok('nhiều nhóm cùng thêm vào một camp chạy ngay: tính cộng dồn, vượt mức thì chặn', s == 200 and len(d['xong']) == 2 and len(d['bo']) == 1, d)
lam_moi()
m = ma(); mot = [dict(cap='camp', id='10', ten='Một lần', ngan_sach=300000)]
nhieu(mot, ma=m); s, d = nhieu(mot, ma=m)
ok('gửi lại cùng lượt không tạo thêm', s == 200 and not d['xong'] and len(moi('camp')) == 1, d)
ok('quá 30 bản, danh sách rỗng, sai kiểu, người không được bấm đều bị từ chối', [nhieu(v)[0] for v in ([{}] * 31, [], 'x', ['x'])] == [400] * 4 and nhieu(mot, CAMP)[0] in (403, 409) and len(moi('camp')) == 1)
lam_moi(); F.pha = [lambda *a: 'su_co']
s, d = nhieu([dict(cap='camp', id=i, ten='x', ngan_sach=300000) for i in ('10', '20', '30')])
ok('Facebook trục trặc thì dừng ở việc đầu, không hỏi dồn', s == 200 and not d['xong'] and len(d['bo']) == 3 and len(F.get) <= 3 and not F.post, (d, len(F.get)))
lam_moi()

# ---------- Một camp, một con số ở mọi màn ----------
from da import api_phan_tich as PT  # noqa: E402
HQ = core.cong_ngay(NGAY, -1)
ghi("UPDATE fb_qc_ngay SET chi=600000 WHERE camp_id='30'")
for k_, tt_ in enumerate((3, 3, 0)):  # tt_goc 0: đơn mới, còn chờ xác nhận
    ghi("INSERT INTO customers(name,phone,created,updated) VALUES('Khách thử',?,?,?)", f'090001110{k_}', HQ, HQ)
    ghi("INSERT INTO orders(customer_id,subtotal,total,receiver,phone,address,pay,eta,status,created,hang,so_luong,loai,nguon,cu) VALUES((SELECT MAX(id) FROM customers),400000,400000,'A','0','x','COD',?,'Chờ giao',?,'BD577',1,'Bán','pancake',1)", HQ, HQ + 'T09:00:00')
    ghi("INSERT INTO don_pos(order_id,shop,ma,tt_goc,quang_cao) SELECT MAX(id),'1','kq'||MAX(id),?,'311' FROM orders", tt_)
with core.doc() as c_:
    pt_ = {t_: next((r['don'], r['dt'], round(r['roas'], 2)) for r in PT.tinh(c_, HQ, HQ, {}, 'camp', n_)['ds'] if r['ten'] == 'Camp khác') for t_, n_ in (('chung', PT.CHUNG), ('pos_fb', PT.THAT))}
so3 = lambda r: (r['don'], r['dt'], r['roas'])  # noqa: E731
pt_['cay'], pt_['kho'] = so3(api('GET', 'cay', dict(id='30'))[1]), so3(next(r for r in api('GET', 'kho', dict(ky='7'))[1]['ds'] if r['id'] == '30'))
pt_['kho_cay'] = so3(api('GET', 'kho_cay', dict(ids='30'))[1]['cay']['30']['nhom'][0])
pt_['khung'] = so3(next(r for r in api('GET', 'khung', dict(ke_hoach=str(kh(kieu='moi', camp_goc=''))))[1]['camp'] if r['id'] == '30'))
ok('đơn chờ xác nhận không tính: Cây camp, Kho nhân bản, khung lên camp, Phân tích Ads cùng ra ROAS 1,33', set(pt_.values()) == {(2, 800000, 1.33)}, pt_)
# ---------- Chờ Facebook thì nhả chỗ đọc ----------
cho_ = []; F.pha = [lambda *a: cho_.append(core._luot_doc._value)]
du_ = core._luot_doc._value; api('GET', 'kho_cay', dict(ids='10')); F.pha = []
ok('mở cây trong Kho nhân bản: lúc chờ Facebook không giữ chỗ đọc', cho_ == [du_], (du_, cho_))


# ---------- Mức cao nhất một camp: kiểm lại ngay trước lúc bật ----------
def xep_cho(*ds, giua=None):
    """Nhiều việc cùng xếp hàng rồi mới chạy, như khi việc trước còn dài. giua: điều xảy ra lúc đang chờ."""
    with L._viec:
        kq = [api('POST', 'nhan_ban', dict(chay='ngay', ma=ma(), **d_)) for d_ in ds]
        giua and giua()
    cho()
    return kq


def dang_tieu(c_):
    return sum(g_['daily_budget'] for g_ in F.con('nhom', campaign_id=c_) if g_['status'] == 'ACTIVE')


lam_moi(); r_ = xep_cho(*(dict(cap='nhom', id='21', ten=f'Thêm {n}', bai=['211'], ngan_sach=500000) for n in (1, 2)))
v1, v2 = (viec(d_[1]['id']) for d_ in r_)
ok('hai việc cùng chờ thêm nhóm vào một camp: cộng lại không vượt mức 1.000.000', [s_ for s_, _ in r_] == [200, 200] and dang_tieu('20') == 700000 and (v1['tt'], v2['tt']) == ('xong', 'hong'), (dang_tieu('20'), v1, v2))
ok('bản bị chặn để tắt, nói rõ số và cách làm tiếp', '1.200.000' in v2['loi'] and '1.000.000' in v2['loi'] and 'đang tắt, chưa tiêu tiền' in v2['loi'] and v2['tiep'], v2)
dat(tran=2000000); s_, d_ = api('POST', 'tiep', dict(id=v2['id'])); cho()
ok('nâng mức rồi bấm Làm tiếp thì bật, không tạo thêm nhóm', s_ == 200 and viec(v2['id'])['tt'] == 'xong' and dang_tieu('20') == 1200000 and len(moi('nhom')) == 2, (viec(v2['id']), dang_tieu('20')))
lam_moi(); r_ = xep_cho(dict(cap='camp', id='10', ten='Camp chờ', ngan_sach=900000), giua=lambda: dat(tran=300000)); v1 = viec(r_[0][1]['id'])
ok('hạ mức lúc việc đang chờ: camp mới để tắt', v1['tt'] == 'hong' and [c_['status'] for c_ in moi('camp')] == ['PAUSED'] and '900.000' in v1['loi'] and '300.000' in v1['loi'], (v1, moi('camp')))
lam_moi(); r_ = xep_cho(dict(cap='nhom', id='21', ten='Nhóm chờ', bai=['211'], ngan_sach=400000), giua=lambda: dat(tran=500000)); v1 = viec(r_[0][1]['id'])
ok('hạ mức lúc việc thêm nhóm đang chờ: nhóm mới để tắt', v1['tt'] == 'hong' and dang_tieu('20') == 200000, (v1, dang_tieu('20')))
lam_moi(); r_ = xep_cho(dict(cap='camp', id='20', ten='ABO vừa mức', ngan_sach=1000000), dict(cap='nhom', id='11', ten='Nhóm CBO', bai=['111'])); ok('đúng bằng mức, nhóm của camp đặt tiền ở camp: vẫn bật như trước', [viec(d_[1]['id'])['tt'] for d_ in r_] == ['xong', 'xong'] and [v_['status'] for v_ in F.o.values() if v_['name'] in ('ABO vừa mức', 'Nhóm CBO')] == ['ACTIVE'] * 2, [viec(d_[1]['id']) for d_ in r_])


# ---------- Dòng kế hoạch đã duyệt mà đổi thì duyệt lại ----------
def camp_(duong, ai=QL, **d_):
    try:
        with core.LOCK:
            kq = core.ROUTES[('POST', '/api/camp/' + duong)][0](core.Ctx(core.db(), dict(id=ai[1], quyen=ai[0], role='sale'), d_, {}, b'', '')); core.db().commit()
            return 200, kq
    except core.Loi as e:
        return e.code, e.msg


def dong_(i_):
    return dict(zip(('tt', 'ngan_sach'), q('SELECT tt,ngan_sach FROM camp_ke_hoach WHERE id=?', i_)[0]))


lam_moi(); i = kh(ngan_sach=250000); s_, d_ = camp_('sua', id=i, ngan_sach=400000)
ok('dòng duyệt 250.000 sửa thành 400.000: về chờ duyệt, nói rõ vì sao', s_ == 200 and dong_(i) == dict(tt='de_xuat', ngan_sach=400000) and '250.000' in d_['dong'].get('cho_lai', '') and '400.000' in d_['dong']['cho_lai'], (s_, d_))
ok('chưa duyệt lại thì không đường nào đưa lên được', nhan_ban('10', ke_hoach=i, ngan_sach=400000)[0] == 400 and api('POST', 'len', dict(ids=[i], ma=ma()))[1]['xong'] == [] and not F.post)
camp_('duyet', ids=[i], tt='duyet'); ok('duyệt lại thì hết lời nhắc và đưa lên được', q('SELECT tt,cho_lai FROM camp_ke_hoach WHERE id=?', i) == [('duyet', '')] and nhan_ban('10', 'KH', ke_hoach=i, ngan_sach=400000)[0] == 200)
ra_ = {}
for k_, v_ in dict(ma='BD600', loai='ABO', tk='TK2', page='Page 3', camp_goc='Camp khác').items():
    i = kh(stt=3); camp_('sua', id=i, **{k_: v_}); ra_[k_] = dong_(i)['tt']
i = kh(stt=3); camp_('sua', id=i, kieu='moi'); ra_['kieu'] = dong_(i)['tt']
ok('đổi tài khoản, Page, camp gốc, bỏ camp gốc cũng về chờ duyệt', set(ra_.values()) == {'de_xuat'}, ra_)
i = kh(stt=4); camp_('sua', id=i, ngan_sach=250000, tk='TK1', page='Page 2', camp_goc='Camp CBO', ten_camp='Tên khác', ly_do='Ghi thêm'); j = kh(stt=5, tt='da_len'); camp_('sua', id=j, ngan_sach=300000)
ok('lưu mà không đổi bốn mục đó thì vẫn đã duyệt; dòng đã lên giữ như cũ', (dong_(i)['tt'], dong_(j)) == ('duyet', dict(tt='da_len', ngan_sach=300000)), (dong_(i), dong_(j)))
lam_moi(); i = kh(); n = len(F.post); ra_ = [nhan_ban('10', ke_hoach=i, ngan_sach=900000), nhan_ban('30', ke_hoach=i, ngan_sach=250000)]
ok('gọi thẳng máy chủ với ngân sách hay camp gốc khác lời duyệt: bị chặn, chưa tạo gì', [r_[0] for r_ in ra_] == [409, 409] and len(F.post) == n and dong_(i)['tt'] == 'duyet' and 'duyệt lại' in ra_[0][1] and 'duyệt lại' in ra_[1][1], ra_)
lam_moi()


# ---------- Làm tiếp: dòng kế hoạch đã xóa, đã đổi thì dừng ----------
def dut_(**k_):
    """Một việc lên từ kế hoạch đứt ở lệnh thứ ba. Trả (mã dòng, mã việc)."""
    lam_moi(); i_ = kh(**k_); F.pha = [lambda c, p, d, n: 'quyen' if c == 'POST' and n == 3 else None]
    a_ = nhan_ban('10', 'KH mới', ke_hoach=i_, ngan_sach=250000, chay='ngay')[1]['id']; F.pha = []
    return i_, a_


def tiep_(a_, n_):
    r_ = api('POST', 'tiep', dict(id=a_)); cho()
    return *r_, len(F.post) - n_


ra_ = {}
for k_, v_ in dict(tk='TK2', page='Page 3', camp_goc='Camp khác').items():
    i, a = dut_(); camp_('sua', id=i, **{k_: v_}); camp_('duyet', ids=[i], tt='duyet'); n = len(F.post); ra_[k_] = tiep_(a, n)
i, a = dut_(); camp_('xoa', id=i); n = len(F.post); ra_['xoa'] = tiep_(a, n)
i, a = dut_(); camp_('duyet', ids=[i], tt='da_len'); n = len(F.post); ra_['da_len'] = tiep_(a, n)
ok('làm tiếp: dòng đã xóa, đã tự lên, đã đổi tài khoản, Page, camp gốc rồi duyệt lại thì dừng, không gửi lệnh nào', all(r_[0] == 409 and r_[2] == 0 for r_ in ra_.values()) and 'xóa' in str(ra_['xoa'][1]) and 'Camp khác' in str(ra_['camp_goc'][1]) and 'TK 2' in str(ra_['tk'][1]), ra_)
i, a = dut_(); ra_ = api('POST', 'tiep', dict(id=a)); cho()
ok('làm tiếp: dòng còn nguyên thì chạy nốt thành một camp', ra_[0] == 200 and viec(a)['tt'] == 'xong' and len(moi('camp')) == 1 and dong_(i)['tt'] == 'da_len', (ra_, viec(a)))
i, a = dut_(); ghi("UPDATE fb_lenh SET tham_so=json_remove(tham_so,'$.kh') WHERE id=?", a); camp_('sua', id=i, camp_goc='Camp khác'); camp_('duyet', ids=[i], tt='duyet'); ra_ = api('POST', 'tiep', dict(id=a)); cho()
ok('việc tạo từ bản cũ, chưa ghi lời duyệt: vẫn so được camp gốc', ra_[0] == 409 and 'Camp khác' in str(ra_[1]), ra_)
lam_moi(); i = kh(); F.pha = [lambda c, p, d, n: ghi('DELETE FROM camp_ke_hoach') if c == 'POST' and n == 2 else None]
a = nhan_ban('10', 'KH mới', ke_hoach=i, ngan_sach=250000, chay='ngay')[1]['id']; F.pha = []; v = viec(a)
ok('xóa dòng kế hoạch trong lúc đang đưa lên: dừng, camp mới để tắt', v['tt'] == 'hong' and 'xóa' in v['loi'] and [c_['status'] for c_ in moi('camp')] == ['PAUSED'], (v, moi('camp')))


# ---------- Hai người cùng bấm: tổng của camp không vượt mức ----------
def cung_luc(*viec_):
    """Chạy cùng lúc, ép hai bên đều đọc xong số trên Facebook rồi mới đi tiếp. Không ai chờ quá nửa giây."""
    goc_, hen_, kq_ = fb.GoiLenh.het_trang, threading.Barrier(len(viec_)), [None] * len(viec_)

    def doc_(self, *a_, **k_):
        r_ = goc_(self, *a_, **k_)
        try:
            hen_.wait(.5)
        except threading.BrokenBarrierError:
            pass
        return r_
    fb.GoiLenh.het_trang = doc_
    try:
        ts_ = [threading.Thread(target=lambda n_=n_, f_=f_: kq_.__setitem__(n_, f_())) for n_, f_ in enumerate(viec_)]
        [t_.start() for t_ in ts_]; [t_.join(20) for t_ in ts_]
    finally:
        fb.GoiLenh.het_trang = goc_
    return kq_


def tam_tram():
    """Camp 20 đang chạy đúng 800.000: hai nhóm 400.000. Nhóm 24 tắt, 150.000."""
    lam_moi()
    for g_, ns_, tt_ in (('21', 400000, 'ACTIVE'), ('22', 400000, 'ACTIVE'), ('23', 30000, 'PAUSED'), ('24', 150000, 'PAUSED')):
        F.o[g_].update(daily_budget=ns_, status=tt_)


tam_tram(); r_ = cung_luc(*(lambda g_=g_: lenh('nhom', g_, 'ngan_sach', ngan_sach=550000) for g_ in ('21', '22')))
ok('trần 1.000.000, đang 800.000, hai người cùng tăng 150.000: một được, một bị báo vượt', sorted(x[0] for x in r_) == [200, 400] and dang_tieu('20') == 950000 and any('1.100.000' in str(x[1]) and 'vượt' in str(x[1]) for x in r_), (r_, dang_tieu('20')))
tam_tram(); r_ = cung_luc(lambda: lenh('nhom', '21', 'ngan_sach', ngan_sach=550000), lambda: lenh('nhom', '24', 'bat'))
ok('người tăng ngân sách, người bật nhóm cùng camp: không vượt mức', sorted(x[0] for x in r_) == [200, 400] and dang_tieu('20') == 950000, (r_, dang_tieu('20')))
tam_tram(); F.o['21']['daily_budget'] = 550000; i = lenh('nhom', '21', 'ngan_sach', ngan_sach=400000)[1]['id']
r_ = cung_luc(lambda: api('POST', 'hoan_tac', dict(id=i, ma=ma())), lambda: lenh('nhom', '22', 'ngan_sach', ngan_sach=550000))
ok('người hoàn tác, người tăng ngân sách cùng camp: không vượt mức', sorted(x[0] for x in r_) == [200, 400] and dang_tieu('20') == 950000, (r_, dang_tieu('20')))
tam_tram(); xem_, kq_ = L._con_trong_muc, []


def chen_ngang(*a_):
    """Ngay sau khi việc nhân bản soi mức xong, trước lúc nó bật, có người tăng ngân sách."""
    ra = xem_(*a_); t_ = threading.Thread(target=lambda: kq_.append(lenh('nhom', '22', 'ngan_sach', ngan_sach=550000))); t_.start(); t_.join(.5); kq_.append(t_)
    return ra


L._con_trong_muc = chen_ngang; r_ = nhan_ban('21', 'Nhóm thêm', cap='nhom', bai=['211'], ngan_sach=150000, chay='ngay'); L._con_trong_muc = xem_
[t_.join(20) for t_ in kq_ if isinstance(t_, threading.Thread)]; kq_ = [x for x in kq_ if isinstance(x, tuple)]
ok('nhân bản nhóm và tăng ngân sách cùng lúc: nhóm mới bật, người tăng bị báo vượt', viec(r_[1]['id'])['tt'] == 'xong' and dang_tieu('20') == 950000 and [x[0] for x in kq_] == [400], (kq_, dang_tieu('20'), viec(r_[1]['id'])))
tam_tram(); giu_ = []; F.pha = [lambda *a_: giu_.append(core.LOCK.acquire(timeout=.5) and (core.LOCK.release() or True))]
r_ = lenh('nhom', '21', 'ngan_sach', ngan_sach=450000); F.pha = []
ok('chờ Facebook thì không giữ khóa ghi', r_[0] == 200 and giu_ and all(giu_), (r_, giu_))
tam_tram(); r_ = lenh('nhom', '21', 'tat')[0], lenh('camp', '10', 'tat')[0]; ok('tắt thì không phải xếp hàng', r_ == (200, 200), r_)

# ---------- Duyệt kèm số đang nhìn ----------
NHIN = dict(ngan_sach=250000, tk='TK1', page='Page 2', camp_goc='Camp CBO', ma='BD577')
lam_moi(); i, j = kh(tt='de_xuat'), kh(tt='de_xuat', stt=2, ten_camp='Dòng hai'); camp_('sua', id=i, ngan_sach=400000)
s_, d_ = camp_('duyet', ids=[i, j], tt='duyet', thay={str(i): NHIN, str(j): NHIN})
ok('người duyệt nhìn 250.000, dòng đã thành 400.000: báo 409, nói số mới, chưa duyệt dòng nào', s_ == 409 and '250.000' in d_ and '400.000' in d_ and 'KH mới' in d_ and 'Dòng hai' not in d_ and (dong_(i)['tt'], dong_(j)['tt']) == ('de_xuat', 'de_xuat'), (s_, d_))
ok('nhìn đúng số mới thì duyệt được', camp_('duyet', ids=[i, j], tt='duyet', thay={str(i): {**NHIN, 'ngan_sach': 400000}, str(j): NHIN})[0] == 200 and (dong_(i)['tt'], dong_(j)['tt']) == ('duyet', 'duyet'))
ra_ = {}
for k_, v_ in dict(tk='TK2', page='Page 3', camp_goc='Camp khác').items():
    i = kh(tt='de_xuat', stt=3); camp_('sua', id=i, **{k_: v_}); ra_[k_] = camp_('duyet', ids=[i], tt='duyet', thay={str(i): NHIN})
ok('đổi tài khoản, Page, camp gốc cũng báo', all(s_ == 409 and w_ in d_ for (s_, d_), w_ in zip(ra_.values(), ('TK 2', 'Page 3', 'Camp khác'))), ra_)
i = kh(tt='de_xuat', stt=4); ra_ = [camp_('duyet', ids=[i], tt='duyet', thay=t_) for t_ in ('x', [1], {str(i): 'x'}, {str(i): {'ngan_sach': 'abc'}}, {str(i): {'tk': {'a': 1}}}, {'999': NHIN})]
ok('số gửi kèm sai dạng, hoặc thiếu dòng: không duyệt', all(r_[0] in (400, 409) for r_ in ra_) and dong_(i)['tt'] == 'de_xuat', ra_)
camp_('duyet', ids=[i], tt='duyet'); ok('bỏ duyệt thì không cần khớp số', camp_('duyet', ids=[i], tt='de_xuat', thay={str(i): {**NHIN, 'ngan_sach': 1}})[0] == 200)
js_, css_ = (open(os.path.join(DA, 'web', *t_), encoding='utf-8').read() for t_ in (('js', 'len-camp.js'), ('css', 'len-camp.css')))
ok('màn gửi số đang nhìn khi duyệt, gặp 409 thì tải lại', js_.count("'/api/camp/duyet'") == 1 and 'thay: Object.fromEntries' in js_ and 'e.ma === 409' in js_)
ok('màn hẹp: lý do, tên dài không dấu cách thì bẻ dòng trong thẻ', any('.qd-lenh' in d_ and 'overflow-wrap: anywhere' in d_ for d_ in css_[css_.index('@media (max-width: 860px)'):].splitlines()))
lam_moi()

nhan_ban('10', 'Cuối', ngan_sach=300000); lenh('camp', '99999', 'tat')
with core.LOCK:
    bang = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND sql NOT LIKE '%VIRTUAL%'")]
    co = [b for b in bang if any(KHOA in str(v) for r in db.execute(f'SELECT * FROM "{b}"') for v in tuple(r))]
ok('khóa không nằm trong bảng nào, không trên đường dẫn, luôn ở đầu thư', not co and not F.la and KHOA not in json.dumps(api('GET', 'trang_thai')), (co, F.la))
print(f'Đúng {so[0]}, sai {so[1]}')
sys.stdout.flush()
os._exit(bool(so[1]))
