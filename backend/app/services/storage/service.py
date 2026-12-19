"""Private object storage abstraction (Supabase Storage REST + in-memory test backend)."""

from __future__ import annotations

import threading
import urllib.parse
from typing import Protocol

import httpx

from app.core.config import Settings, get_settings
from app.core.exceptions import StorageError


class StorageBackend(Protocol):
    bucket: str

    def upload_bytes(self, storage_key: str, data: bytes, content_type: str) -> None: ...

    def delete_object(self, storage_key: str) -> None: ...

    def create_signed_url(self, storage_key: str, expires_in: int) -> str: ...


class InMemoryStorageBackend:
    """Thread-safe in-memory storage used solely for automated tests."""

    def __init__(self, bucket: str = "yearlens-test-private") -> None:
        self.bucket = bucket
        self._lock = threading.Lock()
        self._objects: dict[str, tuple[bytes, str]] = {}

    def upload_bytes(self, storage_key: str, data: bytes, content_type: str) -> None:
        with self._lock:
            self._objects[storage_key] = (bytes(data), content_type)

    def delete_object(self, storage_key: str) -> None:
        with self._lock:
            self._objects.pop(storage_key, None)

    def create_signed_url(self, storage_key: str, expires_in: int) -> str:
        with self._lock:
            if storage_key not in self._objects:
                raise StorageError("Stored file not found.", status_code=404)
        encoded = urllib.parse.quote(storage_key, safe="/")
        return f"memory-signed://{self.bucket}/{encoded}?expires_in={expires_in}"

    def get_bytes(self, storage_key: str) -> bytes | None:
        with self._lock:
            entry = self._objects.get(storage_key)
            return entry[0] if entry else None

    def exists(self, storage_key: str) -> bool:
        with self._lock:
            return storage_key in self._objects

    def clear(self) -> None:
        with self._lock:
            self._objects.clear()


class SupabaseStorageBackend:
    """Direct REST client for private Supabase Storage buckets (service role server-side only)."""

    def __init__(
        self,
        supabase_url: str,
        service_role_key: str,
        bucket: str,
        timeout_seconds: float = 30.0,
    ) -> None:
        self.supabase_url = supabase_url.rstrip("/")
        self.service_role_key = service_role_key
        self.bucket = bucket
        self.timeout_seconds = timeout_seconds

    def _headers(self, extra: dict[str, str] | None = None) -> dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self.service_role_key}",
            "apikey": self.service_role_key,
        }
        if extra:
            headers.update(extra)
        return headers

    def _ensure_configured(self) -> None:
        if not self.supabase_url or not self.service_role_key or not self.bucket:
            raise StorageError(
                "Supabase Storage is not configured. Set SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, and SUPABASE_STORAGE_BUCKET.",
                status_code=503,
            )

    def _encode_key(self, storage_key: str) -> str:
        cleaned = storage_key.lstrip("/")
        return urllib.parse.quote(cleaned, safe="/")

    def upload_bytes(self, storage_key: str, data: bytes, content_type: str) -> None:
        self._ensure_configured()
        url = f"{self.supabase_url}/storage/v1/object/{self.bucket}/{self._encode_key(storage_key)}"
        headers = self._headers({"Content-Type": content_type, "x-upsert": "true"})
        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                resp = client.post(url, content=data, headers=headers)
        except httpx.HTTPError as exc:
            raise StorageError(f"Unable to reach private storage provider ({type(exc).__name__}).") from exc
        if resp.status_code >= 400:
            raise StorageError(f"Private storage upload rejected (HTTP {resp.status_code}).")

    def delete_object(self, storage_key: str) -> None:
        self._ensure_configured()
        url = f"{self.supabase_url}/storage/v1/object/{self.bucket}"
        headers = self._headers({"Content-Type": "application/json"})
        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                resp = client.request("DELETE", url, json={"prefixes": [storage_key.lstrip("/")]}, headers=headers)
        except httpx.HTTPError as exc:
            raise StorageError(f"Unable to reach private storage provider ({type(exc).__name__}).") from exc
        if resp.status_code >= 400 and resp.status_code != 404:
            raise StorageError(f"Private storage deletion failed (HTTP {resp.status_code}).")

    def create_signed_url(self, storage_key: str, expires_in: int) -> str:
        self._ensure_configured()
        url = f"{self.supabase_url}/storage/v1/object/sign/{self.bucket}/{self._encode_key(storage_key)}"
        headers = self._headers({"Content-Type": "application/json"})
        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                resp = client.post(url, json={"expiresIn": int(expires_in)}, headers=headers)
        except httpx.HTTPError as exc:
            raise StorageError(f"Unable to reach private storage provider ({type(exc).__name__}).") from exc
        if resp.status_code >= 400:
            raise StorageError(f"Signed download URL creation failed (HTTP {resp.status_code}).")
        payload = resp.json()
        signed_path = payload.get("signedURL") or payload.get("signedUrl")
        if not signed_path:
            raise StorageError("Storage provider did not return a signed URL.")
        if signed_path.startswith("http"):
            return signed_path
        if not signed_path.startswith("/"):
            signed_path = "/" + signed_path
        if not signed_path.startswith("/storage/v1"):
            signed_path = "/storage/v1" + signed_path
        return f"{self.supabase_url}{signed_path}"


_storage_override: StorageBackend | None = None


def set_storage_backend_override(backend: StorageBackend | None) -> None:
    global _storage_override
    _storage_override = backend


def get_storage_backend(settings: Settings | None = None) -> StorageBackend:
    if _storage_override is not None:
        return _storage_override
    cfg = settings or get_settings()
    if cfg.storage_backend == "memory":
        return InMemoryStorageBackend(bucket=cfg.supabase_storage_bucket)
    return SupabaseStorageBackend(
        supabase_url=cfg.supabase_url,
        service_role_key=cfg.supabase_service_role_key.get_secret_value(),
        bucket=cfg.supabase_storage_bucket,
    )
