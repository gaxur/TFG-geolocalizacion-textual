"""Almacén de fotografías para sesiones interactivas, aislado de los paquetes sellados."""

from contextlib import contextmanager
import fcntl
from hashlib import sha256
import json
from math import isfinite
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from time import time

from .mapillary_cache import MapillaryCacheError


class PhotoQuotaDeferred(MapillaryCacheError):
    """La cuota está ocupada por fotografías con referencias activas."""


class InteractivePhotoCache:
    def __init__(self, root: Path, *, max_bytes=256 * 1024**2, ttl_seconds=24 * 3600, clock=time):
        if type(max_bytes) is not int or max_bytes <= 0 or not isfinite(ttl_seconds) or ttl_seconds <= 0:
            raise MapillaryCacheError("Cuota o caducidad inválida")
        self.root = root.absolute()
        if self.root.resolve() != self.root:
            raise MapillaryCacheError("La raíz interactiva no admite enlaces simbólicos")
        self.max_bytes, self.ttl_seconds, self.clock = max_bytes, ttl_seconds, clock

    @contextmanager
    def _locked(self):
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        index_path = self.root / "interactive-index.json"
        blobs = self.root / "blobs"
        lock_path = self.root / ".interactive.lock"
        # Otro inicializador puede haber publicado el lock entre ambas lecturas.
        if not lock_path.exists() and any(self.root.iterdir()) and not lock_path.exists():
            raise MapillaryCacheError("Se requiere una raíz exclusiva para la caché interactiva")
        with os.fdopen(os.open(lock_path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600), "rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if index_path.is_file() and not index_path.is_symlink():
                published = index_path.read_bytes()
                index = json.loads(published)
                if index["contract_version"] != "interactive_photo_cache/v1":
                    raise MapillaryCacheError("Índice de caché incompatible")
            elif all(p.name == ".interactive.lock" or p.name.startswith(".tmp-")
                     for p in self.root.iterdir()):
                index = {"contract_version": "interactive_photo_cache/v1", "aliases": {}, "objects": {}, "references": {}}
                published = self._encode(index)
                self._publish(index_path, published)
            else:
                raise MapillaryCacheError("Se requiere una raíz exclusiva para la caché interactiva")
            blobs.mkdir(mode=0o700, exist_ok=True)
            if blobs.is_symlink():
                raise MapillaryCacheError("Directorio de blobs no válido")
            yield index
            updated = self._encode(index)
            if updated != published:
                self._publish(index_path, updated)

    @staticmethod
    def _encode(index):
        return json.dumps(index, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()

    @staticmethod
    def _publish(path, raw):
        with NamedTemporaryFile(dir=path.parent, prefix=".tmp-", delete=False) as stream:
            temporary = Path(stream.name)
            try:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
                os.replace(temporary, path)
                directory = os.open(path.parent, os.O_DIRECTORY)
                try:
                    os.fsync(directory)
                finally:
                    os.close(directory)
            finally:
                temporary.unlink(missing_ok=True)

    @staticmethod
    def _key(image_id, variant):
        if not re.fullmatch(r"[0-9]{1,40}", image_id) or not re.fullmatch(r"[a-zA-Z0-9._-]{1,64}", variant):
            raise MapillaryCacheError("Identidad de fotografía o variante inválida")
        return f"{image_id}/{variant}"

    def _objects_on_disk(self, index):
        entries = []
        for path in (self.root / "blobs").iterdir():
            if not re.fullmatch(r"[0-9a-f]{64}", path.name):
                continue
            if path.is_symlink() or not path.is_file():
                raise MapillaryCacheError("Blob interactivo no válido")
            entries.append((path, path.stat().st_size, index["objects"].get(path.name, {}).get("last_use")))
        return sorted(entries, key=lambda item: (-1 if item[2] is None else item[2], item[0].name))

    @staticmethod
    def _protected(index):
        return {digest for refs in index["references"].values() for digest in refs}

    def store(self, image_id, variant, raw, metadata, *, reference):
        """Admite y protege el blob en la misma transacción frente a limpiadores."""
        key = self._key(image_id, variant)
        if not isinstance(reference, str) or not reference.strip() or not isinstance(raw, bytes) or not raw:
            raise MapillaryCacheError("Se requieren contenido y referencia activa")
        digest = sha256(raw).hexdigest()
        record = {"image_id": image_id, "variant": variant, "sha256": digest,
                  "size_bytes": len(raw), "metadata": dict(metadata)}
        self._encode(record)
        if len(raw) > self.max_bytes:
            raise PhotoQuotaDeferred("La fotografía supera la cuota interactiva")
        with self._locked() as index:
            previous = index["aliases"].get(key)
            if previous is not None and previous["sha256"] != digest:
                raise MapillaryCacheError("La variante ya está vinculada a otro contenido")
            files = self._objects_on_disk(index)
            path = self.root / "blobs" / digest
            exists = path.is_file()
            if exists and sha256(path.read_bytes()).hexdigest() != digest:
                raise MapillaryCacheError("El contenido de la caché no coincide con su identidad")
            total = sum(size for _, size, _ in files) + (0 if exists else len(raw))
            protected = self._protected(index) | {digest}
            victims = []
            for entry, size, _ in files:
                if total <= self.max_bytes:
                    break
                if entry.name not in protected:
                    victims.append(entry)
                    total -= size
            if total > self.max_bytes:
                raise PhotoQuotaDeferred("Los activos en uso ocupan la cuota interactiva")
            for entry in victims:
                entry.unlink()
            if not exists:
                self._publish(path, raw)
            index["objects"][digest] = {"last_use": self.clock()}
            index["aliases"][key] = previous or record
            refs = index["references"].setdefault(reference, [])
            if digest not in refs:
                refs.append(digest)
            return index["aliases"][key]

    def acquire(self, image_id, variant, *, reference):
        key = self._key(image_id, variant)
        if not isinstance(reference, str) or not reference.strip():
            raise MapillaryCacheError("Se requiere una referencia activa")
        with self._locked() as index:
            record = index["aliases"].get(key)
            if record is None:
                return None
            digest = record["sha256"]
            path = self.root / "blobs" / digest
            if path.is_symlink():
                raise MapillaryCacheError("Blob interactivo no válido")
            if not path.is_file():
                return None
            touched = index["objects"].get(digest, {}).get("last_use")
            now = self.clock()
            if (digest not in self._protected(index)
                    and (touched is None or now - touched >= self.ttl_seconds)):
                return None
            if sha256(path.read_bytes()).hexdigest() != digest:
                raise MapillaryCacheError("El contenido de la caché no coincide con su identidad")
            refs = index["references"].setdefault(reference, [])
            if digest not in refs:
                refs.append(digest)
            index["objects"][digest] = {"last_use": now}
            return path, record

    def inventory(self, variant):
        """Metadatos de vistas reutilizables para resolver nuevas asociaciones."""
        with self._locked() as index:
            protected = self._protected(index)
            now = self.clock()
            return {record["image_id"]: dict(record["metadata"])
                    for record in index["aliases"].values()
                    if record["variant"] == variant
                    and (self.root / "blobs" / record["sha256"]).is_file()
                    and (record["sha256"] in protected
                         or now - index["objects"].get(record["sha256"], {}).get("last_use", 0) < self.ttl_seconds)}

    def release(self, reference):
        """Retira una referencia identificada tras cerrar, cancelar o reconciliar su operación."""
        with self._locked() as index:
            for digest in index["references"].pop(reference, ()):
                index["objects"][digest] = {"last_use": self.clock()}

    def cleanup(self):
        """Solo invocación explícita. Los metadatos y referencias activas se conservan."""
        with self._locked() as index:
            protected = self._protected(index)
            now = self.clock()
            removed = []
            for path, _, last_use in self._objects_on_disk(index):
                if path.name not in protected and (last_use is None or now - last_use >= self.ttl_seconds):
                    path.unlink()
                    removed.append(path.name)
            for directory in (self.root, self.root / "blobs"):
                for path in directory.glob(".tmp-*"):
                    if path.is_file() and not path.is_symlink():
                        path.unlink()
            return tuple(removed)
