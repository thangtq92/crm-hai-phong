"""Số của Bản đồ 5D (pl_ban_do.py): các nơi, các đường dữ liệu, từng agent của bốn phòng, chỗ đang vướng, chỗ chưa tự chạy.

Không có bảng riêng và không tự gọi ra ngoài: mọi số lấy lại từ đúng nguồn của màn gốc nên hai nơi luôn khớp. Chưa có số thì None hoặc '', không thay bằng 0.
Chỉ trả tên nơi và số đếm. Không trả tên khách, tên bài, tên việc, câu yêu cầu."""
import datetime as dt
import logging

from . import doi_lap_trinh as DOI, du_an, gui_thu, ket_noi_api, nen, nhip_song, nv_ai_khoa, phong_claude as P, phong_lap_trinh, pl_github, phong_marketing as M, phong_quang_cao, yc_giao_doi, yc_tl_ghi, yc_tu_giao, yc_tu_gom
from .nen import lui_ngay, rows
from .pl_ban_do_khai import HE, HE_LA, PHONG, POS_DAY, SHEET_TAY, SU, TAY, TU, VAO

VUA = 10  # phút: đường có dữ liệu chạy trong chừng này thì vẽ hạt
TRE_GOM = 30  # phút: số của dự án đang chạy mà cũ hơn thì là gom trễ
NANG = {'nguy': 0, 'canh': 1, 'tot': 2, 'tat': 3}
KHONG_DOC = 'Chưa đọc được số'
TT_AI = {'hong': 'Đang vướng', 'dang': 'Đang làm', 'doan': 'Có việc, chưa chắc đang chạy', 'cho': 'Đang chờ', 'ranh': 'Sẵn sàng', 'tat': 'Đang tắt', 'chua': 'Chưa nạp vào dự án', 'khong_ro': 'Chưa đọc được'}


def _truoc(phut):
    return (dt.datetime.now() - dt.timedelta(minutes=phut)).isoformat(timespec='seconds')


def _duong(tu, den, cho_gi, cach, nhip, muc='tot', chu='', luc='', lan=None, hong=None, don_vi='lượt trong 24 giờ', dich='', vua=None):
    """vua: có dữ liệu chạy trong VUA phút không. Không nói thì suy từ luc."""
    return {'id': f'{tu}>{den}', 'tu': tu, 'den': den, 'cho': cho_gi, 'cach': cach, 'nhip': nhip, 'muc': muc, 'chu': chu, 'luc': luc or '', 'lan': lan, 'hong': hong, 'don_vi': don_vi, 'dich': dich,
            'vua': muc != 'tat' and (luc or '') >= _truoc(VUA) if vua is None else vua}


def _nut(ma, tang, ten, viec, muc='tot', chu='', dich='', logo=''):
    return {'id': ma, 'tang': tang, 'ten': ten, 'viec': viec, 'muc': muc, 'chu': chu, 'dich': dich, 'logo': logo}


# ---------- Hệ thống ngoài ----------
def he_ngoai(api):
    """(nơi, đường, chỗ chưa nối) từ ket_noi_api.xem(). Google Drive nối thẳng với Trung tâm."""
    nut, day, chua = [], [], []
    for h in api:
        nut.append(_nut('he:' + h['ma'], 'ngoai', h['ten'], h['viec'], h['muc'], h['chu'], '#suc-khoe') | {'o': ['da:' + d['ma'] for d in h['ds'] if d['ma'] != 'trung-tam']})
        for d in sorted(h['ds'], key=lambda d: not d['noi']):
            if not d['noi']:
                chua.append({'chu': f"{h['ten']} chưa nối với {d['ten']}", 'cach': f"{h['viec']}. Mở ra để nối, nối xong là tự chạy", 'dich': d['duong']})
                continue
            if h['ma'] == 'drive':
                day.append(_duong('tt', 'he:drive', 'Bản sao lưu đã mã hóa', TU, 'Mỗi đêm', d['muc'], d['ct'] or d['chu'], d['luc'], dich=d['duong']))
                continue
            khai = list(HE.get(h['ma'], HE_LA))
            if h['ma'] == 'pancake' and any(str(o[0]).startswith('Đơn chờ đẩy') for o in d['dong']):
                khai.append(POS_DAY)
            if h['ma'] == 'sheet' and not dict(o[:2] for o in d['dong']).get('Bảng tự lấy theo lịch'):
                khai = SHEET_TAY
                chua.append({'chu': f"Google Sheet của {d['ten']} chưa đặt lịch tự lấy", 'cach': 'Mở bảng, chọn lấy theo giờ hoặc theo ngày', 'dich': d['duong']})
            for chieu, cho_gi, cach, nhip in khai:
                a, b = ('he:' + h['ma'], 'da:' + d['ma']) if chieu == VAO else ('da:' + d['ma'], 'he:' + h['ma'])
                tay = cach == TAY  # đường chờ người bấm: hai chiều chung một bộ đếm nên không gán giờ, số lượt của chiều kia cho nó
                day.append(_duong(a, b, cho_gi, cach, nhip, 'canh' if tay and d['muc'] == 'nguy' else 'tot' if tay else d['muc'], '' if tay and d['muc'] != 'nguy' else d['ct'] or d['chu'], '' if tay else d['luc'], None if tay else d['lan'], None if tay else d['hong'], dich=d['duong']))
    return nut, day, sorted(chua, key=lambda c: c['chu'].startswith('Google Sheet'))  # bảng tính là phần thêm, không bắt buộc nối


# ---------- Người dùng, dự án, Trung tâm ----------
def trong_nha(nhip, ds_da):
    noi, moc = {n['ma']: n for n in nhip['noi']}, _truoc(TRE_GOM)
    t = noi['trung-tam']
    nut = [_nut('nguoi', 'nguoi', 'Người dùng', 'Nhân viên, quản lý mở CRM trên máy tính và điện thoại', 'tot', '' if nhip['nguoi'] is None else f"{nhip['nguoi']} người đang mở"),
           _nut('tt', 'tt', 'Trung tâm', 'Đăng nhập, quyền, gom số mọi dự án, chuông báo, sao lưu', t['muc'], t['chu'], '#suc-khoe')]
    day = [_duong('nguoi', 'tt', 'Thao tác trên màn hình', SU, 'Ngay khi bấm', t['muc'], t['chu'], lan=t['nam'], don_vi='lượt trong 5 phút', vua=t['nam'] > 0)]
    gom = {r['ma']: r['luc'] for r in rows(nen.db().execute('SELECT d.ma,s.luc FROM so_nay s JOIN du_an d ON d.id=s.du_an_id'))}
    for d in ds_da:
        n, chay, luc = noi.get(d['ma']), d['trang_thai'] == 'chay', gom.get(d['ma'], '')
        muc, chu = (n['muc'], n['chu']) if n else ('tat', 'Đang tắt')
        nut.append(_nut('da:' + d['ma'], 'da', d['ten'], 'Dự án Dịch vụ' if d['loai'] == 'dich_vu' else 'Dự án bán hàng', muc, chu, f"/{d['ma']}/", n['logo'] if n else ''))
        day.append(_duong('nguoi', 'da:' + d['ma'], 'Đơn, khách, việc nhân viên nhập và xem', SU, 'Ngay khi bấm', muc if chay or muc == 'nguy' else 'tat', chu, lan=n['nam'] if n and chay else None, don_vi='lượt trong 5 phút', dich=f"/{d['ma']}/", vua=bool(chay and n and n['nam'])))
        tre = chay and luc < moc
        chet = n and n['muc'] == 'nguy'  # bật mà không trả lời: khác với chủ động tắt
        day.append(_duong('da:' + d['ma'], 'tt', 'Doanh số, đơn, khách từng ngày', TU, '5 phút một lần', 'nguy' if chet else 'canh' if tre else 'tot' if chay else 'tat', chu if chet else ('Gom trễ' if luc else 'Chưa gom lần nào') if tre else '' if chay else 'Dự án đang tắt', luc, dich='#tong-quan'))
    return nut, day


def chuong():
    n, luc = nen.db().execute('SELECT COUNT(*),MAX(luc) FROM tb_tin WHERE luc>=?', (lui_ngay(1),)).fetchone()
    return [_duong('tt', 'nguoi', 'Chuông báo, việc cần làm', TU, 'Có việc là báo', luc=luc, lan=n, don_vi='tin trong 24 giờ', dich='#thong-bao')]


def thu():
    t = gui_thu.tom_tat()
    if not t['co']:
        return [], [], []
    muc, chu = ('canh', 'Lượt gần nhất hỏng') if t['loi'] else ('tot', '')
    return [_nut('he:thu', 'ngoai', 'Hộp thư gửi', 'Gửi mã, lời nhắc qua email', muc, chu, '#khoa-ket-noi')], [_duong('tt', 'he:thu', 'Email mã, lời nhắc', SU, 'Có việc là gửi', muc, chu, t['luc'], dich='#khoa-ket-noi')], []


def ai_noi():
    """AI trả lời câu hỏi trong nhóm chat của đội. Chưa bật thì không vẽ, nằm ở chỗ chưa tự chạy."""
    t, o = nv_ai_khoa.tinh_trang(), '#phong-lap-trinh?the=doi-bc'
    if not t['chay']:
        return [], [], [{'chu': 'Nhân sự AI chưa trò chuyện được, chỉ trả lời theo sổ việc', 'cach': 'Mở Báo cáo đội AI, khối Trò chuyện bằng AI: ' + ('đặt mức tiền mỗi tháng rồi bật' if t['co'] else 'dán khóa AI, đặt mức tiền mỗi tháng rồi bật'), 'dich': o}]
    lan, luc = nen.db().execute("SELECT COALESCE(SUM(luc>=?),0),MAX(luc) FROM ai_noi_so WHERE tin IS NOT NULL", (lui_ngay(1),)).fetchone()
    muc, chu = ('nguy', t['hong']) if t['hong'] else ('canh', 'Hết mức tiền tháng này') if t['het'] else ('tot', '')
    return [_nut('he:ai-noi', 'ngoai', 'AI trò chuyện', 'Trả lời câu hỏi trong nhóm chat của đội', muc, chu, o)], [
        _duong('tt', 'he:ai-noi', 'Câu hỏi đã lọc thông tin riêng', SU, 'Có người nhắc tên kèm câu hỏi', muc, chu, luc, lan, don_vi='câu trong 24 giờ', dich=o),
        _duong('he:ai-noi', 'tt', 'Câu trả lời', SU, 'Trả lời ngay trong chủ đề', muc, chu, luc, lan, don_vi='câu trong 24 giờ', dich=o)], []


def giao_da():
    """Việc giao nhân sự AI trong nhóm chat: Trung tâm mở lượt ở dự án, rồi hỏi lại tới đâu."""
    day, o = [], '/admin#so-yeu-cau?tab=duyet&ngan='
    for r in nen.db().execute("""SELECT d.ma,d.ten,SUM(t.tt='mo') mo,SUM(t.tt='cho' AND t.ly<>'') ket,SUM(t.tt='cho' AND t.ly='') sap,MAX(m.gui) luc FROM yc_tro_ly t JOIN yc_muc m ON m.khoa=t.khoa JOIN du_an d ON d.ma=t.da WHERE m.tt IN('hang','gui') GROUP BY d.id"""):
        muc, chu = ('canh', f"{r['ket']} việc đã duyệt chưa mở được") if r['ket'] else ('tot', '')
        day.append(_duong('tt', 'da:' + r['ma'], 'Việc đã duyệt cho nhân sự AI', TU, 'Duyệt xong là mở, trong vài phút', muc, chu, r['luc'], r['mo'] + r['sap'], don_vi='việc đang chạy', dich=o + ('hang' if r['ket'] else 'gui')) | {'id': f"tt>da:{r['ma']}>viec"})
    cu = len(yc_tl_ghi.cho_bam())
    return [], day, [{'chu': f'{cu} việc giao nhân sự AI duyệt từ trước, chưa mở', 'cach': 'Mở Duyệt việc, ngăn Chờ đội nhận, bấm Mở ở dự án từng việc', 'dich': o + 'hang'}] if cu else []


def landing(ds_da):
    d, ten = nen.db(), {x['ma']: x for x in ds_da}
    form = rows(d.execute("SELECT f.id,f.tu_chuyen,COALESCE(p.ma,'') ma FROM kw_form f LEFT JOIN du_an p ON p.id=f.du_an_id WHERE f.bat=1"))
    lan, luc = d.execute("SELECT COALESCE(SUM(luc>=?),0),MAX(cuoi) FROM kw_khach WHERE tt<>'rac'", (lui_ngay(1),)).fetchone()
    muc, chu = ('tot', '') if form else ('tat', 'Chưa mở nơi nhận nào')
    nut = [_nut('he:landing', 'ngoai', 'Landing page', 'Khách để lại tên, số điện thoại', muc, chu, '#khach-web')]
    day, chua = [_duong('he:landing', 'tt', 'Khách để lại tin', SU, 'Khách bấm gửi là tới', 'tot', '', luc, lan, don_vi='khách mới trong 24 giờ', dich='#khach-web')] if form else [], []
    if not form:
        chua.append({'chu': 'Landing page chưa có nơi nhận khách', 'cach': 'Mở tab Nơi nhận, tạo một nơi rồi gắn mã vào trang', 'dich': '#khach-web'})
    for ma in dict.fromkeys(f['ma'] for f in form if f['ma'] in ten and ten[f['ma']]['loai'] != 'dich_vu'):
        cua = [f for f in form if f['ma'] == ma]
        da, hong = d.execute(f"SELECT COALESCE(SUM(da_id IS NOT NULL),0),COALESCE(SUM(da_loi<>'' AND da_luot<luot),0) FROM kw_khach WHERE tt<>'rac' AND form_id IN({','.join('?' * len(cua))})", [f['id'] for f in cua]).fetchone()
        tu = all(f['tu_chuyen'] for f in cua)
        day.append(_duong('tt', 'da:' + ma, 'Khách từ landing', TU if tu else TAY, 'Có khách là chuyển' if tu else 'Bấm Chuyển ở màn Khách từ landing', 'canh' if hong else 'tot', f'{hong} khách chưa chuyển được' if hong else '', lan=da, hong=hong, don_vi='khách đã chuyển', dich='#khach-web'))
        if not tu:
            chua.append({'chu': f"Khách landing chưa tự chuyển sang {ten[ma]['ten']}", 'cach': 'Bật Tự chuyển ở tab Nơi nhận', 'dich': '#khach-web'})
    return nut, day, chua


# ---------- Đội agent ----------
def _ai(v, tt, chu, so):
    return {'ma': v['ma'], 'ten': v['ten'], 'ngan': v['ngan'], 'nguoi': v['nguoi'], 'goi': v['goi'], 'viec': v['viec'], 'nhan': v['nhan'], 'tra': v['tra'], 'tt': tt, 'ten_tt': TT_AI[tt], 'chu': chu, 'so': so}


def _cau(*cap):
    return ', '.join(f'{n} {t}' for n, t in cap if n)


def ai_cn(L):
    """Đội Công nghệ. Chỉ ghi đang làm khi có bằng chứng, đúng luật của màn Đội agent."""
    if not L:
        return [_ai(v, 'khong_ro', '', None) for v in DOI.VAI]
    ra = []
    for v in L['vai']:
        n = v['nay']
        chac, doan = n['dang'] - n['doan'] - n['may'], n['doan'] + n['may']
        tt = 'hong' if n['hong'] else 'dang' if chac else 'doan' if doan else 'cho' if n['cho'] else 'ranh'
        ra.append(_ai(v, tt, _cau((chac, 'việc đang làm'), (doan, 'việc chưa chắc đang chạy'), (n['cho'], 'việc đang chờ'), (n['hong'], 'việc bị vướng'), (n['im'], 'việc mất tin'), (n['xong'], 'việc xong trong 24 giờ')), {'dang': chac} | {k: n[k] for k in ('cho', 'hong', 'xong')}))
    return ra


def ai_doi(D, so):
    """Đội chạy bằng Trợ lý chuyên môn của dự án. so None: dự án chưa trả lời."""
    ra = []
    for v in D.VAI:
        n = (so['vai'].get(v['ma']) if so else None) or None
        tt = 'khong_ro' if not so else 'chua' if not n else 'tat' if not n['bat'] else 'hong' if n['hong'] else 'dang' if n['dang'] else 'cho' if n['cho'] else 'ranh'
        ra.append(_ai(v, tt, _cau((n['dang'], 'lượt đang chạy hoặc chờ dán kết quả'), (n['cho'], 'lượt chờ duyệt'), (n['hong'], 'lượt hỏng trong 7 ngày'), (n['dat7'], 'lượt đạt trong 7 ngày')) if n else '', {'dang': n['dang'], 'cho': n['cho'], 'hong': n['hong'], 'xong': n['dat7']} if n else None))
    return ra


def phong_ai(L, hong):
    """(nơi, đường, chỗ chưa tự chạy, phòng) của bốn phòng."""
    da, so, loi = _doc('Dự án của các đội AI', lambda: M.chon(M.cac_du_an(), ''), (None, None, KHONG_DOC), hong)
    qc = _doc('Số quảng cáo', phong_quang_cao.so, [], hong)
    nut, day, chua, phong = [], [], [], []
    for ma, doi, ten, dich in PHONG:
        vai = ai_doi(M.DOI[doi], so) if doi else ai_cn(L)
        dem = {t: sum(v['tt'] == t for v in vai) for t in TT_AI}
        cau = _cau((dem['hong'], 'agent vướng'), (dem['dang'], 'agent đang làm'), (dem['cho'], 'agent đang chờ')) or ('Chưa đọc được dự án' if dem['khong_ro'] else 'Chưa nạp agent nào' if dem['chua'] == len(vai) else 'Không có việc đang chạy')
        nut.append(_nut('ph:' + ma, 'ai', ten, f'{len(vai)} agent', 'canh' if dem['hong'] else 'tat' if dem['khong_ro'] or dem['chua'] == len(vai) else 'tot', cau, dich))
        phong.append({'ma': ma, 'ten': ten, 'dich': dich, 'loi': loi if doi else '', 'du_an': da['ten'] if doi and da else '', 'dem': dem, 'vai': vai})
        if doi in ('mkt', 'media') and da and so:
            dang, cho = sum((v['so'] or {}).get('dang', 0) for v in vai), sum((v['so'] or {}).get('cho', 0) for v in vai)
            cach, nhip = (SU, 'Có đề bài là tự gửi sang AI') if so['cong'] else (TAY, 'Đang phải chép lệnh sang Claude')
            tro = f"/{da['ma']}/#tro-ly-cm"
            muc, chu = ('tat', 'Chưa nạp agent nào') if dem['chua'] == len(vai) else ('tot', '')
            day += [_duong('da:' + da['ma'], 'ph:' + ma, 'Đề bài, bối cảnh dự án', cach, nhip, muc, chu, lan=dang, don_vi='lượt đang chạy', dich=tro, vua=dang > 0),
                    _duong('ph:' + ma, 'da:' + da['ma'], 'Bản nháp chờ người duyệt', cach, 'Làm xong là nộp', muc, chu, lan=cho, don_vi='bản chờ duyệt', dich=tro + '?tab=duyet', vua=False)]
    if so and not so['cong']:
        chua.insert(0, {'chu': 'Agent Marketing, Media, Quảng cáo chưa có AI tự chạy', 'cach': 'Nối lịch chạy của Claude ở tab Cổng AI, nối một lần là tự gửi. Trong lúc chờ phải chép lệnh sang Claude rồi dán kết quả về', 'dich': f"/{da['ma']}/#tro-ly-cm?tab=cong"})
    for o in qc:
        if not o['loi'] and (o['nay'] or o['viec']):
            day.append(_duong('da:' + o['ma'], 'ph:qc', 'Tiền chi, hòa vốn, camp nên tăng, nên tắt', TU, 'Mở phòng là lấy số mới', 'canh' if o['cu'] else 'tot', 'Số quảng cáo đã cũ' if o['cu'] else '', dich=o['dich'], vua=False))
    if any(d['den'] == 'ph:qc' for d in day):
        day.append(_duong('ph:qc', 'nguoi', 'Đề xuất tăng, giảm, tắt camp', TAY, 'Người đọc rồi quyết', dich='#phong-quang-cao', vua=False))
    return nut, day, chua, phong


def cong_nghe(L):
    """Đường của việc sửa CRM: tài liệu yêu cầu, giao đội, tiến độ, GitHub, bản mới."""
    d, g, gom, gl = nen.db(), yc_giao_doi.tinh_trang(), yc_tu_gom.tinh_trang(), L['golive']
    luc_gom = (d.execute("SELECT gia_tri FROM rieng WHERE khoa='yc_gom'").fetchone() or [''])[0]
    G = pl_github.tong()
    day_git = next((v['luc'] for v in G['vua'] if v['loai'] == 'day'), '')
    duyet = P.yeu_cau()['duyet']
    doc = ('canh', gom['cau']) if gom['cau'] else ('tot', '') if luc_gom else ('tat', 'Chưa đọc lần nào')
    git = ('canh', G['loi']) if G['loi'] else ('tot', '') if G['doc'] else ('tat', 'Chưa đọc lần nào')
    lam = any(v['nay']['dang'] for v in L['vai'])
    tin = ('tat', 'Chưa nhận tin lần nào') if not L['bao_luc'] else ('canh', 'Có việc đang làm mà lâu chưa có tin') if L['cu'] and lam else ('tot', 'Đội đang nghỉ' if L['cu'] else '')
    ban = ('canh', f"Bản {gl['cho']} chờ duyệt") if gl['tt'] == 'cho_duyet' else ('canh', 'Lên bản đang vướng') if gl['tt'] == 'vuong' else git if git[0] != 'tot' else ('tot', '') if gl['luc'] else ('tat', 'Chưa nhận bản nào')
    nut = [_nut('he:doc', 'ngoai', 'Tài liệu yêu cầu', 'Google Docs ghi yêu cầu sửa CRM', *doc, '#so-yeu-cau?tab=duyet'), _nut('he:github', 'ngoai', 'GitHub', 'Giữ mã, tự kiểm trước khi lên bản', *git, '#phong-lap-trinh?the=github')]
    noi = g['noi'] and g['doc'] and not g['chan']
    tu = noi and yc_tu_giao.dang_bat()  # mất khóa thì phút sau tự tắt, không ghi là tự động
    day = [_duong('he:doc', 'tt', 'Yêu cầu mới', TU, '10 phút một lần', *doc, luc_gom, dich='#so-yeu-cau?tab=duyet'),
           _duong('tt', 'ph:cn', 'Việc đã duyệt', TU if tu else TAY, 'Duyệt xong vài phút là tự giao' if tu else 'Bấm Giao cho đội là đội nhận' if noi else 'Đang phải chép lệnh', lan=duyet, don_vi='việc chờ đội nhận', dich='#phong-lap-trinh?the=dau-vao', vua=False),
           _duong('ph:cn', 'tt', 'Tiến độ từng bước', TU, 'Đội làm tới đâu báo tới đó', *tin, L['bao_luc'], dich='#phong-claude'),
           _duong('ph:cn', 'he:github', 'Mã đã viết', SU, 'Viết xong là gửi', *git, day_git, lan=G['kiem'] if G['doc'] else None, don_vi='phần việc GitHub đang kiểm', dich='#phong-lap-trinh?the=github'),
           _duong('he:github', 'tt', 'Bản mới đã kiểm', TU, 'Kiểm đạt, được duyệt thì máy chủ nhận', *ban, gl['luc'], dich='#suc-khoe?the=golive', vua=gl['tt'] == 'dang_len' or None)]
    return nut, day, [] if tu else [{'chu': 'Việc đã duyệt chưa tự giao cho đội Công nghệ', 'cach': 'Bật Duyệt xong tự giao đội ở Sổ yêu cầu > Duyệt việc, ngăn Chờ đội nhận' if noi else 'Nối lịch chạy của Claude ở Sổ yêu cầu > Duyệt việc, rồi bật Duyệt xong tự giao đội ở ngăn Chờ đội nhận', 'dich': '#so-yeu-cau?tab=duyet&ngan=hang'}]


def vuong(nut, day, phong):
    """Chỗ cần xem, nặng trước. Một hệ thống hỏng ở nhiều dự án thì mỗi dự án một dòng."""
    ten = {n['id']: n['ten'] for n in nut}
    ds = {}
    for d in day:
        if d['muc'] in ('nguy', 'canh') and d['tu'] != 'nguoi':
            ds.setdefault((d['chu'], frozenset((d['tu'], d['den']))), {'muc': d['muc'], 'chu': f"{ten[d['tu']]} tới {ten[d['den']]}: {d['chu'] or 'cần xem'}", 'cach': d['cho'], 'dich': d['dich'], 'day': d['id']})
    ra = list(ds.values()) + [{'muc': n['muc'], 'chu': f"{n['ten']}: {n['chu'] or 'cần xem'}", 'cach': n['viec'], 'dich': n['dich'], 'nut': n['id']} for n in nut if n['tang'] in ('da', 'tt') and n['muc'] in ('nguy', 'canh')]
    ra += [{'muc': 'canh', 'chu': f"{p['ten']}: {p['dem']['hong']} agent đang vướng", 'cach': 'Mở phòng, xem lý do rồi chạy lại', 'dich': p['dich'], 'nut': 'ph:' + p['ma']} for p in phong if p['dem']['hong']]
    return sorted(ra, key=lambda r: NANG[r['muc']])


def cac_da():
    return [d for d in du_an.danh_sach() if d['trang_thai'] != 'thieu']


# ---------- Ghép ----------
def _doc(ten, lam, thay, hong):
    """lam(), hoặc thay khi nguồn đó hỏng. Một nguồn hỏng không kéo cả bản đồ; tên nguồn vào hong để màn nói rõ chỗ chưa đọc được."""
    try:
        return lam()
    except Exception:
        logging.exception('Bản đồ 5D chưa đọc được: %s', ten)
        hong.append(ten)
        return thay


def _nha_thieu(ds_da):
    return [_nut('nguoi', 'nguoi', 'Người dùng', 'Nhân viên, quản lý mở CRM', 'tat', KHONG_DOC), _nut('tt', 'tt', 'Trung tâm', 'Đăng nhập, quyền, gom số mọi dự án', 'canh', KHONG_DOC, '#suc-khoe'),
            *(_nut('da:' + d['ma'], 'da', d['ten'], 'Dự án Dịch vụ' if d['loai'] == 'dich_vu' else 'Dự án bán hàng', 'tat', KHONG_DOC, f"/{d['ma']}/") for d in ds_da)], []


def gom():
    hong, ds_da, rong = [], cac_da(), ([], [], [])
    L = _doc('Đội Công nghệ', phong_lap_trinh.tong, None, hong)
    nha = _doc('Nhịp dự án', lambda: trong_nha(nhip_song.so_lieu(True), ds_da), None, hong) or _nha_thieu(ds_da)
    ai = phong_ai(L, hong)
    cac = [_doc('Kết nối ngoài', lambda: he_ngoai(ket_noi_api.xem()), rong, hong), _doc('Khách từ landing', lambda: landing(ds_da), rong, hong),
           _doc('GitHub và Sổ yêu cầu', lambda: cong_nghe(L), rong, hong) if L else rong, _doc('Hộp thư gửi', thu, rong, hong), _doc('AI trò chuyện', ai_noi, rong, hong), _doc('Việc giao nhân sự AI', giao_da, rong, hong), (*nha, []), ([], _doc('Chuông báo', chuong, [], hong), []), ai[:3]]
    nut, day, chua = ([x for c in cac for x in c[i]] for i in range(3))
    co = {n['id'] for n in nut}
    day = [d for d in day if d['tu'] in co and d['den'] in co]
    thieu = [{'muc': 'canh', 'chu': f'{t}: chưa đọc được số', 'cach': 'CRM tự đọc lại. Quá 10 phút chưa hết thì xem Sức khỏe hệ thống', 'dich': '#suc-khoe'} for t in hong]
    return {'nut': nut, 'day': day, 'phong': ai[3], 'chua': chua, 'vuong': thieu + vuong(nut, day, ai[3])}
