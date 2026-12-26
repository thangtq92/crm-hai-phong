param([Parameter(Mandatory)][string]$Tep, [Parameter(Mandatory)][string]$Khoa, [string]$Ra, [System.Security.SecureString]$MatKhau)
# Mo mot ban sao luu tai tu Drive ve. Khong can cai them gi tren Windows.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Security
$Tep = (Resolve-Path $Tep).Path; $Khoa = (Resolve-Path $Khoa).Path
if (-not $Ra) { $Ra = $Tep -replace '\.cms$', '' }
if (Test-Path $Ra) { throw "Da co $Ra, khong ghi de." }
if (-not $MatKhau) { $MatKhau = Read-Host 'Mat khau cua khoa mo' -AsSecureString }
$c = New-Object Security.Cryptography.X509Certificates.X509Certificate2($Khoa, $MatKhau)
$e = New-Object Security.Cryptography.Pkcs.EnvelopedCms
$e.Decode([IO.File]::ReadAllBytes($Tep))
$e.Decrypt((New-Object Security.Cryptography.X509Certificates.X509Certificate2Collection($c)))
[IO.File]::WriteAllBytes($Ra, $e.ContentInfo.Content)
Write-Host "Da mo: $Ra"
