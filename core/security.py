from pathlib import Path

from cryptography.fernet import Fernet


KEY_FILE = Path(".agent_data") / "secret.key"


def _get_cipher() -> Fernet:
    KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not KEY_FILE.exists():
        KEY_FILE.write_bytes(Fernet.generate_key())
    return Fernet(KEY_FILE.read_bytes())


def encrypt_text(value: str) -> str:
    if not value:
        return ""
    token = _get_cipher().encrypt(value.encode("utf-8"))
    return token.decode("utf-8")


def decrypt_text(value: str) -> str:
    if not value:
        return ""
    return _get_cipher().decrypt(value.encode("utf-8")).decode("utf-8")
