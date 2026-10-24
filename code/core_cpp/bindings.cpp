// Adım 18 — pybind11 bağlaması: fastxai::KDTree → Python modülü "_kdtree_cpp".
//
// Spec §3.2: girişler py::array_t<float, c_style | forcecast> olarak alınır. Dizi zaten bitişik float32
// ise kopya YAPILMAZ (bellek doğrudan okunur); değilse pybind11 bir kez dönüştürür. Python sarmalayıcısı
// (app/core/kdtree_cpp.py) diziyi önceden float32 + bitişik yapar.
// Toplu sorguda Python'un GIL kilidi bırakılır: hesap sırasında diğer Python iş parçacıkları çalışabilir.
#include <pybind11/functional.h>
#include <pybind11/numpy.h>
#include <pybind11/pybind11.h>

#include <stdexcept>

#include "kd_tree.h"
#include "threshold_optimizer.h"

namespace py = pybind11;
using fastxai::KDTree;
using FloatArray = py::array_t<float, py::array::c_style | py::array::forcecast>;

static KDTree* make_tree(const FloatArray& points, std::size_t leaf_size) {
    if (points.ndim() != 2) throw std::invalid_argument("points (n, d) olmalı");
    if (leaf_size == 0) throw std::invalid_argument("leaf_size >= 1 olmalı");
    const auto n = static_cast<std::size_t>(points.shape(0));
    const auto d = static_cast<std::size_t>(points.shape(1));
    return new KDTree(points.data(), n, d, leaf_size);
}

PYBIND11_MODULE(_kdtree_cpp, m) {
    m.doc() = "Fast-XAI C++ KD-Tree (adım 18; K13 motor sözleşmesi) + golden-section (adım 20)";

    py::class_<KDTree>(m, "KDTree")
        .def(py::init(&make_tree), py::arg("points"), py::arg("leaf_size") = 32)
        .def(
            "nearest",
            [](const KDTree& t, const FloatArray& q, double threshold_squared, double epsilon) {
                if (static_cast<std::size_t>(q.size()) != t.dim())
                    throw std::invalid_argument("sorgu boyutu ağaç boyutundan farklı");
                return t.nearest(q.data(), threshold_squared, epsilon);
            },
            py::arg("query"), py::arg("threshold_squared"), py::arg("epsilon") = 0.0)
        .def(
            "nearest_batch",
            [](const KDTree& t, const FloatArray& Q, double threshold_squared, double epsilon) {
                if (Q.ndim() != 2 || static_cast<std::size_t>(Q.shape(1)) != t.dim())
                    throw std::invalid_argument("sorgular (n_q, d) olmalı");
                const auto n_q = static_cast<std::size_t>(Q.shape(0));
                py::array_t<int64_t> idx(static_cast<py::ssize_t>(n_q));
                py::array_t<double> sq(static_cast<py::ssize_t>(n_q));
                const float* qp = Q.data();
                int64_t* ip = idx.mutable_data();
                double* sp = sq.mutable_data();
                {
                    py::gil_scoped_release release;
                    t.nearest_batch(qp, n_q, threshold_squared, epsilon, ip, sp);
                }
                return py::make_tuple(idx, sq);
            },
            py::arg("queries"), py::arg("threshold_squared"), py::arg("epsilon") = 0.0)
        .def("size", &KDTree::size)
        .def_property_readonly("dim", &KDTree::dim)
        .def_property_readonly("leaf_size", &KDTree::leaf_size)
        .def_property_readonly("node_count", &KDTree::node_count)
        .def_property_readonly("max_depth", &KDTree::max_depth)
        .def_property_readonly("memory_bytes", &KDTree::memory_bytes);

    // Adım 20 — golden-section (spec §2.2). loss_fn bir Python çağrılabiliridir (pybind11/functional.h onu
    // std::function'a sarar; çağrı sırasında GIL tutulur). Python'da oluşan hata olduğu gibi yükselir.
    m.def(
        "golden_section_search",
        [](const std::function<double(double)>& loss_fn, double lo, double hi, double tol, int max_iter) {
            const fastxai::GoldenResult r = fastxai::golden_section_search(loss_fn, lo, hi, tol, max_iter);
            py::list evals;
            for (const auto& e : r.evaluations) {
                py::dict row;
                row["eval_index"] = e.eval_index;
                row["iteration"] = e.iteration;
                row["x"] = e.x;
                row["f"] = e.f;
                row["a"] = e.a;
                row["b"] = e.b;
                evals.append(row);
            }
            py::dict out;
            out["x"] = r.x;
            out["a"] = r.a;
            out["b"] = r.b;
            out["n_iterations"] = r.n_iterations;
            out["converged"] = r.converged;
            out["evaluations"] = evals;
            return out;
        },
        py::arg("loss_fn"), py::arg("lo"), py::arg("hi"), py::arg("tol"), py::arg("max_iter"));

    // derleme bilgisi (ölçüm koşullarına yazılır)
    m.attr("compiler") = py::str(
#if defined(__clang__)
        "clang " __clang_version__
#elif defined(__GNUC__)
        "gcc " __VERSION__
#else
        "bilinmiyor"
#endif
    );
#ifdef FASTXAI_BUILD_FLAGS
    m.attr("build_flags") = py::str(FASTXAI_BUILD_FLAGS);
#else
    m.attr("build_flags") = py::str("");
#endif
}
