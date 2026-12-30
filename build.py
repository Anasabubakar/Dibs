"""Reproducible ZIP of the Windows experiment. Build with Python 3.12."""
import hashlib
from pathlib import Path
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
VERSION = (ROOT / "VERSION").read_text().strip()
FILES = ("dibs.py", "native.py", "experiment.py", "README.md", "LICENSE", "VERSION",
         "CHANGELOG.md", "Run Dibs.cmd")


def build(destination):
    destination.mkdir(exist_ok=True, parents=True)
    bundle = destination / f"Dibs-{VERSION}-windows.zip"
    with ZipFile(bundle, "w") as archive:
        for name in FILES:
            info = ZipInfo(f"Dibs/{name}")
            info.create_system = 0
            data = (ROOT / name).read_text(encoding="utf-8")
            if name.endswith(".cmd"):
                data = data.replace("\n", "\r\n")
            archive.writestr(info, data.encode("utf-8"))
    digest = hashlib.sha256(bundle.read_bytes()).hexdigest()
    (destination / "SHA256SUMS").write_bytes(f"{digest}  {bundle.name}\n".encode())
    return bundle


if __name__ == "__main__":
    print(build(ROOT / "dist"))
