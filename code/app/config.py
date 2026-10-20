"""Merkezi yapılandırma yükleyicisi.

Tüm modüller parametreleri buradan okur; kodda sihirli sayı bulunmaz.
"""
import math
import os
from pathlib import Path

import yaml

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "config.yaml"


class Section:
    """YAML sözlüğüne nokta ile erişim sağlar: config.model.max_depth"""

    def __init__(self, data: dict):
        for key, value in data.items():
            setattr(self, key, Section(value) if isinstance(value, dict) else value)

    def to_dict(self) -> dict:
        return {
            k: v.to_dict() if isinstance(v, Section) else v
            for k, v in self.__dict__.items()
        }


class Config(Section):
    def __init__(self, data: dict, config_dir: Path):
        super().__init__(data)
        self.config_dir = config_dir

    def path(self, key: str) -> Path:
        """paths bölümündeki göreli yolu config dizinine göre mutlak yola çevirir."""
        return (self.config_dir / getattr(self.paths, key)).resolve()

    def threshold_squared(self, kind: str, d: int) -> float:
        """Spec §2.1 — boyuttan bağımsız eşiği d boyutlu kareli eşiğe çevirir.

        dual_threshold=false iken kind'dan bağımsız olarak ortak değer kullanılır.
        """
        if kind not in ("accept", "reject"):
            raise ValueError(f"Geçersiz ağaç türü: {kind}")
        kd = self.kdtree
        if kd.dual_threshold:
            t_norm = getattr(kd, f"threshold_normalized_{kind}")
        else:
            t_norm = kd.threshold_normalized
        threshold_real = t_norm * math.sqrt(d)
        # K9 — eksik (sentinel) ile dolu değer asla eşleşmemeli
        gap = self.normalization.sentinel_gap
        if threshold_real >= gap:
            raise ValueError(
                f"threshold_real={threshold_real:.4f} >= sentinel_gap={gap} "
                f"(t_norm={t_norm}, d={d}): eksik ve dolu değerler eşleşebilir"
            )
        return threshold_real ** 2


def write_variant(config: Config, path: str | os.PathLike) -> Path:
    """config'in (bellekte değiştirilmiş) hâlini YAML olarak yazar; paths mutlak yapılır.

    Alt süreçlere (worker, Beat) değiştirilmiş parametreler FASTXAI_CONFIG ile verilirken kullanılır
    (ör. adım 17 ölçümünde kısaltılmış sevkiyat aralığı ve son tarih). Asıl config.yaml değişmez.
    """
    data = config.to_dict()
    data.pop("config_dir", None)
    data["paths"] = {k: str(config.path(k)) for k in data["paths"]}
    path = Path(path)
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return path


def load_config(path: str | os.PathLike | None = None) -> Config:
    path = Path(path or os.environ.get("FASTXAI_CONFIG", DEFAULT_CONFIG_PATH)).resolve()
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return Config(data, path.parent)
