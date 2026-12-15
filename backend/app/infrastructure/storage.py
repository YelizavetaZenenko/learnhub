"""Файлове сховище. Файли не проходять через API: клієнт завантажує їх
напряму в MinIO за підписаним посиланням (presigned URL)."""
from datetime import timedelta
from typing import Protocol

from fastapi import Request

from app.core.config import get_settings


class FileStorage(Protocol):
    def upload_url(self, key: str, size: int, content_type: str) -> str: ...
    def download_url(self, key: str, file_name: str | None = None) -> str: ...
    def exists(self, key: str) -> bool: ...


class MinioFileStorage:
    TTL = timedelta(minutes=10)

    def __init__(self) -> None:
        from minio import Minio

        s = get_settings()
        self.bucket = s.minio_bucket
        self.client = Minio(s.minio_endpoint, s.minio_access_key, s.minio_secret_key, secure=s.minio_secure)
        # окремий клієнт для підпису посилань з публічною адресою (браузер не бачить внутрішню адресу)
        self.public = Minio(
            s.minio_public_endpoint, s.minio_access_key, s.minio_secret_key,
            secure=s.minio_secure, region="us-east-1",
        )

    _bucket_ready = False

    def ensure_bucket(self) -> None:
        """Створює бакет під час першого завантаження (не під час запуску, щоб API не залежав від MinIO)."""
        if not self._bucket_ready:
            if not self.client.bucket_exists(self.bucket):
                self.client.make_bucket(self.bucket)
            self._bucket_ready = True

    def upload_url(self, key: str, size: int, content_type: str) -> str:
        self.ensure_bucket()
        return self.public.presigned_put_object(self.bucket, key, expires=self.TTL)

    def download_url(self, key: str, file_name: str | None = None) -> str:
        headers: dict | None = None
        if file_name:
            headers = {"response-content-disposition": f'attachment; filename="{file_name}"'}
        return self.public.presigned_get_object(self.bucket, key, expires=self.TTL, response_headers=headers)

    def exists(self, key: str) -> bool:
        try:
            self.client.stat_object(self.bucket, key)
            return True
        except Exception:
            return False


class InMemoryFileStorage:
    """Для тестів і локальної розробки без MinIO."""

    def __init__(self, strict: bool = False) -> None:
        self.files: set[str] = set()
        self.strict = strict

    def upload_url(self, key: str, size: int, content_type: str) -> str:
        self.files.add(key)
        return f"memory://upload/{key}"

    def download_url(self, key: str, file_name: str | None = None) -> str:
        return f"memory://download/{key}"

    def exists(self, key: str) -> bool:
        return key in self.files or not self.strict


_storage: FileStorage | None = None


def get_storage(request: Request) -> FileStorage:
    global _storage
    override = getattr(request.app.state, "storage", None)
    if override is not None:
        return override
    if _storage is None:
        _storage = MinioFileStorage()
    return _storage


def check_file(size: int) -> None:
    from app.core.errors import AppError

    max_mb = get_settings().file_max_mb
    if size > max_mb * 1024 * 1024:
        raise AppError(413, "FILE_TOO_LARGE", f"Файл більший за {max_mb} МБ")
