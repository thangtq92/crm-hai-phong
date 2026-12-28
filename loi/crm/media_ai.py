"""Phòng Media, AI làm hộ khi dự án có khóa Claude: phân tích mẫu, viết kịch bản, viết prompt hình. Không có khóa thì mọi bước vẫn làm được bằng cách chép lệnh rồi dán kết quả về.
Dùng lại cổng, bảng giá và khóa của nguon/ai_chat.py. Mỗi lượt: hiện chi phí ước tính trước, kiểm trần trong ngày, chạy nền, không giữ khóa ghi trong lúc chờ mạng."""
import datetime as dt
import json
import logging
import threading

from . import core, media_kb, media_lenh, media_mau
from . import media as M
from .core import Loi, bay_gio, chen, doc_int, hom_nay, nhat_ky, one, sua
from .nguon import ai_chat, luu_khoa

VIEC = {'phan_tich': 'Phân tích mẫu', 'kich_ban': 'Viết kịch bản'}
MAC_DINH = {'model': 'claude-opus-5-6', 'tran_lan': 30, 'tran_usd': 2}  # mức tự đặt, người duyệt đổi trong Cài đặt của màn
RA_TOI_DA = 8000   # token trả lời tối đa một lượt
RA_UOC = 3500      # token trả lời thường gặp, để ước chi phí
CHU_MOT_TOKEN = 2  # tiếng Việt có dấu: khoảng 2 chữ cái một token, tính dư để không báo thấp hơn thật
TREO = 5           # phút: quá mức này mà chưa xong thì coi như hỏng (máy chủ mở lại giữa chừng)


def cai(db):
    r = db.execute("SELECT value FROM settings WHERE key='media_ai'").fetchone()
    return {**MAC_DINH, **(json.loads(r[0]) if r else {})}


def luu_cai(x, b):
    d = dict(model=M.khoa_trong(b.get('model'), ai_chat.MODEL, 'Loại AI', rong=False), tran_lan=doc_int(b.get('tran_lan'), 'Số lượt mỗi ngày', 0, 500), tran_usd=doc_int(b.get('tran_usd'), 'Trần USD mỗi ngày', 0, 100))
    x.db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('media_ai',?)", (json.dumps(d),))
    nhat_ky(x.db, x.user['id'], 'Sửa mức dùng AI phòng Media', f"{d['tran_lan']} lượt, {d['tran_usd']} USD mỗi ngày")


def doi_khoa(x, khoa):
    """Lưu hoặc xóa khóa Claude của dự án. Hỏi thử Claude trước (không tốn tiền), nhả khóa ghi trong lúc chờ."""
    khoa = khoa.strip() if isinstance(khoa, str) else ''
    if khoa and not ai_chat.DANG_KHOA.fullmatch(khoa):
        raise Loi('Khóa Claude bắt đầu bằng sk-ant-. Chép lại cả dòng khóa')
    if khoa:
        model = cai(x.db)['model']
        with core.ngoai_khoa():
            try:
                ai_chat.thu_khoa(khoa, model)
            except ai_chat.LoiAI as e:
                raise Loi(e.msg) from None
    luu_khoa(ai_chat.KHOA, khoa)
    nhat_ky(x.db, x.user['id'], 'Lưu khóa Claude' if khoa else 'Xóa khóa Claude', 'Từ Phòng Media')


def da_dung(db):
    """(số lượt, USD) hôm nay, tính cả lượt đang chạy theo mức ước."""
    r = db.execute("SELECT COUNT(*),COALESCE(SUM(usd),0) FROM md_ai WHERE created>=? AND NOT(tt='hong' AND usd=0)", (hom_nay(),)).fetchone()
    return r[0], round(r[1], 4)


def tinh_trang(db):
    c = cai(db)
    lan, usd = da_dung(db)
    return dict(co=bool(ai_chat.khoa()), model=c['model'], ten_model=ai_chat.MODEL.get(c['model'], ('?',))[0], tran_lan=c['tran_lan'], tran_usd=c['tran_usd'], lan=lan, usd=usd)


# ---------- Soạn, ước tính ----------
def _soan(x, b):
    """(việc, video, mẫu, system, nội dung, khuôn)."""
    viec, db = M.khoa_trong(b.get('viec'), VIEC, 'Việc cần AI làm', rong=False), x.db
    if viec == 'phan_tich':
        m = media_mau.lay_sua(x, b.get('id'))
        bai = dict(nganh=m['nganh'], kho=m['kho'], giay=m['giay'])
        return (viec, None, m, *media_lenh.goi_ai(viec, bai, mau=media_mau.cho_lenh([m]), rieng=M.rieng()))
    v = M.lay_sua(x, b.get('id'))
    if v['buoc'] > M.DKB:
        raise Loi('Kịch bản của video này đã duyệt', 409)
    ds = [k for k in media_kb.cua(db, v['id']) if any(c['loi'] or c['hinh'] for c in k['canh'])]
    return (viec, v, None, *media_lenh.goi_ai(viec, M.bai_dict(v), kb=dict(dang=v['dang'], ban=ds[0]['ban'], canh=ds[0]['canh']) if ds else None, mau=media_mau.cho_lenh(media_mau.cua_bai(db, v['id'])),
                                              ngu_canh=[dict(muc=n['ten'], nd=n['nd'], nguon=n['nguon']) for n in db.execute('SELECT ten,nd,nguon FROM md_ngu_canh WHERE bai_id=? ORDER BY id', (v['id'],))], rieng=M.rieng()))


def _gia(model, vao, ra):
    _, gv, gr, _ = ai_chat.MODEL[model]
    return (vao * gv + ra * gr) / 1e6


def uoc(x, b):
    """Chi phí ước tính của một lượt, hiện trước khi bấm. cao = mức tối đa có thể tốn."""
    viec, _, _, he, nd, khuon = _soan(x, b)
    model, vao = cai(x.db)['model'], (len(he) + len(nd) + len(json.dumps(khuon))) // CHU_MOT_TOKEN
    return dict(viec=viec, usd=round(_gia(model, vao, RA_UOC), 4), cao=round(_gia(model, vao, RA_TOI_DA), 4), **tinh_trang(x.db))


def _don_treo(db):
    cu = (dt.datetime.now() - dt.timedelta(minutes=TREO)).isoformat(timespec='seconds')
    db.execute("UPDATE md_ai SET tt='hong',loi='Lượt này dừng giữa chừng. Bấm làm lại',xong=? WHERE tt='cho' AND created<?", (bay_gio(), cu))


def chay(x, b):
    """{viec, id}: nhận việc, trả {id} để màn hỏi lại kết quả. Vượt trần ngày thì từ chối trước khi gọi ra ngoài."""
    db, khoa = x.db, ai_chat.khoa()
    if not khoa:
        raise Loi('Dự án chưa có khóa Claude. Dùng Chép lệnh, hoặc nhờ người quản lý thêm khóa', 409)
    _don_treo(db)
    viec, v, m, he, nd, khuon = _soan(x, b)
    c = cai(db)
    cao = _gia(c['model'], (len(he) + len(nd) + len(json.dumps(khuon))) // CHU_MOT_TOKEN, RA_TOI_DA)
    lan, usd = da_dung(db)
    if lan >= c['tran_lan'] or usd + cao > c['tran_usd']:
        raise Loi(f"Hôm nay đã dùng {lan} lượt AI, {usd:.2f} USD, chạm trần {c['tran_lan']} lượt hoặc {c['tran_usd']} USD mỗi ngày. Mai làm tiếp, hoặc dùng Chép lệnh".replace('.', ',', 1), 429)
    cot, ma = ('bai_id', v['id']) if v else ('mau_id', m['id'])
    if db.execute(f"SELECT 1 FROM md_ai WHERE tt='cho' AND viec=? AND {cot}=?", (viec, ma)).fetchone():
        raise Loi('AI đang làm việc này rồi, chờ ít giây', 409)
    i = chen(db, 'md_ai', {'viec': viec, cot: ma, 'model': c['model'], 'usd': round(cao, 4), 'boi': x.user['id'], 'created': bay_gio()})
    than = {'max_tokens': RA_TOI_DA, 'system': he, 'output_config': {'effort': 'low', 'format': {'type': 'json_schema', 'schema': khuon}}, 'messages': [{'role': 'user', 'content': nd}]}
    threading.Thread(target=_nen, args=(i, viec, ma, x.user['id'], khoa, c['model'], than), daemon=True, name='media-ai').start()
    return {'id': i}


def _nen(i, viec, ma, uid, khoa, model, than):
    """Chạy ở luồng riêng: gọi mạng trước, chỉ giữ khóa ghi lúc lưu kết quả."""
    usd, kq, loi = 0, None, ''
    try:
        d = ai_chat.hoi(khoa, model, than)
        usd = ai_chat.tien_usd(model, d.get('usage') or {})
        if d.get('stop_reason') == 'max_tokens':
            raise ai_chat.LoiAI('AI viết dài quá mức cho phép nên bị cắt. Giảm thời lượng hoặc số bản rồi thử lại')
        kq = media_lenh.doc_ai(viec, ''.join(k.get('text', '') for k in d.get('content') or [] if isinstance(k, dict) and k.get('type') == 'text'))
    except (ai_chat.LoiAI, Loi) as e:
        loi = e.msg
    except Exception:  # noqa: BLE001 - luồng nền không được chết lặng, người dùng phải thấy câu báo
        logging.exception('AI phòng Media, việc %s', viec)
        loi = 'AI gặp lỗi khi làm việc này. Bấm làm lại'
    with core.LOCK:
        db = core.db()
        try:
            _ghi(db, i, viec, ma, uid, kq, usd, loi)
            db.commit()
        except Exception:  # noqa: BLE001
            db.rollback()
            logging.exception('Lưu kết quả AI phòng Media')
            sua(db, 'md_ai', i, dict(tt='hong', loi='Chưa lưu được kết quả. Bấm làm lại', usd=usd, xong=bay_gio()))
            db.commit()


def _ghi(db, i, viec, ma, uid, kq, usd, loi):
    if kq is not None:
        try:
            nhan(db, viec, ma, kq, uid)
        except Loi as e:
            loi = e.msg
    sua(db, 'md_ai', i, dict(tt='hong' if loi else 'xong', kq=json.dumps(kq, ensure_ascii=False) if kq is not None else '', loi=loi, usd=round(usd, 5), xong=bay_gio()))


def nhan(db, viec, ma, kq, uid):
    """Đưa kết quả vào đúng chỗ: kịch bản thành các bản mới, phân tích điền chỗ còn trống của mẫu."""
    if viec == 'phan_tich':
        return media_mau.ghi_phan_tich(db, ma, kq)
    v = one(db.execute('SELECT * FROM md_bai WHERE id=? AND bo=0', (ma,)))
    if not v or v['buoc'] > M.DKB:
        raise Loi('Video này không còn ở bước viết kịch bản nên chưa nhận kết quả')
    if v['buoc'] == M.DE:
        from . import media_bai
        v = media_bai.sang_kich_ban(db, v, uid)
    so = media_kb.tu_ket_qua(db, v, kq['ban'], uid)
    if not so:
        raise Loi('Video đã đủ số bản kịch bản. Xóa bớt bản nháp rồi làm lại')
    M.nk(db, v['id'], uid, f'Nhận {so} bản kịch bản từ Claude')
    return so


def dan(x, b):
    """{viec, id, chu}: người dùng chép lệnh sang Claude rồi dán kết quả về. Kiểm đúng một khuôn với đường có khóa. Trả {luu_y, can_hoi}."""
    viec = M.khoa_trong(b.get('viec'), VIEC, 'Việc', rong=False)
    ma = (media_mau.lay_sua(x, b.get('id')) if viec == 'phan_tich' else M.lay_sua(x, b.get('id')))['id']
    chu = b.get('chu') if isinstance(b.get('chu'), str) else ''
    if not chu.strip():
        raise Loi('Dán nội dung Claude trả về vào ô')
    kq = media_lenh.doc_ai(viec, chu[:200_000])
    nhan(x.db, viec, ma, kq, x.user['id'])
    return {k: kq.get(k) or [] for k in ('luu_y', 'can_hoi')}


def xem(x, id_):
    r = one(x.db.execute('SELECT id,viec,bai_id,mau_id,tt,kq,loi,usd,created,boi FROM md_ai WHERE id=?', (doc_int(id_, 'Mã lượt'),)))
    if not r or r['boi'] != x.user['id'] and not x.co(M.DUYET):
        raise Loi('Không có lượt này', 404)
    if r['tt'] == 'cho' and (dt.datetime.now() - dt.datetime.fromisoformat(r['created'])).total_seconds() > TREO * 60:
        r.update(tt='hong', loi='Lượt này dừng giữa chừng. Bấm làm lại')
    kq = json.loads(r.pop('kq') or '{}')
    return {**r, 'luu_y': kq.get('luu_y') or [], 'can_hoi': kq.get('can_hoi') or [], 'tom_tat': kq.get('tom_tat') or ''}
