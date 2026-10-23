"""Test oturumu hazırlığı.

Adım 18: C++ KD-Tree modülü (app/core/_kdtree_cpp*.so) git'te değil. Yoksa ya da core_cpp/ kaynakları
modülden yeniyse oturum başında bir kez derlenir (CMake; ~10 sn). FASTXAI_USE_CPP=0 iken derlenmez ve C++
testleri atlanır (spec §3.3: C++ olmadan da proje çalışır).

Makinede cmake / C++ derleyicisi yoksa (ortam eksikliği) oturum çökmez: uyarı verilir, FASTXAI_USE_CPP=0
yapılır ve C++ testleri atlanır. Derleme KOD hatası yüzünden başarısız olursa hata olduğu gibi yükseltilir.
"""
import os
import shutil
import warnings


def pytest_configure(config):
    if os.environ.get("FASTXAI_USE_CPP", "1") == "0":
        return
    from app.core import build_cpp
    if not build_cpp.is_stale():
        return
    if shutil.which("cmake") is None or (shutil.which("c++") is None and shutil.which("clang++") is None
                                         and shutil.which("g++") is None):
        warnings.warn("cmake ya da C++ derleyicisi yok: C++ KD-Tree testleri atlanıyor (FASTXAI_USE_CPP=0). "
                      "Kurulum: README → Kurulum.")
        os.environ["FASTXAI_USE_CPP"] = "0"
        return
    build_cpp.build(quiet=True)
