"""Đường nội bộ dự án Dịch vụ dành cho Trung tâm (GIAO-KEO.md mục 9): hạng mục vừa đổi để tạo phiếu giao việc, làm bước thay người bấm ở phiếu, tiến độ, tin báo."""
from . import bao_tin, dich_vu as dv, dv_bai, dv_bct, dv_bh, dv_chia_lai, dv_cung_lam as cl, dv_duyet_cap as cap, dv_hd, dv_ht, dv_kpi, dv_tc_chuoi, dv_tc_luot, dv_thu, dv_trao_doi, dv_web_hen, dv_yc
from . import quyen
from .core import Loi, bay_gio, cong_ngay, doc_int, hom_nay, one, rows

TOI_DA = 300


def cho_duyet(db, duyet):
    """{mã hạng mục: [người bấm Duyệt được lúc này]} của mọi hạng mục chờ nội bộ duyệt. Đủ mọi người có quyền, không chỉ người được ghi tên, trừ người làm.
    Trung tâm hỏi mỗi phút nên đổi vai trò là nút ở phiếu đổi theo. Quyền thật vẫn kiểm lại lúc bấm."""
    cho = rows(db.execute(f'SELECT h.*,{cl.COT} FROM dv_hm h WHERE h.bo=0 AND h.tt={dv.HP}'))
    if not cho:
        return {}
    ng = [dict(r) | {'quyen': quyen.cua(db, r['role'])} for r in db.execute('SELECT id,role FROM users WHERE active=1') if r['id'] in duyet]

    def thay(u, h):
        return quyen.co(u, 'xem_het') or u['id'] in {h['duyet_id'], h['duyet2_id'], h['duyet3_id'], h['boi'], *(i for ds in cap.dong(h).values() for i in ds)}
    return {h['id']: [u['id'] for u in ng if u['id'] not in cl.nhom(h) and thay(u, h) and 'duyet' in dv.duoc_lam(h, u, duyet)] for h in cho}


def doi(db, b, q):
    """GET /noi-bo/dv/doi?v= : hạng mục đổi sau số v, kể cả đã bỏ. moi = số lớn nhất hiện có; nhỏ hơn v nghĩa là dữ liệu vừa được khôi phục, Trung tâm phải đọc lại từ đầu.
    han_goc: hạn trước khi lùi, trống là chưa lùi. co_goc: bản này có gửi han_goc, Trung tâm thấy lần đầu thì đọc lại từ đầu một lượt."""
    v = doc_int(q.get('v'), 'Số')
    ds = rows(db.execute("SELECT h.id,h.ten,h.mo_ta,h.xong_khi,h.link,h.lam_id,h.duyet_id,h.duyet2_id,h.duyet3_id,h.cap,h.cap_ai,h.boi,h.han,h.han_goc,h.tt,h.tra,h.lan,h.v,h.bo,g.ten gd," + cl.COT + """,
        (SELECT nd FROM dv_buoc WHERE hm_id=h.id AND viec='Gửi duyệt' ORDER BY id DESC LIMIT 1) bao FROM dv_hm h LEFT JOIN dv_gd g ON g.id=h.gd_id AND g.bo=0
        WHERE h.v>? ORDER BY h.v LIMIT ?""", (v, TOI_DA)))
    muc, duyet = {}, dv.nguoi_duyet(db)
    for i, ten in db.execute(f"SELECT hm_id,ten FROM dv_muc WHERE hm_id IN({','.join('?' * len(ds))}) ORDER BY id", [h['id'] for h in ds]):
        muc.setdefault(i, []).append('- ' + ten)
    for h in ds:  # phiếu chỉ biết một người duyệt: người của cấp đang chờ
        h['duyet_id'] = cap.nguoi_cho(h, duyet)
        for k in ('duyet2_id', 'duyet3_id', 'cap', 'cap_ai', 'cl', 'ky_them', 'dong_ai', 'mot_ky'):
            del h[k]
    for h in ds:  # phiếu ở Trung tâm chỉ có mô tả, nên việc cần làm được ghi nối vào đó
        if h['id'] in muc:
            h['mo_ta'] = (h['mo_ta'] + '\n\nViệc cần làm:\n' + '\n'.join(muc[h['id']])).strip()
    return {'ds': ds, 'co_goc': True, 'moi': db.execute('SELECT COALESCE(MAX(v),0) FROM dv_hm').fetchone()[0], 'duyet': sorted(duyet), 'cho': cho_duyet(db, duyet)}


def buoc(db, b, q):
    """POST /noi-bo/dv/buoc {id, viec, nguoi, nd, link}: người ở phiếu giao việc bấm. Quyền vẫn kiểm theo vai của họ trong dự án này."""
    u = one(db.execute('SELECT * FROM users WHERE id=? AND active=1', (doc_int(b.get('nguoi'), 'Mã người'),)))
    if not u:
        raise Loi('Bạn chưa có tên trong dự án này', 403)
    u['quyen'] = quyen.cua(db, u['role'])
    h = dv.buoc(db, u, b.get('id'), b.get('viec'), b)
    return {'tt': h['tt'], 'v': h['v']}


def trong_ky(db, ky):
    """Số đo của một kỳ, làm nguồn cho Mục tiêu ở Trung tâm. Đúng hạn tính theo lúc đội gửi duyệt, so với hạn gốc (dv_ht.HAN_TINH, DUNG_HAN); việc thuộc kỳ nào cũng theo hạn gốc. lui: số lần lùi hạn của các việc tới hạn.
    lan_dau: nghiệm thu mà chỉ gửi duyệt một lần. kpi: chỉ số của tháng mới nhất trong kỳ, chỉ đếm chỉ số đã có mức và có số."""
    nay = hom_nay()
    het, sau = min(ky[1], nay), cong_ngay(ky[1], 1)
    han = dv_ht.HAN_TINH.format(h='')
    r = one(db.execute(f"""SELECT COALESCE(SUM({han} BETWEEN ? AND ?),0) den_han, COALESCE(SUM({han} BETWEEN ? AND ? AND {dv_ht.DUNG_HAN.format(h='')}),0) dung_han, COALESCE(SUM(CASE WHEN {han} BETWEEN ? AND ? THEN lui END),0) lui,
        COALESCE(SUM(tt=3 AND xong_luc>=? AND xong_luc<?),0) nghiem_thu, COALESCE(SUM(tt=3 AND xong_luc>=? AND xong_luc<? AND lan<2),0) lan_dau, COALESCE(SUM({han} BETWEEN ? AND ?),0) trong_ky,
        COUNT(DISTINCT CASE WHEN tt<3 THEN lam_id END) nguoi, COALESCE(SUM(tt<3),0) con FROM dv_hm WHERE bo=0""", (ky[0], het, ky[0], het, ky[0], het, ky[0], sau, ky[0], sau, *ky)))
    kpi = [k['muc_do'] for k in dv_kpi.thang(db, het[:7], nay) if k['muc_do'] != 'xam'] if ky[0] <= nay else []
    return r | {'kpi': len(kpi), 'kpi_dat': kpi.count('la')}


def toan_canh(db, ky=None):
    sap = rows(db.execute("SELECT ten,han,tt FROM dv_hm WHERE bo=0 AND tt<3 AND han<>'' ORDER BY han,id LIMIT 5"))
    return dv.tong(db) | {'khach': dv.TEN_KHACH, 'sap': sap, 'ky': trong_ky(db, ky) if ky else None}


def nguoi(db, ky):
    """Từng người ở màn Tổng quan của Trung tâm: việc là hạng mục mình làm chính hoặc cùng làm. Không có tiền, đơn, khách nên để None, không phải 0."""
    nay, khong = hom_nay(), dict.fromkeys(('tien', 'don', 'tien_truoc', 'khach', 'lien_he', 'lai'))
    return [dict(r) | khong for r in db.execute("""SELECT u.id, u.name ten, COALESCE(SUM(h.tt=0 AND h.han<>'' AND h.han<?),0) qua_han, COALESCE(SUM(h.tt=0 AND h.han=?),0) viec_nay,
        COALESCE(SUM(h.tt=0 AND (h.han='' OR h.han>?)),0) sap, COALESCE(SUM(h.xong_luc>=? AND h.xong_luc<?),0) xong
        FROM users u LEFT JOIN """ + cl.MOI_NGUOI + """ n ON n.ai=u.id LEFT JOIN dv_hm h ON h.id=n.hm AND h.bo=0 WHERE u.active=1 GROUP BY u.id ORDER BY u.name""", (nay, nay, nay, ky[0], cong_ngay(ky[1], 1)))]


def _hop_tac(db, ng):
    """Yêu cầu của khách và hợp đồng cho chuông → [(người, tin)]. Mỗi người nhiều nhất hai dòng, mỗi việc báo một lần (Trung tâm nhớ mã đã báo; việc chuyển mức thì đổi mã nên được báo lại). Không ghi tên khách, tên hợp đồng, số tiền.
    Loại tin là dv_rr, "Rủi ro, vấn đề tới hạn xử lý": loại Trung tâm chưa khai thì bị bỏ qua, tin sẽ không tới ai."""
    yc, hd = dv_yc.can_nhac(db), dv_hd.can_nhac(db)
    vao, giao, xem_hd, giu_hd = set(ng.co('phoi-hop')), ng.co('hm_giao', 'phoi-hop'), set(ng.co('hop-dong', 'xem_het')), ng.co('hd_sua', 'hop-dong', 'xem_het')
    cua_yc, cua_hd = {}, {}
    for k in ('qua', 'hen', 'bao', 'moi'):
        for y in yc[k]:
            for u in [y['xl_id']] if y['xl_id'] in vao else giao:
                cua_yc.setdefault(u, {}).setdefault(k, []).append(y['id'])
    for k in ('han', 'ky'):
        for h in hd[k]:
            for u in [h['lam_id']] if h['lam_id'] in xem_hd else giu_hd:
                cua_hd.setdefault(u, {}).setdefault(k, []).append(f"{h['id']}g" if k == 'han' and h['het'] <= dv_hd.GIA_HAN else h['id'])  # còn 60 ngày thì đổi mã để được báo lại
    thu = ng.co('hd_tien', 'hop-dong', 'xem_het')
    for d in hd['dot']:  # người theo dõi hợp đồng luôn được báo, kể cả khi không xem được tiền: tin không có con số nào
        for u in {*thu, *({d['lam_id']} & xem_hd)}:
            cua_hd.setdefault(u, {}).setdefault(d['loai'], []).append(d['ma'])
    for v in hd['vuot']:
        for u in ng.co('hm_duyet', 'hop-dong', 'xem_het'):
            cua_hd.setdefault(u, {}).setdefault('vuot', []).append(v)
    for khoa, cua, chu, tieu, duong in (('dv_yc', cua_yc, {'qua': 'quá hạn trả lời', 'hen': 'qua ngày hẹn chưa xong', 'bao': 'đã xong chưa báo lại', 'moi': 'mới, chờ trả lời'}, 'yêu cầu phía khách cần xử lý', {'qua': '#phoi-hop?tab=yc&tt=qua', 'hen': '#phoi-hop?tab=yc&tt=hen', 'bao': '#phoi-hop?tab=yc&tt=bao', 'moi': '#phoi-hop?tab=yc&tt=tra'}),
                                        ('dv_hd', cua_hd, {'dotq': 'đợt quá hạn thu', 'doth': 'đợt đối tác lỡ hẹn trả', 'han': 'hợp đồng sắp hết, cần báo gia hạn hoặc dừng', 'vuot': 'việc vượt phạm vi chưa quyết', 'ky': 'cam kết chưa đủ hoặc chưa ghi', 'dot': f'đợt thanh toán tới hạn trong {dv_thu.TRUOC} ngày'}, 'việc hợp đồng tới hạn', {'dotq': '#hop-dong?tab=tien&loc=qua', 'doth': '#hop-dong?tab=tien&loc=qua', 'han': '#hop-dong?loc=sap', 'vuot': '#hop-dong?tab=vuot', 'ky': '#hop-dong?tab=ky', 'dot': '#hop-dong?tab=tien'})):
        for u, k in cua.items():
            co = [i for i in chu if i in k]
            yield u, bao_tin.mo(khoa, 'dv_rr', [u], [f'{i}{n}' for i in co for n in k[i]], f'{sum(len(k[i]) for i in co)} {tieu}', ', '.join(f'{len(k[i])} {chu[i]}' for i in co) + '.', '#hop-dong' if co[0].startswith('dot') and u not in thu else duong[co[0]], 'Xem', 24 * 60)


def tin(db, moc=None):
    """Việc chờ duyệt cho chuông, và trao đổi mới trong hạng mục kể từ moc lần hỏi trước. Người làm thì đã có phiếu giao việc lo, không báo hai lần."""
    ng, nay = bao_tin.Nguoi(db), hom_nay()
    khach = [r[0] for r in db.execute('SELECT id FROM dv_hm WHERE bo=0 AND tt=2')]
    hp = rows(db.execute(f'SELECT h.id,h.lam_id,h.duyet_id,h.duyet2_id,h.duyet3_id,h.cap,h.cap_ai,h.tt,{cl.COT} FROM dv_hm h WHERE h.bo=0 AND h.tt=1'))
    duyet, ds = ng.co('hm_duyet'), []
    for u in duyet:
        cua = [h['id'] for h in hp if cap.cho_minh(h, u, set(duyet))]
        if cua:
            ds.append(bao_tin.mo('dv_duyet', 'dv_duyet', [u], cua, f'{len(cua)} hạng mục chờ bạn duyệt', '', '#cho-duyet', 'Duyệt ngay', 30))
    if khach:
        ds.append(bao_tin.mo('dv_khach', 'dv_khach', ng.co('hm_khach'), khach, f'{len(khach)} hạng mục chờ {dv.TEN_KHACH} duyệt', 'Khách trả lời thì ghi kết quả vào hạng mục.', '#cho-duyet?tab=khach', 'Xem', 24 * 60))
    tre = [r[0] for r in db.execute("SELECT id FROM dv_hm WHERE bo=0 AND tt<2 AND ben='hp' AND han<>'' AND han<?", (nay,))]
    if tre:
        ds.append(bao_tin.mo('dv_tre', 'dv_tre', ng.co('hm_giao'), tre, f'{len(tre)} hạng mục đang trễ hạn', '', '#ke-hoach?tt=tre', 'Xem', 24 * 60))
    vuong = [r[0] for r in db.execute("SELECT id FROM dv_hm WHERE bo=0 AND tt=0 AND vuong<>''")]
    if vuong:
        ds.append(bao_tin.mo('dv_vuong', 'dv_vuong', ng.co('hm_giao'), vuong, f'{len(vuong)} hạng mục đang vướng', 'Người làm chờ được gỡ.', '#ke-hoach?tt=vuong', 'Xem', 4 * 60))
    ds += (nho := list(dv_trao_doi.tin(db, ng)))
    ds += (cung := list(cl.tin(db, ng)))
    (sap, qua), web = dv_bai.can_nhac(db), dv_web_hen.can_bao(db)
    vao, giao, nhan_bai = ng.co('lich-noi-dung'), set(ng.co('hm_giao')), set()
    for u in vao:  # bài chờ duyệt thì nhắc người duyệt, còn lại nhắc người viết; người lập kế hoạch được nhắc mọi bài
        ql, d = u in giao, u in duyet
        cua = [b['id'] for b in sap if ql or b['viet_id'] == u or b['tt'] == dv_bai.CHO and d]
        tre_bai = [b['id'] for b in qua if ql or b['viet_id'] == u]
        if cua:
            ds.append(bao_tin.mo('dv_bai', 'dv_bai', [u], cua, f'{len(cua)} bài sắp tới ngày đăng mà chưa duyệt', f'Còn không quá {dv_bai.NHAC} ngày, hoặc đã quá ngày.', '#lich-noi-dung?tt=gap', 'Xem', 24 * 60))
        if tre_bai:
            ds.append(bao_tin.mo('dv_bai_dang', 'dv_bai', [u], tre_bai, f'{len(tre_bai)} bài tới ngày mà chưa ghi đã đăng', 'Đăng rồi thì dán link bài vào.', '#lich-noi-dung?tt=tre', 'Xem', 24 * 60))
        if cua_web := [b['id'] for b in web if ql or b['viet_id'] == u]:
            ds.append(bao_tin.mo('dv_web_hen', 'dv_bai', [u], cua_web, f'{len(cua_web)} bài quá giờ hẹn mà chưa lên website', 'CRM đã tự kiểm nhiều lần. Mở bài để xem và bấm Đăng ngay nếu cần.', f'#website?tab=bai&bai={cua_web[0]}' if len(cua_web) == 1 else '#website?tab=bai&tt=hen', 'Xem bài', 4 * 60))
        nhan_bai.add(u)
    rr = {}
    for i, u in db.execute("SELECT id,xl_id FROM dv_rr WHERE bo=0 AND tt<2 AND xl_id IS NOT NULL AND han<>'' AND han<=?", (nay,)):
        rr.setdefault(u, []).append(i)
    for u, ids in rr.items():
        if u in ng.q:
            ds.append(bao_tin.mo('dv_rr', 'dv_rr', [u], ids, f'{len(ids)} rủi ro, vấn đề tới hạn xử lý', '', '#rui-ro?tt=den', 'Xem', 24 * 60))
    tro_ly = dv_tc_luot.tin(db, ng) + dv_tc_chuoi.tin(db, ng)
    hop_tac, bct = list(_hop_tac(db, ng)), dv_bct.tin(db, ng) + dv_chia_lai.tin(db, ng)
    ds += [t for _, t in hop_tac] + dv_bh.tin(db, ng) + tro_ly + bct
    cuoi, trao_doi = dv_trao_doi.moi(db, (moc or {}).get('td'), ng)
    return {'moc': {'td': cuoi}, 'tin': ds, 'su_kien': trao_doi, 'dau_ngay': [], 'nhan': {'dv_duyet': sorted({*duyet, *(u for t in bct for u in t['ai'])}), 'dv_khach': ng.co('hm_khach'), 'dv_tre': ng.co('hm_giao'), 'dv_vuong': sorted({*ng.co('hm_giao'), *(t['ai'][0] for t in nho)}), 'dv_bai': sorted(nhan_bai), 'dv_rr': sorted({*rr, *(u for u, _ in hop_tac)}), 'dv_cung': sorted({t['ai'][0] for t in cung + trao_doi}), 'dv_bh': ng.co('tri-thuc'), 'dv_tc': ng.co('lich-noi-dung'), 'tom_tat': ng.co('xem_het')}, 'hong': [], 'luc': bay_gio()}
