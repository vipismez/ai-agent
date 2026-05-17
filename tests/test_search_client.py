from core.search_client import SearchClient


class _DummyResponse:
    def __init__(self, payload=None, text=""):
        self._payload = payload
        self.text = text

    def raise_for_status(self):
        return None

    def json(self):
        return self._payload


def test_search_client_google_params(monkeypatch):
    captured = {}

    def _fake_get(url, params=None, timeout=20, headers=None):
        captured["url"] = url
        captured["params"] = params
        captured["timeout"] = timeout
        return _DummyResponse({"organic_results": [{"title": "t", "link": "u", "snippet": "s"}]})

    monkeypatch.setattr("core.search_client.requests.get", _fake_get)

    client = SearchClient(provider="google", api_key="k", timeout=9)
    result = client.search("hello", count=3)

    assert captured["params"]["engine"] == "google"
    assert captured["params"]["num"] == 3
    assert result[0]["url"] == "u"


def test_search_client_bing_and_baidu_params(monkeypatch):
    calls = []

    def _fake_get(url, params=None, timeout=20, headers=None):
        calls.append(params)
        return _DummyResponse({"organic_results": []})

    monkeypatch.setattr("core.search_client.requests.get", _fake_get)

    SearchClient(provider="bing", api_key="k").search("x", count=4)
    SearchClient(provider="baidu", api_key="k").search("x", count=5)

    assert calls[0]["engine"] == "bing"
    assert calls[0]["count"] == 4
    assert calls[1]["engine"] == "baidu"
    assert calls[1]["rn"] == 5


def test_search_client_no_key_bing_public_page(monkeypatch):
    html = (
        '<li class="b_algo"><h2><a href="https://example.com/a">Title A</a></h2>'
        '<p>Snippet A</p></li>'
    )

    def _fake_get(url, params=None, timeout=20, headers=None):
        return _DummyResponse(text=html)

    monkeypatch.setattr("core.search_client.requests.get", _fake_get)

    result = SearchClient(provider="bing", api_key="").search("hello", count=3)
    assert len(result) == 1
    assert result[0]["title"] == "Title A"
    assert result[0]["url"] == "https://example.com/a"


def test_search_client_free_multi_fallback_and_dedupe(monkeypatch):
    client = SearchClient(provider="free", api_key="")

    monkeypatch.setattr(
        client,
        "_search_duckduckgo",
        lambda q, c: [{"title": "A", "url": "https://a", "snippet": "x"}],
    )
    monkeypatch.setattr(client, "_search_wikipedia", lambda q, c: (_ for _ in ()).throw(RuntimeError("fail")))
    monkeypatch.setattr(
        client,
        "_search_stackoverflow",
        lambda q, c: [
            {"title": "A2", "url": "https://a", "snippet": "dup"},
            {"title": "B", "url": "https://b", "snippet": "y"},
        ],
    )
    monkeypatch.setattr(
        client,
        "_search_github",
        lambda q, c: [{"title": "C", "url": "https://c", "snippet": "z"}],
    )

    results = client.search("hello", count=3)
    assert [r["url"] for r in results] == ["https://a", "https://b", "https://c"]
