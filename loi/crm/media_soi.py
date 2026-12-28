"""Phòng Media: chấm bảng phân cảnh trước khi đưa duyệt. Mỗi lỗi nói rõ cảnh nào, sai gì, sửa ra sao.

Máy chỉ bắt được lỗi đếm được. Đạt điểm cao không có nghĩa là video hay: người duyệt vẫn phải xem.
Mọi mức trong MUC là mức tự đặt, rút từ các skill làm video công ty đang dùng, chưa đo bằng kết quả quảng cáo của dự án.
"""
import re

from . import marketing
from .media_chang import CHANG, chang
from .media_chu import am_tiet, mau_tu, nhom_dau, tach_cau, trung
from .media_nghe import KENH, KHO, LUU_Y, nap_rieng, nganh_cua, so
from .media_nghe import lieu as lieu_co

__all__ = ['CHANG', 'MUC', 'am_tiet', 'cham', 'chang', 'gon']
gon = marketing._gon
MUC = dict(doc_cham=1.5, doc_vua=4.0, doc_nhanh=4.8,  # âm tiết mỗi giây: dưới 1,5 thưa, tới 4 dễ nghe, trên 4,8 nghe không kịp
           moc_giay=3, moc_am_tiet=15,  # câu móc nói trong khoảng 3 giây, không quá 15 âm tiết
           chu_canh=14, chu_giay=3,  # chữ trên màn: tối đa 14 chữ một cảnh, và mỗi giây đọc được 3 chữ
           hinh_doc=(6, 10), hinh_ngang=(12, 20),  # một cú máy dài hơn mức đầu thì nhắc, hơn mức sau thì cần sửa
           che=15, trung=7, lech=.15,  # vùng dưới bị che từ 15% thì soi chữ sát đáy; trùng 7 chữ liền với mẫu; lệch 15% thời lượng
           tru=dict(do=18, cam=8, nhac=2), tran_do=69)  # điểm trừ mỗi loại lỗi; còn lỗi đỏ thì không quá 69 điểm
_CHAO = re.compile(r'^\W*(?:xin (?:kính )?chào|(?:mình|em|tôi) (?:là|tên)|hello|hi |chào (?:mừng|các|cả|mọi|anh|chị|bạn|quý)|hôm nay (?:mình|em|tôi|chúng)|kính thưa)')
_HOI = mau_tu('vì sao,tại sao,sao lại,có phải,bao nhiêu,bao lâu,làm sao,thế nào,có nên,có biết,ai cũng,ai đang,ai hay,đừng,ngừng,dừng lại,tưởng,hóa ra,thật ra,ai ngờ,không phải,nhưng,sai lầm,chưa ai,ít ai,bí mật,sự thật,'
              'lần đầu,cuối cùng,mãi mới,nếu bạn,nếu chị,chị nào,mẹ nào,nhà nào,anh em nào,bên nào,ước gì,giá mà,chỉ cần,xem này,nhìn này,coi này'.split(','))
_CHUNG = mau_tu('kiểm nghiệm,chứng nhận,chứng chỉ,biên bản,nghiệm thu,hồ sơ,công bố,thử tải,thử nghiệm,đo được,bấm giờ,cảm nhận,khách kể,khách nói,học viên kể,đánh giá,trước và sau,so sánh,bảo hành,hóa đơn,giấy phép,phiếu'.split(','))
_MOI = {'nhắn tin': 'nhắn,inbox,ib,gửi tin,gửi số đo,gửi ảnh,bình luận,để lại câu hỏi,comment,chat', 'mua hàng': 'đặt mua,đặt hàng,đặt ngay,mua ngay,mua hàng,thêm vào giỏ,chốt đơn,bấm mua,giỏ hàng,đặt bàn,đặt món',
        'để lại thông tin': 'đăng ký,để lại số,để lại thông tin,nhận tư vấn,dùng thử,gửi yêu cầu,trao đổi với,liên hệ,đặt lịch,hẹn lịch,hẹn giờ,giữ chỗ,nhận tài liệu,nhận bảng,gửi bản vẽ,gọi', 'theo dõi': 'theo dõi,follow,đón xem,tập sau',
        'xem, lưu': 'lưu lại,lưu video,xem thêm,xem hướng dẫn,ghé,vào trang,bấm vào,link'}
_MOI = {k: mau_tu(v.split(',')) for k, v in _MOI.items()}
_HOP_MOI = {'tin_nhan': ('nhắn tin', 'để lại thông tin'), 'don_hang': ('mua hàng', 'nhắn tin'), 'khach_dn': ('để lại thông tin', 'nhắn tin')}
_NHAT = mau_tu('tốt nhất,rẻ nhất,đẹp nhất,bền nhất,nhanh nhất,hiệu quả nhất,số 1,số một,duy nhất,hàng đầu,vượt trội,tuyệt đối,đỉnh cao,không đối thủ'.split(','))
_CHE = re.compile(r'(?:sát đáy|dưới cùng|sát mép dưới|mép dưới|góc dưới|góc phải dưới|góc trái dưới|chân màn hình)')
_AI = re.compile(r'(?<!\w)(?:ai (?:tạo|dựng|làm|vẽ)|(?:tạo|dựng|làm|vẽ) bằng ai|cảnh ai|ảnh ai|clip ai)(?!\w)')
_BO_SO = r'(?![\d.,]*\s*(?:giây|phút|bước|cách|điều|lý do|việc|mẹo|lỗi|câu|phần|cảnh|người|nhà|chị|bạn|lần|ngày|tuần|tháng|giờ|h|d|x|:|/))'
_SO = re.compile(r'(?<![\w.,:/])\d+(?:[.,]\d+)*(?!\w)' + _BO_SO)
_THAY = [(('trị', 'chữa', 'dứt điểm', 'khỏi'), 'Đổi sang việc sản phẩm hỗ trợ được theo hồ sơ công bố, kèm điều kiện dùng đều. Không hứa khỏi'), (('mọc', 'kích'), 'Đổi sang mức được phép nói trong hồ sơ công bố của sản phẩm'),
         (('không hóa chất', 'không sulfate', '100%', 'thuần'), 'Chỉ nêu đúng thứ có hoặc không có trong bảng thành phần, kèm giấy kiểm nghiệm'), (('an toàn', 'tác dụng phụ'), 'Đổi thành lời khuyên thử trên vùng nhỏ trước, hỏi bác sĩ khi cần'),
         (('cam kết', 'hoàn tiền'), 'Ghi đúng điều kiện đổi trả đang áp dụng')]


def _phay(x):
    return f'{x:.1f}'.replace('.', ',').removesuffix(',0')


def _sua_cam(cau):
    return next((s for tu, s in _THAY if any(t in gon(cau) for t in tu)), 'Bỏ cụm này, thay bằng một chi tiết người xem nhìn thấy được trên hình')


def _don(c):
    """Một cảnh với đủ khóa, chữ sạch khoảng trắng."""
    d = {k: str(c.get(k) or '').strip() for k in ('hinh', 'loi', 'chu', 'am', 'lieu', 'vai', 'vi_tri')}
    d['tu'], d['den'] = so(c.get('tu')) or 0, so(c.get('den')) or 0
    d['dai'], d['at'] = max(.1, d['den'] - d['tu']), am_tiet(d['loi'])
    return d


def cham(canh, bai, cam, mau_loi=()):
    """{diem, dat, loi:[{khoa, muc, canh, chu, sua}], so:{giay, am_tiet, toc_do}}. canh trong lỗi đếm từ 1; 0 là cả kịch bản."""
    ds, loi = [_don(c) for c in canh or [] if isinstance(c, dict)], []
    them = lambda khoa, muc, i, chu, sua: loi.append(dict(khoa=khoa, muc=muc, canh=i, chu=chu, sua=sua))
    if not any(c['loi'] or c['chu'] or c['hinh'] for c in ds):
        them('trong', 'do', 0, 'Kịch bản chưa có nội dung', 'Viết hình, lời, chữ cho từng cảnh, hoặc bấm soạn lệnh để Claude viết bản đầu')
        return dict(diem=0, dat=False, loi=loi, so=dict(giay=0, am_tiet=0, toc_do=0))
    kenh, luu_y = KENH.get(bai.get('kenh')), LUU_Y[nganh_cua(bai, {'nganh': ''} if bai.get('nganh') else nap_rieng())]
    _tung_canh(ds, bai, kenh, them)
    _mo_dau(ds, bai, luu_y, them)
    _noi_dung(ds, bai, luu_y, them)
    _cau_chu(ds, bai, cam, kenh, mau_loi, them)
    giay = _khung_hinh(ds, bai, kenh, them)
    noi = [c for c in ds if c['at']]
    at, gn = sum(c['at'] for c in noi), sum(c['dai'] for c in noi)
    if at and gn > 8 and at / gn < MUC['doc_cham']:
        them('doc_cham', 'nhac', 0, f'Lời thưa, {_phay(at / gn)} âm tiết mỗi giây', f'Thêm khoảng {round(gn * 2.5 - at)} âm tiết, hoặc rút ngắn còn {round(at / 2.5)} giây, trừ khi cố ý để tiếng thật')
    loi.sort(key=lambda x: (('do', 'cam', 'nhac').index(x['muc']), x['canh']))
    return dict(diem=_diem(loi), dat=not any(x['muc'] == 'do' for x in loi), loi=loi, so=dict(giay=round(giay, 1), am_tiet=at, toc_do=round(at / gn, 1) if gn else 0))


def _diem(loi):
    """Một loại lỗi lặp ở nhiều cảnh thì trừ đủ lần đầu, mỗi lần sau trừ 2, tối đa gấp rưỡi."""
    loai = {}
    for x in loi:
        loai.setdefault((x['khoa'], x['muc']), []).append(x)
    d = 100 - sum(min(MUC['tru'][m] * 1.5, MUC['tru'][m] + 2 * (len(v) - 1)) for (_, m), v in loai.items())
    return max(0, round(min(d, MUC['tran_do']) if any(m == 'do' for _, m in loai) else d))


def _tung_canh(ds, bai, kenh, them):
    doc = (bai.get('kho') or (kenh or {}).get('kho', ['9:16'])[0]) != '16:9'
    nhac, sua = MUC['hinh_doc' if doc else 'hinh_ngang']
    for i, c in enumerate(ds, 1):
        toc = max(0, c['at'] - 1) / c['dai']  # chừa một âm tiết vì lời hay lấn sang cảnh sau
        if toc > MUC['doc_vua']:
            muc = 'do' if toc > MUC['doc_nhanh'] else 'cam'
            them('doc_nhanh', muc, i, f"Lời {c['at']} âm tiết trong {_phay(c['dai'])} giây, {'nghe không kịp' if muc == 'do' else 'hơi gấp'}",
                 f"Cắt còn khoảng {int(c['dai'] * 3.5)} âm tiết, hoặc kéo cảnh dài {_phay(c['at'] / 3.5)} giây")
        n, cho = am_tiet(c['chu']), min(MUC['chu_canh'], int(c['dai'] * MUC['chu_giay']))
        if n > cho:
            them('chu_dai', 'cam', i, f'Chữ trên màn {n} chữ, cảnh này chỉ đọc kịp {cho}', f'Giữ ý chính trong {min(cho, 8)} chữ, phần còn lại để lời nói hoặc chuyển sang cảnh sau')
        if not c['hinh']:
            them('thieu_hinh', 'cam', i, 'Chưa ghi hình ảnh', 'Ghi rõ ai, đang làm gì, ở đâu, cỡ cảnh. Người quay đọc là quay được')
        else:
            cu = len([x for x in re.split(r'[;\n→]|cắt sang|chuyển sang', c['hinh']) if x.strip()])
            moi = c['dai'] / max(1, cu)
            if moi > nhac:
                lien = re.search(r'một cú máy|một cú|không cắt|quay liền|tua nhanh', gon(c['hinh']))
                them('canh_lau', 'cam' if moi > sua and not lien else 'nhac', i, f"Một hình giữ {_phay(moi)} giây", f"Chia thành {max(2, round(c['dai'] / (3 if doc else 6)))} hình, ngăn nhau bằng dấu chấm phẩy: toàn cảnh, cận tay, cận chi tiết")
        if c['vai'] == 'bang_chung' and _AI.search(gon(c['hinh'] + ' ' + c['lieu'])):
            them('bang_chung_ai', 'do', i, 'Cảnh bằng chứng lại dựng bằng AI', 'Thay bằng cảnh quay thật, giấy tờ thật. Cảnh AI chỉ để minh họa')
        che = (kenh or {}).get('vung_an', {})
        if che.get('duoi', 0) >= MUC['che'] and (c['chu'] and c['vi_tri'] == 'duoi' or _CHE.search(gon(c['hinh']))):
            them('vung_che', 'cam', i, f"Chữ đặt sát đáy, {kenh['ten']} che khoảng {che['duoi']}% phía dưới", f"Đưa chữ lên cao hơn {che['duoi']}% tính từ đáy, hoặc đặt ở giữa khung")


def _mo_dau(ds, bai, luu_y, them):
    dau = [c for c in ds if c['tu'] < MUC['moc_giay'] - .05] or ds[:1]
    c, noi = dau[0], ' '.join(c['loi'] + ' ' + c['chu'] for c in dau)
    cau, vi_du = (tach_cau(c['loi']) or [''])[0], (tach_cau(bai.get('noi_dau')) or [''])[0][:80]
    goi = f'Mở bằng đúng lời khách, ví dụ: "{vi_du}"' if vi_du else 'Mở bằng một câu khách hay than, một câu hỏi, hoặc cảnh kết quả'
    if not noi.strip():
        them('moc_trong', 'cam' if c['hinh'] else 'do', 1, 'Ba giây đầu không có lời, không có chữ', goi + '. Nhiều người xem tắt tiếng nên phải có chữ')
        return
    g = gon(noi)
    if _CHAO.search(gon(c['loi'] or c['chu'])) or 'logo' in gon(c['hinh']) and 'không' not in gon(c['hinh']):
        them('moc_chao', 'cam', 1, 'Mở đầu bằng lời chào, tự giới thiệu hoặc logo', 'Bỏ phần này, tên để ở thanh chữ phía dưới. ' + goi)
    elif not ('?' in noi or re.search(r'\d', noi) or _HOI.search(g) or nhom_dau(noi, luu_y['dau']) or _gan(noi, bai.get('noi_dau'))):
        them('moc_nhat', 'cam', 1, 'Ba giây đầu chưa có lý do để dừng lại xem', goi)
    if (n := am_tiet(cau)) > MUC['moc_am_tiet']:
        them('moc_dai', 'nhac', 1, f'Câu mở {n} âm tiết', f"Rút còn {MUC['moc_am_tiet']} âm tiết, bỏ chữ đệm ở đầu câu")
    if c['loi'] and not c['chu']:
        them('moc_khong_chu', 'nhac', 1, 'Câu mở chỉ có tiếng, chưa có chữ trên màn', 'Thêm chữ dưới 8 chữ cho người xem tắt tiếng')


def _gan(a, b):
    """Hai đoạn có chung từ hai từ mang nghĩa trở lên."""
    tu = lambda s: {t for t in re.findall(r'\w+', gon(s)) if len(t) > 2} - {'không', 'nhưng', 'những', 'người', 'được', 'của', 'cho', 'này', 'cũng', 'rất', 'thì', 'khi', 'còn'}
    return len(tu(a) & tu(b)) >= 2


def _noi_dung(ds, bai, luu_y, them):
    het, ca = ds[-1]['den'] or 1, ' '.join(c['loi'] + ' . ' + c['chu'] for c in ds)
    dau = ' . '.join(c['loi'] + ' . ' + c['chu'] for c in ds if c['vai'] in ('mo', 'van_de') or not c['vai'] and c['tu'] < het * .4)
    nhom, de = nhom_dau(dau, luu_y['dau']), nhom_dau(bai.get('noi_dau'), luu_y['dau'])
    if len(nhom) > 1:
        them('nhieu_dau', 'cam' if len(nhom) > 2 else 'nhac', 0, f"Phần đầu nhắc {len(nhom)} nỗi đau: {', '.join(t for _, t in nhom)}", f'Giữ một nỗi đau ({(de or nhom)[0][1]}), mỗi nỗi đau còn lại làm một video riêng')
    if nhom and de and not {i for i, _ in nhom} & {i for i, _ in de}:
        them('lech_dau', 'cam', 0, f'Đề bài nói về "{de[0][1]}" mà kịch bản mở bằng "{nhom[0][1]}"', 'Viết lại phần mở theo nỗi đau của đề bài, để video và chữ quảng cáo nói cùng một chuyện')
    chung = [c for c in ds if c['vai'] == 'bang_chung' and (c['loi'] or c['chu'] or c['hinh'])]
    if not chung and not _CHUNG.search(gon(' '.join([ca, *(c['hinh'] + ' ' + c['lieu'] for c in ds)]))):
        them('thieu_chung', 'cam', 0, 'Chưa có cảnh nào chứng minh', f"Thêm một cảnh bằng chứng. Ngành này khách tin: {luu_y['bang_chung']}")
    nguon = gon(' '.join(str(bai.get(k) or '') for k in ('bang_chung', 'thong_diep', 'san_pham', 'noi_dau', 'khach')))
    la = list(dict.fromkeys(m for c in ds for m in _SO.findall(gon(c['loi'] + ' . ' + c['chu'])) if len(m) < 9 and not re.search(rf'(?<!\d){re.escape(m)}(?!\d)', nguon)))
    if la:
        them('so_la', 'cam', 0, f"Con số chưa thấy trong đề bài: {', '.join(la[:6])}", 'Ghi con số kèm nguồn vào ô Bằng chứng của đề bài. Không có nguồn thì bỏ số')
    cuoi = [c for c in ds if c['vai'] == 'keu_goi' or c['tu'] >= het * .6] or ds[-1:]
    moi = [k for k, m in _MOI.items() if m.search(gon(' . '.join(c['loi'] + ' . ' + c['chu'] for c in cuoi)))]
    hop = _HOP_MOI.get(mt := bai.get('muc_tieu'))
    if not moi:
        them('thieu_moi', 'do' if hop else 'nhac', len(ds), 'Cuối video chưa mời người xem làm gì', f"Thêm một câu mời duy nhất: {({'don_hang': 'đặt mua ở đâu', 'khach_dn': 'gửi yêu cầu gì, cho ai'}).get(mt, 'nhắn điều gì để được trả lời')}")
    elif hop and not set(moi) & set(hop):
        them('moi_lech', 'cam', len(ds), f'Lời mời là {moi[0]}, chưa khớp mục tiêu của video', f'Đổi thành lời mời {hop[0]}')
    if len(moi) > 2:
        them('moi_nhieu', 'nhac', len(ds), f"Mời làm {len(moi)} việc cùng lúc: {', '.join(moi)}", f'Giữ một việc: {(hop or moi)[0]}')
    if bai.get('dang') == 'khach_ke' and 'loi_khach' not in lieu_co(bai):
        them('loi_gia', 'do', 0, 'Dạng khách kể mà đề bài chưa có lời khách thật', 'Xin lời khách thật và đồng ý cho dùng rồi đánh dấu ở Nguyên liệu, hoặc đổi sang dạng khác. Không viết lời hộ khách')


def _cau_chu(ds, bai, cam, kenh, mau_loi, them):
    gia, nen = bai.get('cam_gia', True), (kenh or {}).get('nen', '')
    for i, c in enumerate(ds, 1):
        chu = c['loi'] + ' . ' + c['chu']
        for v in dict.fromkeys([*marketing.soi(chu, cam, 'facebook', gia), *(marketing.soi(c['hinh'], (), '', True) if gia else [])]):
            if v.startswith('Câu cấm'):
                them('cau_cam', 'do', i, v, _sua_cam(v))
            elif 'giá' in v or 'giảm' in v:
                them('gia', 'do', i, f'{v}, dự án không nói giá trong nội dung', 'Bỏ con số. Mời khách nhắn để được báo đúng loại, đúng gói')
            else:
                them('lien_he', 'cam' if nen == 'facebook' else 'nhac', i, f'{v} trong lời hoặc chữ', 'Bỏ khỏi video, để ở phần mô tả, nút nhắn tin hoặc trang của mình')
        if m := _NHAT.search(gon(chu)):
            them('so_nhat', 'cam', i, f'Từ khẳng định hơn hẳn: "{m.group()}"', 'Bỏ, hoặc thay bằng một con số, một giấy tờ chứng minh được')
    mau = [m.get('loi') if isinstance(m, dict) else m for m in mau_loi or ()]
    for i, chu in trung([c['loi'] + ' ' + c['chu'] for c in ds], [m for m in mau if m], MUC['trung'], bai.get('san_pham') or '')[:10]:
        them('trung_mau', 'do', i + 1, f'Trùng nguyên văn mẫu tham khảo: "{chu[:120]}"', 'Giữ ý và vị trí trong bài, viết lại bằng chuyện của khách mình')


def _khung_hinh(ds, bai, kenh, them):
    giay, dat, truoc = ds[-1]['den'] - ds[0]['tu'], so(bai.get('giay')), ds[0]['tu']
    for i, c in enumerate(ds, 1):
        if abs(c['tu'] - truoc) > .3 or c['den'] <= c['tu']:
            them('moc_giay', 'cam', i, 'Mốc giây hở hoặc chồng lên cảnh trước', f'Cho cảnh này bắt đầu ở giây {_phay(truoc)}')
        truoc = c['den']
    if kenh and bai.get('kho') and bai['kho'] not in kenh['kho']:
        them('kho_sai', 'do', 0, f"{kenh['ten']} không hợp khổ {KHO.get(bai['kho'], bai['kho'])}", f"Đổi sang {' hoặc '.join(KHO[k] for k in kenh['kho'])}, bố cục lại từ đầu chứ không cắt hai bên")
    if kenh and not kenh['dai'][0] <= giay <= kenh['dai'][1]:
        them('do_dai', 'cam', 0, f"Dài {_phay(giay)} giây, {kenh['ten']} hợp {kenh['dai'][0]} đến {kenh['dai'][1]} giây", 'Bỏ cảnh trùng ý' if giay > kenh['dai'][1] else 'Thêm cảnh dùng thật hoặc bằng chứng')
    if dat and abs(giay - dat) > max(2, dat * MUC['lech']):
        them('lech_gio', 'cam', 0, f'Kịch bản {_phay(giay)} giây, đề bài đặt {_phay(dat)} giây', 'Chỉnh lại mốc giây, hoặc sửa thời lượng trong đề bài')
    if any(c['loi'] for c in ds) and not any(c['chu'] for c in ds[1:] or ds):
        them('thieu_chu', 'nhac', 0, 'Từ cảnh 2 trở đi chưa có chữ trên màn', 'Mỗi cảnh thêm một cụm 3 đến 8 chữ, hoặc ghi rõ có phụ đề chạy theo lời')
    if any('nhạc' in gon(c['am']) and not re.search(r'không nhạc|có quyền|bản quyền', gon(c['am'])) for c in ds):
        them('nhac_quyen', 'nhac', 0, 'Có nhạc nhưng chưa ghi nguồn', 'Ghi nhạc lấy ở đâu, được dùng để quảng cáo không. Nhạc đang nổi trên ứng dụng thường không được chạy quảng cáo')
    return giay
