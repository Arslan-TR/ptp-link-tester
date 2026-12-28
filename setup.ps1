# PtP Link Tester - ortam denetimi ve baslatici / environment check and launcher
#
#   BASLAT-START.bat                 ortami denetler, eksikse hazirlar, arayuzu acar
#   BASLAT-START.bat --check         yalnizca denetler (hicbir sey indirmez, acmaz)
#   BASLAT-START.bat --yes           eksik Python'u sormadan indirir
#   BASLAT-START.bat --mode client   komut satiri aracini bu secenekle calistirir
#
# Python yoksa python.org'daki resmi tasinabilir paket bu klasorun icindeki "runtime"
# klasorune acilir. Sisteme kurulum yapilmaz, yonetici izni gerekmez, PATH degismez.
# Silmek icin klasoru silmek yeterlidir.

$ErrorActionPreference = 'Stop'
$PyVersion = '3.13.17'
$PyUrl = "https://www.python.org/ftp/python/$PyVersion/python-$PyVersion-amd64.zip"
$PySha256 = 'b26ca4b4ee51e157836049934d2b8eabd55939be296f3130254251b6df96ec2f'
$PyDrop = 'Doc', 'include', 'libs', 'Lib\site-packages', 'Lib\ensurepip', 'Lib\idlelib', 'Lib\venv', 'Lib\pydoc_data', 'Lib\test'

$Here = $PSScriptRoot
$Runtime = Join-Path $Here 'runtime'
$Tr = (Get-UICulture).TwoLetterISOLanguageName -eq 'tr'
$Rest = @($args)
$i = [array]::IndexOf($Rest, '--lang')
if ($i -ge 0 -and $i + 1 -lt $Rest.Count -and $Rest[$i + 1] -in 'tr', 'en') { $Tr = $Rest[$i + 1] -eq 'tr' }
$Check = $Rest -contains '--check'
$Yes = $Rest -contains '--yes'
$Rest = @($Rest | Where-Object { $_ -notin '--check', '--yes' })

try { [Console]::OutputEncoding = New-Object Text.UTF8Encoding $false } catch {}
# Python Install Manager bu denetim sirasinda kendiliginden bir sey kurmasin
$env:PYTHON_MANAGER_AUTOMATIC_INSTALL = 'false'

function Say([string]$t, [string]$e) { if ($Tr) { $t } else { $e } }
function Show([string]$mark, [string]$color, [string]$text) {
    Write-Host "  [$mark] " -ForegroundColor $color -NoNewline
    Write-Host $text
}

# (Yol base64 ile alinir: Turkce harfli klasorler konsol kodlamasindan etkilenmesin)
# Python 3.8+ ve tkinter gercekten calisiyor mu? Calisiyorsa @{Exe; Version}, yoksa $null
function Test-Python([string]$exe, [string[]]$pre = @()) {
    try {
        $code = "import sys,tkinter,base64;tkinter.Tcl();assert sys.version_info>=(3,8);print('PTPOK|%d.%d.%d|'%sys.version_info[:3]+base64.b64encode(sys.executable.encode('utf-8')).decode())"
        $ErrorActionPreference = 'Continue'
        $out = & $exe @pre -I -c $code 2>$null | Where-Object { $_ -like 'PTPOK|*' } | Select-Object -First 1
        if ($out) { $p = $out.Split('|', 3); return @{ Version = $p[1]; Exe = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($p[2])) } }
    } catch {}
    return $null
}

function Find-Python {
    $local = Join-Path $Runtime 'python.exe'
    if (Test-Path $local) { $r = Test-Python $local; if ($r) { return $r } }
    foreach ($c in @(Get-Command py.exe -CommandType Application -ErrorAction SilentlyContinue)) {
        $r = Test-Python $c.Source @('-3'); if ($r) { return $r }
    }
    foreach ($c in @(Get-Command python.exe -CommandType Application -All -ErrorAction SilentlyContinue)) {
        $r = Test-Python $c.Source; if ($r) { return $r }
    }
    foreach ($k in 'HKCU:\Software\Python\PythonCore\*\InstallPath', 'HKLM:\Software\Python\PythonCore\*\InstallPath') {
        foreach ($it in @(Get-Item $k -ErrorAction SilentlyContinue)) {
            $exe = Join-Path ([string]$it.GetValue('')) 'python.exe'
            if (Test-Path $exe) { $r = Test-Python $exe; if ($r) { return $r } }
        }
    }
    return $null
}

function Install-Runtime {
    $tmp = Join-Path $Here 'runtime.tmp'
    $zip = Join-Path $Here 'python.zip.tmp'
    try {
        if (Test-Path $tmp) { Remove-Item $tmp -Recurse -Force }
        Write-Host (Say "  Indiriliyor: $PyUrl" "  Downloading: $PyUrl")
        $curl = Join-Path $env:SystemRoot 'System32\curl.exe'
        if (Test-Path $curl) {
            & $curl '--fail' '--location' '--proto' '=https' '--proto-redir' '=https' '--connect-timeout' '15' '-#' '-o' $zip $PyUrl
            if ($LASTEXITCODE -ne 0) { throw (Say "Indirme basarisiz (curl $LASTEXITCODE)." "Download failed (curl $LASTEXITCODE).") }
        } else {
            [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
            $ProgressPreference = 'SilentlyContinue'
            Invoke-WebRequest $PyUrl -OutFile $zip -UseBasicParsing
        }
        if ((Get-FileHash $zip -Algorithm SHA256).Hash -ne $PySha256) {
            throw (Say 'Indirilen dosya beklenen dosya degil (SHA-256 uyusmuyor); kullanilmadi.' 'The downloaded file is not the expected one (SHA-256 mismatch); it was not used.')
        }
        Write-Host (Say '  Dosya dogrulandi, aciliyor...' '  File verified, extracting...')
        Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem
        $skip = @($PyDrop | ForEach-Object { $_.Replace('\', '/') + '/' })
        $za = [IO.Compression.ZipFile]::OpenRead($zip)
        try {
            foreach ($en in $za.Entries) {
                $n = $en.FullName
                if ($n.EndsWith('/') -or $n.Contains('..') -or @($skip | Where-Object { $n.StartsWith($_) })) { continue }
                $to = Join-Path $tmp $n.Replace('/', '\')
                [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($to))
                [IO.Compression.ZipFileExtensions]::ExtractToFile($en, $to)
            }
        } finally { $za.Dispose() }
        if (-not (Test-Python (Join-Path $tmp 'python.exe'))) { throw (Say 'Python paketi bu bilgisayarda calismadi.' 'The Python package does not run on this computer.') }
        if (Test-Path $Runtime) { Remove-Item $Runtime -Recurse -Force }
        Move-Item $tmp $Runtime
    } finally {
        foreach ($q in $zip, $tmp) { if (Test-Path $q) { Remove-Item $q -Recurse -Force -ErrorAction SilentlyContinue } }
    }
}

function Test-Port([int]$port, [string]$proto) {
    $type = if ($proto -eq 'TCP') { [Net.Sockets.SocketType]::Stream } else { [Net.Sockets.SocketType]::Dgram }
    $s = New-Object Net.Sockets.Socket ([Net.Sockets.AddressFamily]::InterNetwork), $type, ([Net.Sockets.ProtocolType]$proto)
    try { $s.Bind((New-Object Net.IPEndPoint ([Net.IPAddress]::Any), $port)); return $true } catch { return $false } finally { $s.Close() }
}

Write-Host ''
Write-Host (Say 'PtP Link Tester - ortam denetimi' 'PtP Link Tester - environment check') -ForegroundColor Cyan

Set-Location -LiteralPath $Here   # baslatildigi klasordeki dosyalar Python'a karismasin

# 1) Program dosyalari
$missing = @('ptp_link_test.py', 'ptp_gui.pyw' | Where-Object { -not (Test-Path (Join-Path $Here $_)) })
if ($missing) {
    Show 'X' Red ((Say 'Eksik dosya: ' 'Missing file: ') + ($missing -join ', '))
    Write-Host (Say '      ZIP dosyasinin tamamini bir klasore cikarip oradan baslatin.' '      Extract the whole ZIP file to a folder and start from there.')
    exit 1
}
Show 'OK' Green (Say 'Program dosyalari' 'Program files')

# 2) Python + tkinter
$py = Find-Python
if (-not $py) {
    Show '!' Yellow (Say 'Uygun Python yok (3.8 veya ustu, tkinter ile)' 'No suitable Python (3.8 or newer, with tkinter)')
    if ($Check) { exit 1 }
    if (-not [Environment]::Is64BitOperatingSystem) {
        Show 'X' Red (Say '32 bit Windows icin Python 3.8+ surumunu python.org adresinden elle kurun.' 'On 32-bit Windows, install Python 3.8+ from python.org by hand.')
        exit 1
    }
    Write-Host (Say "      Python $PyVersion bu klasore indirilebilir (python.org, ~35 MB). Sisteme kurulmaz." "      Python $PyVersion can be downloaded into this folder (python.org, ~35 MB). Nothing is installed on the system.")
    if (-not $Yes) {
        $a = Read-Host (Say '      Indirilsin mi? [E/h]' '      Download it? [Y/n]')
        if ($a -and $a -notmatch '^\s*[eEyY]') { exit 1 }
    }
    try { Install-Runtime } catch {
        Show 'X' Red $_.Exception.Message
        Write-Host (Say '      Internet yoksa icinde Python bulunan "offline" paketi kullanin.' '      Without internet, use the "offline" package that already contains Python.')
        exit 1
    }
    $py = Find-Python
    if (-not $py) { Show 'X' Red (Say 'Python hazirlanamadi.' 'Could not set up Python.'); exit 1 }
}
$from = if ($py.Exe.StartsWith($Runtime + '\', 'OrdinalIgnoreCase')) { Say 'bu klasordeki' 'in this folder' } else { Say 'sistemdeki' 'on this system' }
Show 'OK' Green "Python $($py.Version) + tkinter ($from)"

# 3) Portlar ve guvenlik duvari (yalnizca bilgi)
if ((Test-Port 52010 TCP) -and (Test-Port 52010 UDP)) { Show 'OK' Green (Say 'Port 52010 bos' 'Port 52010 is free') }
else { Show '!' Yellow (Say 'Port 52010 dolu: program zaten acik olabilir ya da Windows portu ayirmis olabilir. Gerekirse iki bilgisayarda da ayni baska portu secin.' 'Port 52010 is taken: the program may already be open, or Windows may have reserved it. If needed, choose the same other port on both computers.') }
& "$env:SystemRoot\System32\netsh.exe" advfirewall firewall show rule name="PtP Link Tester" *> $null
if ($LASTEXITCODE -eq 0) { Show 'OK' Green (Say 'Guvenlik duvari izni var' 'Firewall permission is set') }
else { Show 'i' Cyan (Say 'Guvenlik duvari izni yok: arayuzde "Guvenlik Duvari Izni" butonuna bir kez basin.' 'No firewall permission yet: press "Allow in Firewall" once in the window.') }

if ($Check) { Write-Host ''; Write-Host (Say '  Ortam hazir.' '  Environment is ready.') -ForegroundColor Green; exit 0 }

# 4) Baslat
if ($Rest.Count) {
    Write-Host ''
    & $py.Exe -E -s (Join-Path $Here 'ptp_link_test.py') @Rest
    exit $LASTEXITCODE
}
Write-Host ''
Write-Host (Say '  Arayuz aciliyor...' '  Opening the window...')
$w = Join-Path (Split-Path $py.Exe) 'pythonw.exe'
if (-not (Test-Path $w)) { $w = $py.Exe }
$proc = Start-Process $w -ArgumentList '-E', '-s', ('"' + (Join-Path $Here 'ptp_gui.pyw') + '"') -WorkingDirectory $Here -PassThru
if ($proc.WaitForExit(2500) -and $proc.ExitCode -ne 0) {
    Show 'X' Red (Say "Arayuz acilamadi (kod $($proc.ExitCode))." "The window could not be opened (code $($proc.ExitCode)).")
    exit 1
}
exit 0
