#!/bin/bash
# Cai phan may chu tu lay ban moi tu GitHub. Chay lai duoc nhieu lan. KHONG doi ban CRM dang chay.
# Dung: cai.sh <kho tren GitHub, dang ten/kho>    (thu muc nay kem len.sh, quay-lai.sh, sao-luu-crm)
# Lan dau: in ra khoa CONG KHAI chi doc de dan vao GitHub (Settings, Deploy keys, KHONG tich Allow write access), roi chay lai lenh nay.
# Go bo: systemctl disable --now tu-len-crm.path tu-len-crm-xem.timer
set -euo pipefail
KHO=${1:?thieu ten kho}; D=$(cd "$(dirname "$0")" && pwd); N=/var/lib/crm-tu-len; L=/usr/local/lib/crm-tu-len
[[ $KHO =~ ^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$ ]] || { echo "ten kho khong dung"; exit 1; }
for f in tu_len.py tl_chung.py len.sh quay-lai.sh sao-luu-crm; do [ -f "$D/$f" ] || { echo "thieu tep $f"; exit 1; }; done
for l in git curl ssh-keygen runuser flock; do command -v $l >/dev/null || { echo "may chu thieu lenh $l"; exit 1; }; done
[ -f /opt/crm-hai-phong/MA-BAN ] || { echo "ban dang chay chua ghi ma, phai len mot lan bang may cu truoc"; exit 1; }
bash -n "$D/len.sh"; bash -n "$D/quay-lai.sh"
install -d -m 755 -o root -g root $L
install -d -m 711 -o root -g root $N $N/tam
install -d -m 750 -o root -g crm $N/ra
install -d -m 700 -o root -g root $N/khoa-doc
install -d -m 700 -o crm -g crm /var/lib/crm-hai-phong/len-ban
for f in tu_len.py tl_chung.py len.sh quay-lai.sh sao-luu-crm; do install -m 644 -o root -g root "$D/$f" "$L/$f"; done
# Khoa cua chinh GitHub, lay qua HTTPS tu API chinh thuc, de khong bi may gia mao dua ma la
curl -fsS -m 30 https://api.github.com/meta | python3 -I -c 'import json,sys; ds=[k for k in json.load(sys.stdin)["ssh_keys"] if k.startswith("ssh-ed25519 ")]; assert ds; print(*("github.com "+k for k in ds),sep="\n")' > $L/github-known-hosts.moi
mv -f $L/github-known-hosts.moi $L/github-known-hosts; chmod 644 $L/github-known-hosts
K=$N/khoa-doc/github
[ -f $K ] || ssh-keygen -q -t ed25519 -N '' -C crm-may-chu-chi-doc -f $K
[ -d $N/kho.git ] || git init -q --bare $N/kho.git
chmod 700 $N/kho.git
git -C $N/kho.git config core.sshCommand "ssh -i $K -o IdentitiesOnly=yes -o BatchMode=yes -o ConnectTimeout=20 -o StrictHostKeyChecking=yes -o UserKnownHostsFile=$L/github-known-hosts"
git -C $N/kho.git config remote.origin.url "git@github.com:$KHO.git"
if ! git -C $N/kho.git ls-remote -q origin refs/heads/main >/dev/null 2>&1; then
  echo "CHUA DOC DUOC KHO. Dan dong duoi vao GitHub > Settings > Deploy keys (chi doc), roi chay lai lenh nay:"; cat $K.pub; exit 3
fi
cat > /etc/systemd/system/tu-len-crm.service <<'HET'
[Unit]
Description=Dua ban CRM da duyet len
[Service]
Type=oneshot
Environment=TZ=Asia/Ho_Chi_Minh LANG=C.UTF-8 HOME=/root
ExecStart=/usr/bin/python3 -X utf8 -B /usr/local/lib/crm-tu-len/tu_len.py lam
TimeoutStartSec=50min
KillMode=process
HET
cat > /etc/systemd/system/tu-len-crm.path <<'HET'
[Unit]
Description=Cho chu du an duyet ban moi
[Path]
PathExistsGlob=/var/lib/crm-hai-phong/len-ban/*.json
[Install]
WantedBy=multi-user.target
HET
cat > /etc/systemd/system/tu-len-crm-xem.service <<'HET'
[Unit]
Description=Xem ban CRM moi tren GitHub, dang bat tu dua len thi dua len
[Service]
Type=oneshot
Environment=TZ=Asia/Ho_Chi_Minh LANG=C.UTF-8 HOME=/root
ExecStart=/usr/bin/python3 -X utf8 -B /usr/local/lib/crm-tu-len/tu_len.py xem
TimeoutStartSec=50min
KillMode=process
HET
cat > /etc/systemd/system/tu-len-crm-xem.timer <<'HET'
[Unit]
Description=Xem ban CRM moi, 3 phut mot lan
[Timer]
OnBootSec=4min
OnUnitInactiveSec=3min
[Install]
WantedBy=timers.target
HET
systemctl daemon-reload
systemctl start tu-len-crm-xem.service
systemctl enable --now tu-len-crm.path tu-len-crm-xem.timer
cat $N/ra/tinh-trang.json; echo; echo "XONG, ban CRM dang chay giu nguyen. Tu dua len dang TAT, chu du an bat trong CRM: Suc khoe he thong, the Lich su Golive"
