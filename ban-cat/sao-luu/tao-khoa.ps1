param([Parameter(Mandatory)][string]$ThuMuc, [System.Security.SecureString]$MatKhau)
# Tao cap khoa: khoa-mo.pfx (rieng tu, co mat khau) va khoa-cong-khai.pem (dua len may chu)
$ErrorActionPreference = 'Stop'
$pfx = Join-Path $ThuMuc 'khoa-mo.pfx'; $pem = Join-Path $ThuMuc 'khoa-cong-khai.pem'
if (Test-Path $pfx) { throw "Da co $pfx, khong ghi de." }
while (-not $MatKhau) {
    $a = Read-Host 'Dat mat khau cho khoa mo (it nhat 12 ky tu)' -AsSecureString
    $b = Read-Host 'Go lai mat khau' -AsSecureString
    $x = (New-Object Net.NetworkCredential('', $a)).Password; $y = (New-Object Net.NetworkCredential('', $b)).Password
    if ($x.Length -lt 12) { Write-Host 'Mat khau ngan qua, dat lai.' } elseif ($x -cne $y) { Write-Host 'Hai lan go khac nhau, dat lai.' } else { $MatKhau = $a }
}
New-Item -ItemType Directory -Force $ThuMuc | Out-Null
$c = New-SelfSignedCertificate -Subject 'CN=CRM Hai Phong sao luu' -Type DocumentEncryptionCert -KeyAlgorithm RSA -KeyLength 4096 `
    -Provider 'Microsoft Enhanced RSA and AES Cryptographic Provider' -KeyExportPolicy Exportable -KeyUsage KeyEncipherment, DataEncipherment `
    -NotAfter (Get-Date).AddYears(20) -CertStoreLocation 'Cert:\CurrentUser\My'
try {
    Export-PfxCertificate -Cert $c -FilePath $pfx -Password $MatKhau | Out-Null
    $b64 = [Convert]::ToBase64String($c.RawData, 'InsertLineBreaks') -replace "`r", ''
    [IO.File]::WriteAllText($pem, "-----BEGIN CERTIFICATE-----`n$b64`n-----END CERTIFICATE-----`n")
}
finally { Remove-Item "Cert:\CurrentUser\My\$($c.Thumbprint)" -DeleteKey }
Write-Host "Da tao khoa: $pfx"
