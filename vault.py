import json
import os
import base64
from pathlib import Path
from typing import Dict, Optional
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.backends import default_backend
from cryptography.fernet import Fernet
import secrets

DEFAULT_ITERATIONS = 390000

class VaultError(Exception):
    pass

class Vault:
    def __init__(self, path: Path):
        self.path = Path(path)
        self._data: Dict[str, dict] = {}
        self._fernet: Optional[Fernet] = None
        self.salt = None
        self.iterations = DEFAULT_ITERATIONS

    @staticmethod
    def _derive_key(password: str, salt: bytes, iterations: int) -> bytes:
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=iterations,
            backend=default_backend(),
        )
        key = base64.urlsafe_b64encode(kdf.derive(password.encode("utf-8")))
        return key

    def create(self, master_password: str):
        """Create new empty vault and write to disk"""
        if self.path.exists():
            raise VaultError("Vault file already exists")
        self.salt = os.urandom(16)
        self._fernet = Fernet(self._derive_key(master_password, self.salt, self.iterations))
        self._data = {}
        self._write_encrypted()

    def load(self, master_password: str):
        """Load existing vault file using master password"""
        if not self.path.exists():
            raise VaultError("Vault does not exist. Call create() first.")
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        self.salt = base64.b64decode(raw["salt"])
        self.iterations = raw.get("iterations", DEFAULT_ITERATIONS)
        key = self._derive_key(master_password, self.salt, self.iterations)
        f = Fernet(key)
        try:
            payload = f.decrypt(raw["ciphertext"].encode("utf-8"))
        except Exception as e:
            raise VaultError("Incorrect master password or corrupted vault") from e
        self._fernet = f
        self._data = json.loads(payload.decode("utf-8"))

    def _write_encrypted(self):
        if self._fernet is None:
            raise VaultError("Vault not unlocked")
        payload = json.dumps(self._data, ensure_ascii=False).encode("utf-8")
        token = self._fernet.encrypt(payload)
        raw = {
            "salt": base64.b64encode(self.salt).decode("utf-8"),
            "iterations": self.iterations,
            "ciphertext": token.decode("utf-8"),
        }
        self.path.write_text(json.dumps(raw, indent=2), encoding="utf-8")
        # restrict permissions where possible
        try:
            os.chmod(self.path, 0o600)
        except Exception:
            pass

    def add_entry(self, name: str, username: str, password: str, notes: str = ""):
        self._data[name] = {"username": username, "password": password, "notes": notes}
        self._write_encrypted()

    def delete_entry(self, name: str):
        if name in self._data:
            del self._data[name]
            self._write_encrypted()
        else:
            raise VaultError("Entry not found")

    def get_entry(self, name: str) -> dict:
        if name in self._data:
            return self._data[name]
        raise VaultError("Entry not found")

    def list_entries(self):
        return sorted(self._data.keys())

    def export_raw_encrypted(self, out_path: Path):
        # simply copy vault file (already encrypted)
        out_path.write_bytes(self.path.read_bytes())

    def import_raw_encrypted(self, in_path: Path):
        # replace current vault file with provided one
        data = json.loads(Path(in_path).read_text(encoding="utf-8"))
        # basic sanity check
        if "salt" not in data or "ciphertext" not in data:
            raise VaultError("Not a valid vault file")
        self.path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    @staticmethod
    def generate_password(length: int = 18, use_symbols: bool = True) -> str:
        alphabet = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
        symbols = "!@#$%^&*()-_=+[]{};:,.<>?/|"
        chars = alphabet + (symbols if use_symbols else "")
        return "".join(secrets.choice(chars) for _ in range(length))
