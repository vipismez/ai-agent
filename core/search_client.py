from typing import Any
from urllib.parse import quote

import requests


class SearchClient:
    SUPPORTED_PROVIDERS = {"free", "google", "bing", "baidu"}

    def __init__(self, provider: str, api_key: str, timeout: int = 20) -> None:
        self.provider = provider.strip().lower()
        self.api_key = api_key
        self.timeout = timeout
        self.serpapi_url = "https://serpapi.com/search.json"
        self.headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            )
        }

    def _validate_provider(self) -> None:
        if self.provider not in self.SUPPORTED_PROVIDERS:
            raise ValueError(f"不支持的搜索引擎: {self.provider}")

    def _build_params(self, query: str, count: int) -> dict[str, Any]:
        base = {
            "q": query,
            "engine": self.provider,
            "api_key": self.api_key,
            "num": count,
        }

        # Bing/Baidu 在 SerpAPI 中分页参数名不同，统一补齐。
        if self.provider == "bing":
            base["count"] = count
        if self.provider == "baidu":
            base["rn"] = count
        return base

    @staticmethod
    def _normalize(item: dict[str, Any]) -> dict[str, str]:
        return {
            "title": item.get("title", ""),
            "url": item.get("link", "") or item.get("url", ""),
            "snippet": item.get("snippet", "") or item.get("description", ""),
        }

    def search(self, query: str, count: int = 5) -> list[dict[str, Any]]:
        self._validate_provider()
        # free 模式使用免 Key 的多源聚合，优先保证可用性。
        if self.provider == "free":
            return self._search_free_multi(query, count)
        if self.api_key.strip():
            return self._search_by_serpapi(query, count)
        return self._search_by_public_page(query, count)

    def _search_free_multi(self, query: str, count: int) -> list[dict[str, Any]]:
        candidates: list[dict[str, str]] = []
        fetchers = [
            self._search_duckduckgo,
            self._search_wikipedia,
            self._search_stackoverflow,
            self._search_github,
        ]

        for fetch in fetchers:
            try:
                part = fetch(query, count)
                candidates.extend(part)
            except Exception:
                # 单个数据源失败不应影响整体检索。
                continue
            if len(candidates) >= count * 2:
                break

        return self._dedupe(candidates)[:count]

    def _search_by_serpapi(self, query: str, count: int) -> list[dict[str, Any]]:
        params = self._build_params(query, count)
        resp = requests.get(self.serpapi_url, params=params, timeout=self.timeout)
        resp.raise_for_status()
        data = resp.json()
        organic = data.get("organic_results", [])
        return [self._normalize(item) for item in organic][:count]

    def _search_by_public_page(self, query: str, count: int) -> list[dict[str, Any]]:
        if self.provider == "google":
            return self._parse_google(query, count)
        if self.provider == "bing":
            return self._parse_bing(query, count)
        if self.provider == "baidu":
            return self._parse_baidu(query, count)
        return []

    def _search_duckduckgo(self, query: str, count: int) -> list[dict[str, str]]:
        url = "https://api.duckduckgo.com/"
        params = {
            "q": query,
            "format": "json",
            "no_html": 1,
            "skip_disambig": 1,
        }
        resp = requests.get(url, params=params, timeout=self.timeout)
        resp.raise_for_status()
        data = resp.json()

        results: list[dict[str, str]] = []
        abstract = (data.get("AbstractText") or "").strip()
        abstract_url = (data.get("AbstractURL") or "").strip()
        heading = (data.get("Heading") or "").strip() or "DuckDuckGo 摘要"
        if abstract and abstract_url:
            results.append({"title": heading, "url": abstract_url, "snippet": abstract})

        for item in data.get("RelatedTopics", []):
            if isinstance(item, dict) and item.get("FirstURL") and item.get("Text"):
                results.append(
                    {
                        "title": item.get("Text", "")[:80],
                        "url": item.get("FirstURL", ""),
                        "snippet": item.get("Text", ""),
                    }
                )
            if len(results) >= count:
                break
        return results

    def _search_wikipedia(self, query: str, count: int) -> list[dict[str, str]]:
        url = "https://en.wikipedia.org/w/api.php"
        params = {
            "action": "opensearch",
            "search": query,
            "limit": count,
            "namespace": 0,
            "format": "json",
        }
        resp = requests.get(url, params=params, timeout=self.timeout)
        resp.raise_for_status()
        data = resp.json()
        if not isinstance(data, list) or len(data) < 4:
            return []

        titles = data[1] or []
        descriptions = data[2] or []
        links = data[3] or []
        results: list[dict[str, str]] = []
        for i, title in enumerate(titles):
            results.append(
                {
                    "title": str(title),
                    "url": str(links[i]) if i < len(links) else "",
                    "snippet": str(descriptions[i]) if i < len(descriptions) else "",
                }
            )
            if len(results) >= count:
                break
        return results

    def _search_stackoverflow(self, query: str, count: int) -> list[dict[str, str]]:
        url = "https://api.stackexchange.com/2.3/search/advanced"
        params = {
            "order": "desc",
            "sort": "relevance",
            "q": query,
            "site": "stackoverflow",
            "pagesize": count,
        }
        resp = requests.get(url, params=params, timeout=self.timeout)
        resp.raise_for_status()
        data = resp.json()
        results: list[dict[str, str]] = []
        for item in data.get("items", []):
            results.append(
                {
                    "title": self._strip_html(str(item.get("title", ""))),
                    "url": str(item.get("link", "")),
                    "snippet": f"StackOverflow 问题，分值 {item.get('score', 0)}",
                }
            )
            if len(results) >= count:
                break
        return results

    def _search_github(self, query: str, count: int) -> list[dict[str, str]]:
        url = "https://api.github.com/search/repositories"
        params = {"q": query, "sort": "stars", "order": "desc", "per_page": count}
        resp = requests.get(url, params=params, headers=self.headers, timeout=self.timeout)
        resp.raise_for_status()
        data = resp.json()
        results: list[dict[str, str]] = []
        for item in data.get("items", []):
            results.append(
                {
                    "title": str(item.get("full_name", "")),
                    "url": str(item.get("html_url", "")),
                    "snippet": str(item.get("description", "") or "GitHub 仓库"),
                }
            )
            if len(results) >= count:
                break
        return results

    @staticmethod
    def _dedupe(results: list[dict[str, str]]) -> list[dict[str, str]]:
        seen: set[str] = set()
        output: list[dict[str, str]] = []
        for item in results:
            url = item.get("url", "").strip()
            if not url or url in seen:
                continue
            seen.add(url)
            output.append(item)
        return output

    def _parse_google(self, query: str, count: int) -> list[dict[str, str]]:
        url = f"https://www.google.com/search?q={quote(query)}&num={count}"
        resp = requests.get(url, headers=self.headers, timeout=self.timeout)
        resp.raise_for_status()
        html = resp.text
        results: list[dict[str, str]] = []
        # 页面结构可能变化，解析失败时由上层降级到其他搜索源。
        chunks = html.split('<div class="g"')
        for chunk in chunks[1:]:
            title = self._extract_between(chunk, "<h3", "</h3>")
            link = self._extract_attr(chunk, "<a ", "href")
            snippet = self._extract_between(chunk, '<div class="VwiC3b', "</div>")
            if title and link:
                results.append({"title": self._strip_html(title), "url": link, "snippet": self._strip_html(snippet)})
            if len(results) >= count:
                break
        return results

    def _parse_bing(self, query: str, count: int) -> list[dict[str, str]]:
        url = f"https://www.bing.com/search?q={quote(query)}&count={count}"
        resp = requests.get(url, headers=self.headers, timeout=self.timeout)
        resp.raise_for_status()
        html = resp.text
        results: list[dict[str, str]] = []
        chunks = html.split('<li class="b_algo"')
        for chunk in chunks[1:]:
            title = self._extract_between(chunk, "<h2", "</h2>")
            link = self._extract_attr(chunk, "<a ", "href")
            snippet = self._extract_between(chunk, '<p>', "</p>")
            if title and link:
                results.append({"title": self._strip_html(title), "url": link, "snippet": self._strip_html(snippet)})
            if len(results) >= count:
                break
        return results

    def _parse_baidu(self, query: str, count: int) -> list[dict[str, str]]:
        url = f"https://www.baidu.com/s?wd={quote(query)}&rn={count}"
        resp = requests.get(url, headers=self.headers, timeout=self.timeout)
        resp.raise_for_status()
        html = resp.text
        results: list[dict[str, str]] = []
        chunks = html.split('class="result')
        for chunk in chunks[1:]:
            title = self._extract_between(chunk, "<h3", "</h3>")
            link = self._extract_attr(chunk, "<a ", "href")
            snippet = self._extract_between(chunk, '<div class="c-abstract', "</div>")
            if title and link:
                results.append({"title": self._strip_html(title), "url": link, "snippet": self._strip_html(snippet)})
            if len(results) >= count:
                break
        return results

    @staticmethod
    def _extract_between(text: str, left: str, right: str) -> str:
        i = text.find(left)
        if i < 0:
            return ""
        j = text.find(">", i)
        if j < 0:
            return ""
        k = text.find(right, j + 1)
        if k < 0:
            return ""
        return text[j + 1 : k]

    @staticmethod
    def _extract_attr(text: str, tag_prefix: str, attr_name: str) -> str:
        i = text.find(tag_prefix)
        if i < 0:
            return ""
        pattern = f'{attr_name}="'
        j = text.find(pattern, i)
        if j < 0:
            return ""
        j += len(pattern)
        k = text.find('"', j)
        if k < 0:
            return ""
        return text[j:k]

    @staticmethod
    def _strip_html(value: str) -> str:
        out = []
        in_tag = False
        for ch in value:
            if ch == "<":
                in_tag = True
                continue
            if ch == ">":
                in_tag = False
                continue
            if not in_tag:
                out.append(ch)
        return "".join(out).replace("&nbsp;", " ").replace("&amp;", "&").strip()
