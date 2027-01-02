"""Việc đúng hạn tính theo lúc người làm nộp và phải khớp giữa Vinh danh, Văn phòng, Tổng hợp, bảng theo dõi, Điểm nhân sự.
Kèm: giao nhiều người có hạn phản hồi, hỏi lại khi người giao đã nghỉ, tin lặp của người đã nghỉ, việc đã hủy, hơn 100 việc, Cách nhận, số câu truy vấn khi tìm người duyệt.
Dữ liệu dựng trong kho tạm. Chạy: python -X utf8 -B trung_tam/kiem/khop_han_kiem.py"""
import datetime as dt
import json
import os
import shutil
import subprocess
import sys

os.environ['HP_TB_NHIP'] = '3600'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC  # noqa: E402
from ns_du_an import May360, goi, ng  # noqa: E402

T, V, G = '/tt/api/', '/tt/api/viec', '/tt/api/gui-tb'
I = {t: i for i, t in enumerate(('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la'), 1)}


def ngay(n):
    return (dt.date.today() + dt.timedelta(n)).isoformat()


def dem_cau(ket_noi, ham):
    """(số câu SELECT đã chạy, kết quả)."""
    cau = []
    for c in ket_noi:
        c.set_trace_callback(lambda s: cau.append(s) if s.lstrip().upper().startswith('SELECT') else None)
    try:
        kq = ham()
    finally:
        for c in ket_noi:
            c.set_trace_callback(None)
    return len(cau), kq


with May360(0) as m:
    kt = m.kt
    m.gio(ngay(0) + 'T09:00:00')
    for ma in ('mot', 'hai', 'ba', 'bon'):
        m.ghi_so(ma, goi([ng(1, 'x')]))
    os.environ.update(HP_DU_LIEU=m.tam, HP_DU_AN=os.path.join(m.tam, 'du_an'), HP_NS_KIEM='1')
    sys.path.insert(0, GOC)
    from trung_tam import giao_viec, gui_tin, nen, ns_diem_tc
    from trung_tam import ns_nen as N
    chu, gd, tn, a, b, hr, c = (m.nguoi(t) for t in ('chu', 'gd', 'tn', 'a', 'b', 'hr', 'c'))

    def dat(ten, han, nop, duyet='', giao='tn', ai='a', tt=None):
        """Một việc đã giao có sẵn bước nộp và duyệt, kèm chuông để bảng theo dõi thấy."""
        tt = tt if tt is not None else 3 if duyet else 2
        i = m.crm('INSERT INTO giao_viec(ten,xong_khi,giao,ai,han,tt,tao,xong_luc) VALUES(?,?,?,?,?,?,?,?) RETURNING id', ten, 'x', I[giao], I[ai], han, tt, ngay(-5) + 'T08:00:00', duyet if tt == 3 else '')[0][0]
        for viec, luc in (('gui', nop), ('duyet', duyet)):
            if luc:
                m.crm('INSERT INTO giao_viec_buoc(viec_id,ai,viec,luc) VALUES(?,?,?,?)', i, I[ai], viec, luc)
        m.crm("INSERT INTO tb_tin(tai_khoan_id,loai,muc,tieu,khoa,luc,gui) VALUES(?,'viec_moi','lam',?,?,?,?)", I[ai], ten, f'viec-moi:{i}', ngay(0) + 'T08:00:00', ngay(0) + 'T08:00:00')
        return i

    # ---------- Nộp đúng hạn, duyệt muộn một ngày: 10 việc đúng, 2 việc nộp muộn thật, 1 việc đã nộp đang chờ duyệt ----------
    for i in range(10):
        dat(f'Nộp kịp {i}', ngay(-1), ngay(-1) + 'T16:00:00', ngay(0) + 'T08:00:00')
    for i in range(2):
        dat(f'Nộp muộn {i}', ngay(-1), ngay(0) + 'T07:00:00', ngay(0) + 'T08:00:00')
    dat('Nộp kịp, chưa duyệt', ngay(-1), ngay(-1) + 'T16:00:00')
    thang = ngay(-1)[:7]
    vd = chu.get(T + 'vinh-danh?ky=' + ('thang' if thang == ngay(0)[:7] else 'thang_truoc'))[1]['mat']['viec']['ds']
    vd = next(({'dung': d['dung'], 'tong': d['tong']} for d in vd if d['tk'] == I['a']), None)
    vp = next(p['giao_xong'] for p in chu.get(T + 'van-phong')[1]['nguoi'] if p['tk'] == I['a'])
    th, td = tn.get(V + '/tong')[1], chu.get(G + '/theo-doi')[1]['tong']
    diem = ns_diem_tc._viec_toi_han(nen.db(), [I['a']], *N.dau_cuoi(thang), ngay(0), {I['a']: set()})[I['a']]
    kt('Điểm nhân sự: 11 trên 13 đúng hạn', diem[:2] == [13, 11], diem)
    kt('Vinh danh bằng Điểm nhân sự', vd == {'dung': 11, 'tong': 13}, vd)
    kt('Văn phòng bằng Điểm nhân sự', (vp['dung'], vp['han']) == (11, 13), vp)
    kt('Văn phòng: số đã xong vẫn đếm theo ngày duyệt', vp['nay'] == vp['bay'] == 12, vp)
    kt('Tổng hợp: 10 trên 12 việc đã xong là đúng hạn', (th['dung'], th['xong']) == (10, 12), th)
    kt('Bảng theo dõi: 10 trên 12 việc đã xong là đúng hạn', (td['dung_han'], td['viec_xong']) == (10, 12), td)

    # ---------- Phiếu dự án đang chờ duyệt mà thiếu bước nộp: chưa có số, không đúng cũng không trễ ----------
    for han in (ngay(-1), ngay(-1)):
        i = dat('Gửi duyệt từ trước khi có phiếu', han, '', tt=2)
        m.crm('UPDATE giao_viec SET da_id=1,hm_id=? WHERE id=?', i, i)
    m.crm('INSERT INTO giao_viec(ten,xong_khi,giao,ai,han,tt,tao,da_id,hm_id) VALUES(?,?,?,?,?,2,?,1,9999)', 'Chỉ có việc thiếu số', 'x', I['tn'], I['b'], ngay(-1), ngay(-5))
    diem = ns_diem_tc._viec_toi_han(nen.db(), [I['a'], I['b']], *N.dau_cuoi(thang), ngay(0), {I['a']: set(), I['b']: set()})
    from trung_tam import vinh_danh, vp_phong
    vd = {r[4]: r[3] for r in vinh_danh._viec_giao(vinh_danh._Nguoi(nen.db()), nen.db(), *N.dau_cuoi(thang))}
    vp = vp_phong.viec_xong({'id': I['chu'], 'vai_he_thong': 'chu'}, [I['a'], I['b']], ngay(0))
    kt('thiếu bước nộp: Điểm nhân sự không tính đúng hạn, không tính trễ', diem.get(I['a'], [])[:2] == [13, 11] and I['b'] not in diem, diem)
    kt('thiếu bước nộp: Vinh danh cũng vậy', vd == {I['a']: [13, 11]}, vd)
    kt('thiếu bước nộp: Văn phòng ghi riêng số việc chưa có số', [(vp[I[t]]['dung'], vp[I[t]]['han'], vp[I[t]].get('thieu')) for t in ('a', 'b')] == [(11, 13, 2), (0, 0, 1)], vp)
    nop = m.crm("INSERT INTO giao_viec_buoc(viec_id,ai,viec,luc) VALUES(?,?,'gui',?) RETURNING id", i, I['a'], ngay(-1) + 'T10:00:00')[0][0]
    kt('có bước nộp thì tính lại như thường', ns_diem_tc._viec_toi_han(nen.db(), [I['a']], *N.dau_cuoi(thang), ngay(0), {I['a']: set()})[I['a']][:2] == [14, 12])
    m.crm('DELETE FROM giao_viec_buoc WHERE id=?', nop)
    m.crm('DELETE FROM giao_viec WHERE hm_id IS NOT NULL')

    # ---------- Hơn 100 việc đang mở ----------
    kt('ít việc thì tổng bằng số dòng', (lambda r: r['mo_tong'] == len(r['mo']) and r['tre_tong'] == 0)(a.get(V + '/toi')[1] | {} if 'mo_tong' in a.get(V + '/toi')[1] else {'mo_tong': -1, 'mo': [], 'tre_tong': -1}))
    for i in range(105):
        m.crm("INSERT INTO giao_viec(ten,xong_khi,giao,ai,han,tt,tao) VALUES(?,'x',?,?,?,1,?)", f'Việc mở {i}', I['tn'], I['c'], ngay(-1 if i < 103 else 3), ngay(-3))
    r = c.get(V + '/toi')[1]
    kt('105 việc đang mở: trả 100 dòng kèm tổng thật và tổng trễ', (len(r['mo']), r.get('mo_tong'), r.get('tre_tong')) == (100, 105, 103), (len(r['mo']), r.get('mo_tong'), r.get('tre_tong')))
    if shutil.which('node'):
        with open(os.path.join(GOC, 'trung_tam/web/js/trang-toi.js'), encoding='utf-8') as f:
            s = f.read()
        s = s[(i := s.index('  const theViec = V =>')):s.index('</p>`); };', i) + len('</p>`); };')]
        js = "const html=(s,...v)=>String.raw({raw:s},...v.map(x=>Array.isArray(x)?x.join(''):x??'')),Tam={the:(o,t)=>t},hanChu=h=>h;" + s + "console.log(theViec(JSON.parse(require('fs').readFileSync(0,'utf8'))))"
        o = subprocess.run(['node', '-e', js], input=json.dumps(r), capture_output=True, text=True, encoding='utf-8', timeout=60).stdout
        kt('Trang của tôi ghi 105 đang làm, 103 trễ', '>105</b>đang làm' in o and '>103</b>trễ hạn' in o, o[:300])
    with open(os.path.join(GOC, 'trung_tam/web/js/giao-viec.js'), encoding='utf-8') as f:
        kt('Việc của tôi nói còn bao nhiêu việc chưa hiện', 'D.mo_tong - D.mo.length' in f.read())

    # ---------- Giao nhiều người: có hạn phản hồi, việc đã hủy không đếm ----------
    r = gd.post(G, {'kieu': 'viec', 'pham_vi': 'nguoi', 'chon': [I['a'], I['b']], 'tieu': 'Gọi khách cũ', 'xong_khi': 'Đủ 10 cuộc', 'han': ngay(2)})
    ids = [i for i, in m.crm("SELECT id FROM giao_viec WHERE ten='Gọi khách cũ' ORDER BY id")]
    le = tn.post(V, {'ten': 'Việc giao lẻ', 'xong_khi': 'Xong', 'han': ngay(2), 'ai': I['a'], 'uu': False, 'duyet': True})[1]['id']
    cho = lambda i: m.crm("SELECT ai,giao,han FROM viec_phan_hoi WHERE loai='phieu' AND ma=?", i)  # noqa: E731
    kt('giao nhiều người: ai cũng có hạn phản hồi, cùng hạn với giao lẻ', r[1]['nguoi'] == 2 and [x for i in ids for x in cho(i)] == [(I[t], I['gd'], cho(le)[0][2]) for t in ('a', 'b')], [cho(i) for i in (*ids, le)])
    from trung_tam import viec_phan_hoi
    xua = m.crm("INSERT INTO giao_viec(ten,xong_khi,giao,ai,han,tt,tao) VALUES('Giao từ bản trước','x',?,?,?,0,?) RETURNING id", I['gd'], I['a'], ngay(2), ngay(-9) + 'T08:00:00')[0][0]
    viec_phan_hoi.soi()
    kt('việc giao từ trước khi có hạn phản hồi: không tính chậm, không kêu dồn', cho(xua) == [] and not m.crm("SELECT 1 FROM tb_tin WHERE loai='viec_cham' AND duong LIKE ?", f'%viec={xua}'))
    m.crm('DELETE FROM giao_viec WHERE id=?', xua)
    kt('hủy một việc', gd.post(V + '/buoc', {'id': ids[0], 'viec': 'bo'})[0] == 200)
    lan = next(i for i in gd.get(G)[1]['ds'] if i['tieu'] == 'Gọi khách cũ')
    tdl = gd.get(f"{G}/theo-doi?id={lan['id']}")[1]['tong']
    kt('danh sách lần gửi và bảng theo dõi cùng một tổng', lan['tong'] == tdl['tong'] == 1 and lan['da_nhan'] <= 1, (lan, tdl))

    # ---------- Cách nhận: người đang giao một việc cần duyệt thấy loại Chờ duyệt ----------
    loai = lambda u: {i['loai'] for i in u.get(T + 'tb/cach')[1]['ds']}  # noqa: E731
    kt('nhân viên không giao việc cho ai thì không bày loại Chờ duyệt', 'viec_duyet' not in loai(b))
    dat('Gỡ chỗ vướng', ngay(2), '', giao='b', ai='c', tt=1)
    kt('nhân viên đang đứng giao một việc cần duyệt thì chỉnh được loại này', 'viec_duyet' in loai(b), loai(b))

    # ---------- Tìm người duyệt cho cả danh sách ----------
    for i in range(45):
        m.crm("INSERT INTO tai_khoan(id,ten,ten_dang_nhap,mk,tao) VALUES(?,?,?,'x','x')", 100 + i, f'Người thử {i}', f'nguoithu{i}')
        m.crm("INSERT INTO giao_viec(ten,xong_khi,giao,ai,han,tt,tao) VALUES('Tự đề xuất','x',?,?,?,2,?)", 100 + i, 100 + i, ngay(1), ngay(0))
    u = {'id': I['gd'], 'vai_he_thong': 'lanh_dao', 'ten': 'gd'}
    n, ds = dem_cau((nen.db(), N.db()), lambda: giao_viec.cho_duyet(u))
    kt('45 người chờ duyệt: số câu truy vấn không tăng theo số việc', len([v for v in ds if v['ten'] == 'Tự đề xuất']) == 45 and n <= 8, (n, len(ds)))
    duyet = lambda ai, giao: giao_viec._nguoi_duyet({'ai': I[ai], 'giao': I[giao]})  # noqa: E731
    kt('người duyệt giữ luật cũ: người giao, quản lý trực tiếp, rồi Giám đốc', [duyet('a', 'gd'), duyet('a', 'a'), duyet('la', 'la'), duyet('gd', 'gd')] == [[I['gd']], [I['tn']], [I['gd']], [I['chu']]], [duyet('a', 'gd'), duyet('a', 'a'), duyet('la', 'la'), duyet('gd', 'gd')])

    # ---------- Hỏi lại khi người giao đã nghỉ ----------
    hoi = lambda nguoi, **k: nguoi.post(T + 'tb/hoi', {'nd': 'Lấy danh sách ở đâu?'} | k)  # noqa: E731
    tin = lambda ai: m.crm("SELECT tieu,khoa FROM tb_tin WHERE tai_khoan_id=? AND loai='hoi_dap'", I[ai])  # noqa: E731
    m.crm("INSERT INTO tb_ban_tin(id,nguoi_gui,pham_vi,chon,cho,tieu,nd,link,xac_nhan,tao,hen,gui_luc) VALUES(900,?,'nguoi','[]','x','Lịch họp','','',0,'x','','x')", I['hr'])
    ma_tin = m.crm("INSERT INTO tb_tin(tai_khoan_id,loai,muc,tieu,luc,ban_tin_id) VALUES(?,'cong_ty','lam','Lịch họp',?,900) RETURNING id", I['a'], ngay(0))[0][0]
    kt('người giao còn làm thì hỏi đúng người giao', hoi(a, viec=le)[0] == 200 and len(tin('tn')) == 1 and not tin('gd'), tin('tn'))
    m.crm('UPDATE tai_khoan SET hoat_dong=0 WHERE id IN(?,?)', I['tn'], I['hr'])
    r = hoi(a, viec=le)
    kt('người giao và quản lý đã nghỉ: câu hỏi tới người duyệt thay', r[0] == 200 and len(tin('gd')) == 1, (r, tin('gd')))
    kt('người duyệt thay trả lời được', tin('gd') and gd.post(T + 'tb/tra-loi', {'id': int(tin('gd')[0][1].split(':')[1]), 'nd': 'Ở màn Khách'})[0] == 200)
    kt('người gửi tin đã nghỉ: câu hỏi cũng tới người duyệt thay', hoi(a, tin=ma_tin)[0] == 200 and len(tin('gd')) == 2, tin('gd'))
    so = m.crm('SELECT COUNT(*) FROM tb_hoi')[0][0]
    m.crm('UPDATE tai_khoan SET hoat_dong=0 WHERE id IN(?,?)', I['gd'], I['chu'])
    r = hoi(a, viec=le)
    kt('không còn ai nhận: báo rõ, không lưu câu hỏi treo', r[0] == 409 and m.crm('SELECT COUNT(*) FROM tb_hoi')[0][0] == so, r)
    m.crm('UPDATE tai_khoan SET hoat_dong=1')

    # ---------- Tin lặp của người đã nghỉ ----------
    def lap(id_, nguoi, tieu, lap_='ngay'):
        m.crm("INSERT INTO tb_ban_tin(id,nguoi_gui,pham_vi,chon,cho,tieu,nd,link,xac_nhan,tao,hen,lap) VALUES(?,?,'nguoi',?,'x',?,'','',0,?,?,?)", id_, I[nguoi], json.dumps([I['a']]), tieu, ngay(-3), ngay(-1) + 'T08:00', lap_)
    con = lambda tieu: (m.crm('SELECT COUNT(*) FROM tb_tin WHERE tieu=?', tieu)[0][0], m.crm("SELECT COUNT(*) FROM tb_ban_tin WHERE tieu=? AND gui_luc='' AND bo=0", tieu)[0][0])  # noqa: E731
    lap(910, 'gd', 'Tin lặp còn người')
    lap(911, 'hr', 'Tin lặp người nghỉ')
    lap(912, 'hr', 'Tin hẹn một lần', '')
    m.crm('UPDATE tai_khoan SET hoat_dong=0 WHERE id=?', I['hr'])
    gui_tin.hen_gio()
    gui_tin.hen_gio()
    kt('người hẹn còn làm: gửi một tin, hẹn lần sau', con('Tin lặp còn người') == (1, 1), con('Tin lặp còn người'))
    kt('người hẹn đã nghỉ: không gửi, không hẹn nữa', con('Tin lặp người nghỉ') == (0, 0), con('Tin lặp người nghỉ'))
    kt('tin hẹn một lần vẫn gửi như trước', con('Tin hẹn một lần') == (1, 0), con('Tin hẹn một lần'))
    bao = m.crm("SELECT tai_khoan_id,nd FROM tb_tin WHERE khoa='lap-dung:911'")
    kt('Chủ hệ thống được báo đúng một lần', [x[0] for x in bao] == [I['chu']] and 'Tin lặp người nghỉ' in bao[0][1], bao)
