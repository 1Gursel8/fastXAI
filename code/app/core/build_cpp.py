"""Adım 18 — C++ KD-Tree modülünü derler (CMake + pybind11) ve app/core/ altına kopyalar.

    .venv/bin/python -m app.core.build_cpp           # derle (gerekirse yapılandır)
    .venv/bin/python -m app.core.build_cpp --clean   # build/ klasörünü silip baştan derle

Çıktı: app/core/_kdtree_cpp.<platform>.so (git'te değil, .gitignore: *.so, build/). Docker'da (adım 21) aynı
komut kullanılır. Derleme bayrakları core_cpp/CMakeLists.txt içinde (K22: -ffp-contract=off zorunlu).
"""
import shutil
import subprocess
import sys
import sysconfig
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parents[2]
SRC_DIR = CODE_DIR / "core_cpp"
BUILD_DIR = SRC_DIR / "build"
TARGET_DIR = Path(__file__).resolve().parent
MODULE = "_kdtree_cpp"


def module_path() -> Path:
    return TARGET_DIR / f"{MODULE}{sysconfig.get_config_var('EXT_SUFFIX')}"


def build(clean: bool = False, quiet: bool = False, fp_contract: str = "off", build_dir: Path | None = None,
          target: Path | None = None) -> Path:
    """fp_contract / build_dir / target yalnızca adım 18 deneyi için (bayrağın etkisi); varsayılanlar sistemin
    modülünü üretir."""
    import pybind11
    bdir = Path(build_dir) if build_dir else BUILD_DIR
    if clean and bdir.exists():
        shutil.rmtree(bdir)
    cmake = shutil.which("cmake")
    if cmake is None:
        raise SystemExit("cmake bulunamadı (macOS: brew install cmake)")
    out = subprocess.DEVNULL if quiet else None
    subprocess.run([cmake, "-S", str(SRC_DIR), "-B", str(bdir), "-DCMAKE_BUILD_TYPE=Release",
                    f"-Dpybind11_DIR={pybind11.get_cmake_dir()}", f"-DPython_EXECUTABLE={sys.executable}",
                    f"-DFASTXAI_FP_CONTRACT={fp_contract}"],
                   check=True, stdout=out)
    subprocess.run([cmake, "--build", str(bdir), "--config", "Release", "-j"], check=True, stdout=out)
    built = sorted(bdir.glob(f"{MODULE}*{sysconfig.get_config_var('EXT_SUFFIX')}"))
    if not built:
        raise SystemExit(f"derleme çıktısı bulunamadı: {bdir}")
    dst = Path(target) if target else module_path()
    shutil.copy2(built[0], dst)
    return dst


def is_stale() -> bool:
    """Modül yok ya da kaynaklardan eski mi?"""
    dst = module_path()
    if not dst.exists():
        return True
    src_mtime = max(p.stat().st_mtime for p in SRC_DIR.rglob("*") if p.is_file() and BUILD_DIR not in p.parents)
    return src_mtime > dst.stat().st_mtime


if __name__ == "__main__":
    print(build(clean="--clean" in sys.argv))
