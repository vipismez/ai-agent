from collections.abc import Callable, Generator
from urllib.parse import urlparse

import requests


class LLMClient:
    def __init__(self, base_url: str, api_key: str, timeout: int = 60) -> None:
        self.base_url = self._normalize_base_url(base_url)
        self.api_key = api_key
        self.timeout = timeout

    @staticmethod
    def _normalize_base_url(base_url: str) -> str:
        value = (base_url or "").strip().rstrip("/")
        if not value:
            return ""

        # 如果用户粘贴了完整接口地址，回退到根 API 路径。
        if value.endswith("/chat/completions"):
            value = value[: -len("/chat/completions")]

        parsed = urlparse(value)
        path = parsed.path.rstrip("/")

        # 对如 https://api.deepseek.com 这类地址自动补 /v1。
        if path in ("", "/"):
            return f"{value}/v1"
        return value

    def _chat_completions_url(self) -> str:
        return f"{self.base_url}/chat/completions"

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def test_connection(self, model: str) -> tuple[bool, str]:
        url = self._chat_completions_url()
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": "你好"}],
            "max_tokens": 5,
        }
        try:
            resp = requests.post(url, json=payload, headers=self._headers(), timeout=self.timeout)
            if resp.status_code == 200:
                return True, "连接成功"
            return False, f"连接失败: HTTP {resp.status_code} - {resp.text[:200]}"
        except Exception as exc:
            return False, f"连接异常: {exc}"

    def stream_chat(
        self,
        model: str,
        messages: list[dict],
        should_stop: Callable[[], bool] | None = None,
    ) -> Generator[str, None, None]:
        url = self._chat_completions_url()
        payload = {
            "model": model,
            "messages": messages,
            "temperature": 0.2,
            "stream": True,
        }

        with requests.post(
            url,
            json=payload,
            headers=self._headers(),
            timeout=self.timeout,
            stream=True,
        ) as resp:
            if resp.status_code >= 400:
                detail = resp.text[:500]
                raise requests.HTTPError(
                    f"HTTP {resp.status_code} 请求失败: {detail}",
                    response=resp,
                )
            for line in resp.iter_lines(decode_unicode=True):
                if should_stop and should_stop():
                    break
                if not line:
                    continue
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                import json

                parsed = json.loads(data)
                delta = parsed.get("choices", [{}])[0].get("delta", {})
                content = delta.get("content")
                if content:
                    yield content
