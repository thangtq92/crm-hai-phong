"""Ưu tiên thấp cho tiến trình phụ (sao lưu, đọc mã, dựng chỉ mục), để nhường máy cho người đang dùng.

Windows đặt được ngay lúc mở: thêm **MO vào subprocess.Popen. Linux thì chính tiến trình phụ gọi nhuong() ở câu đầu tiên khi chạy.
Không dùng preexec_fn: Trung tâm chạy nhiều luồng, tiến trình con có thể kẹt mãi ở một khóa của SQLite và giữ luôn cổng mạng.
Không nạp gì của CRM, vì tiến trình phụ có lúc chạy thẳng tệp, có lúc chạy theo gói."""
import os

MO = {'creationflags': 0x08004000} if os.name == 'nt' else {}  # không mở cửa sổ, ưu tiên dưới mức thường
MUC = 15


def nhuong():
    """Hạ ưu tiên của chính tiến trình đang chạy. Windows đã đặt lúc mở nên bỏ qua."""
    if os.name != 'nt':
        os.nice(MUC)
