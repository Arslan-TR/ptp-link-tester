#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Release paketlerini olusturur / builds the release packages.

    python tools/build_release.py <python-X.Y.Z-amd64.zip> <cikti klasoru>

Python paketi setup.ps1 icindeki surum ve SHA-256 ile dogrulanir.
"""
import hashlib
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = ["BASLAT-START.bat", "setup.ps1", "ptp_gui.pyw", "ptp_link_test.py", "README.md", "README.tr.md",
         "IKINCI_BILGISAYAR.md", "SECOND_PC.md", "LICENSE"]
for d, _, names in sorted(os.walk(os.path.join(ROOT, "assets"))):
    FILES += [os.path.relpath(os.path.join(d, n), ROOT).replace("\\", "/") for n in sorted(names) if n.endswith((".png", ".svg"))]
TOP = "PtP-Link-Tester/"


def read(name):
    with open(os.path.join(ROOT, name), "rb") as fh:
        return fh.read()


def sha256(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def add(z, name, data):
    info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))   # ayni girdiden ayni paket ciksin
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    z.writestr(info, data, compresslevel=9)


def main(pyzip, out):
    setup = read("setup.ps1").decode("utf-8-sig")
    pyver = re.search(r"\$PyVersion = '([^']+)'", setup).group(1)
    want = re.search(r"\$PySha256 = '([0-9a-f]{64})'", setup).group(1)
    drop = re.findall(r"'([^']+)'", re.search(r"\$PyDrop = (.+)", setup).group(1))
    drop = tuple(d.replace("\\", "/") + "/" for d in drop)
    if sha256(pyzip) != want:
        sys.exit("Python paketinin SHA-256 degeri setup.ps1 ile uyusmuyor")
    ver = re.search(rb'^VERSION = "([^"]+)"', read("ptp_link_test.py"), re.M).group(1).decode()
    os.makedirs(out, exist_ok=True)
    made = []
    for kind in ("", "-offline-win64"):
        path = os.path.join(out, "PtP-Link-Tester-%s%s.zip" % (ver, kind))
        with zipfile.ZipFile(path, "w") as z:
            for f in FILES:
                add(z, TOP + f, read(f))
            if kind:
                with zipfile.ZipFile(pyzip) as src:
                    for n in src.namelist():
                        if n.endswith("/") or n.startswith(drop) or "/__pycache__/" in n:
                            continue
                        add(z, TOP + "runtime/" + n, src.read(n))
        made.append(path)
        print("%-46s %6.1f MB" % (os.path.basename(path), os.path.getsize(path) / 1024 ** 2))
    with open(os.path.join(out, "SHA256SUMS.txt"), "w", newline="\n") as fh:
        for p in made:
            fh.write("%s  %s\n" % (sha256(p), os.path.basename(p)))
    print("Python %s dahil" % pyver)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
