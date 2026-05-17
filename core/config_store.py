from pathlib import Path

from core.security import decrypt_text, encrypt_text
from models.config import AppConfig
from utils.storage import load_json, save_json


CONFIG_PATH = Path(".agent_data") / "config.json"


class ConfigStore:
    def load(self) -> AppConfig:
        raw = load_json(CONFIG_PATH, default={})
        if raw.get("api_key"):
            raw["api_key"] = decrypt_text(raw["api_key"])
        if raw.get("search_api_key"):
            raw["search_api_key"] = decrypt_text(raw["search_api_key"])
        elif raw.get("brave_api_key"):
            raw["brave_api_key"] = decrypt_text(raw["brave_api_key"])
        return AppConfig.from_dict(raw)

    def save(self, config: AppConfig) -> None:
        data = config.to_dict()
        if data.get("api_key"):
            data["api_key"] = encrypt_text(data["api_key"])
        if data.get("search_api_key"):
            data["search_api_key"] = encrypt_text(data["search_api_key"])
        save_json(CONFIG_PATH, data)
