# OpenCFD OpenFOAM 2512 runtime image. The image tag is pinned for reproducibility.
FROM opencfd/openfoam-run:2512

ARG DEBIAN_FRONTEND=noninteractive
USER root
RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 ca-certificates \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /work
COPY docker-entrypoint.sh /usr/local/bin/task-entrypoint
RUN chmod 0755 /usr/local/bin/task-entrypoint

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
ENTRYPOINT ["/usr/local/bin/task-entrypoint"]
CMD ["bash"]
