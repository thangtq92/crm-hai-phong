"""Chat nội bộ: tin nhắn riêng, tin nhắc tên thì báo thêm ở chuông và ra màn hình máy cho người đang không mở CRM."""
from . import thong_bao
from . import trao_doi as T
from . import trao_doi_bao as B


def bao_nhac(x, p, tid, nhac):
    """Người được nhắc tên, người nhận tin riêng mà đang không mở CRM thì có thêm tin ở chuông và trên màn hình máy; người đang mở thì chat tự báo.
    Làm ở luồng riêng: ghi chuông phải chờ khóa ghi, người gửi không cần đợi."""
    B.lam_sau(lambda: _bao_nhac(dict(x.user), p, tid, nhac))


def _bao_nhac(toi, p, tid, nhac):
    mo = set(T.dang_mo())
    if p['kieu'] == 'rieng':
        kia = {int(i) for i in p['cap'].split(':')} - {toi['id']} - mo
        if not kia:
            return
        thong_bao.bao('nhac_ten', kia, f"{toi['ten']} nhắn tin cho bạn", '', f"chat-nb?p={p['id']}&tin={tid}", 'Mở chat', 'Chat nội bộ', gop=f"tc:{p['id']}", nhieu=f"{toi['ten']} gửi {{n}} tin cho bạn")
        return
    ai = set(nhac) - mo
    if ai:
        noi = f"nhóm {p['ten']}" if p['kieu'] == 'nhom' else 'tin nhắn riêng'
        thong_bao.bao('nhac_ten', ai, f"{toi['ten']} nhắc tên bạn trong {noi}", '', f"chat-nb?p={p['id']}&tin={tid}", 'Mở chat', 'Chat nội bộ', gop=f"tc:{p['id']}", nhieu='{n} tin nhắc tên bạn trong ' + noi)
