# Adım 21 — Fast-XAI imajı (API, Celery worker'ları, Beat ve ölçüm konteyneri aynı imajı kullanır).
# Derleme bağlamı code/ klasörüdür:  docker compose build   (code/docker-compose.yml)
#
# Sürümler yerel ortamla aynı tutulur (yerel ↔ Docker karşılaştırması, K23): Python 3.11.15, Redis 7.2.8,
# Python paketleri requirements.lock.txt'ten. C++ KD-Tree modülü imajda Linux'ta (GCC) derlenir; CMakeLists.txt
# -ffp-contract=off bayrağını açıkça verdiği için GCC'nin varsayılanı (fast) devreye girmez (K22). Parite konteynerde
# yeniden denetlenir (cpp_check, pytest).
FROM redis:7.2.8-bookworm AS redis

FROM python:3.11.15-slim-bookworm
RUN apt-get update \
 && apt-get install -y --no-install-recommends build-essential cmake libgomp1 procps \
 && rm -rf /var/lib/apt/lists/*
# Ölçüm konteyneri, yereldeki gibi kendi redis-server süreçlerini açar (app.tasks.redis_local)
COPY --from=redis /usr/local/bin/redis-server /usr/local/bin/redis-cli /usr/local/bin/

WORKDIR /work/code
COPY requirements.lock.txt .
RUN pip install --no-cache-dir -r requirements.lock.txt

COPY . .
RUN python -m app.core.build_cpp --clean \
 && python -c "from app.core import _kdtree_cpp as m; print('C++ modülü:', m.compiler, '|', m.build_flags)"

ENV PYTHONUNBUFFERED=1 \
    FASTXAI_IN_DOCKER=1 \
    MPLCONFIGDIR=/tmp/matplotlib
ENTRYPOINT ["/work/code/docker/entrypoint.sh"]
CMD ["sleep", "infinity"]
