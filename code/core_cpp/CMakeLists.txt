# Adım 18 — C++ KD-Tree modülü (pybind11); adım 20'de golden-section eklendi. Derleme: .venv/bin/python -m app.core.build_cpp
# (komut bu dosyayla core_cpp/build/ altında derler ve modülü app/core/ altına kopyalar).
cmake_minimum_required(VERSION 3.18)
project(fastxai_kdtree LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()

# pybind11'in yeri build_cpp tarafından verilir (python -m pybind11 --cmakedir)
find_package(Python COMPONENTS Interpreter Development.Module REQUIRED)
find_package(pybind11 CONFIG REQUIRED)

# Derleme bayrakları (K22):
#   -O3                : en iyileştirme
#   -ffp-contract=off  : ZORUNLU. "s += diff*diff" tek FMA komutuna birleştirilmesin; birleşirse ara sonuç
#                        yuvarlanmaz ve mesafe son hanede Python motorlarından farklı çıkar (K13 paritesi).
#   -fno-fast-math     : işlem sırası ve IEEE davranışı korunur (fast-math toplama sırasını değiştirebilir).
#   -march=native YOK  : modül Docker'da (adım 21, linux/arm64) da aynı biçimde derlenebilsin.
# FASTXAI_FP_CONTRACT yalnızca adım 18 deneyi içindir (benchmark/cpp_check.py: off ↔ derleyici varsayılanı ↔
# fast); çalışan sistemin modülü her zaman "off" ile derlenir. "default" → bayrak verilmez.
set(FASTXAI_FP_CONTRACT "off" CACHE STRING "off | default | on | fast (yalnızca deney)")
if(FASTXAI_FP_CONTRACT STREQUAL "default")
  set(FASTXAI_FLAGS -O3 -fno-fast-math)
else()
  set(FASTXAI_FLAGS -O3 -ffp-contract=${FASTXAI_FP_CONTRACT} -fno-fast-math)
endif()
string(REPLACE ";" " " FASTXAI_FLAGS_STR "${FASTXAI_FLAGS}")

# Adım 20: golden-section eşik optimizasyonu aynı modülde (src/threshold_optimizer.cpp)
pybind11_add_module(_kdtree_cpp bindings.cpp src/kd_tree.cpp src/threshold_optimizer.cpp)
target_include_directories(_kdtree_cpp PRIVATE include)
target_compile_options(_kdtree_cpp PRIVATE ${FASTXAI_FLAGS})
target_compile_definitions(_kdtree_cpp PRIVATE FASTXAI_BUILD_FLAGS="${FASTXAI_FLAGS_STR}")
