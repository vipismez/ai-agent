from dataclasses import dataclass, asdict


@dataclass
class AppConfig:
    base_url: str = "https://api.openai.com/v1"
    api_key: str = ""
    model: str = "gpt-4.1-mini"
    enable_search: bool = False
    search_provider: str = "free"
    search_api_key: str = ""
    request_timeout: int = 60

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "AppConfig":
        defaults = cls()
        merged = defaults.to_dict()
        merged.update(data or {})
        # 兼容旧字段。
        if merged.get("brave_api_key") and not merged.get("search_api_key"):
            merged["search_api_key"] = merged.get("brave_api_key", "")
        merged.pop("brave_api_key", None)
        return cls(**merged)
