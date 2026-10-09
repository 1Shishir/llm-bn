# Drop-in replacement for minio/minio:RELEASE.2024-11-07T00-52-20Z (used by Plane).
# MinIO archived its community edition in 2025 and removed the image from Docker Hub
# and quay.io, and dl.min.io now returns 410 Gone. Bitnami's legacy image ships the
# same MinIO release (2024-11-07T00-52-20Z); this mimics the official image's
# interface so Plane's `command: server /export ...` works unchanged.
FROM bitnamilegacy/minio:2024.11.7
USER root
ENTRYPOINT ["/opt/bitnami/minio/bin/minio"]
CMD ["server", "/data"]
