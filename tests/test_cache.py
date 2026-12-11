import time
from deep_dossier.cache import ResearchCache


def test_search_cache_roundtrip(tmp_path):
    cache = ResearchCache(db_path=tmp_path / "test.sqlite", ttl_seconds=60)
    assert cache.get_search("quantum", "all", 4) is None

    payload = [{"title": "Paper", "url": "https://arxiv.org/1", "snippet": "Text", "source": "arxiv"}]
    cache.set_search("Quantum", "all", 4, payload)

    loaded = cache.get_search("quantum", "all", 4)
    assert loaded == payload


def test_document_cache_roundtrip_and_expiry(tmp_path):
    cache = ResearchCache(db_path=tmp_path / "test.sqlite", ttl_seconds=0)
    cache.set_document("https://example.com", {"url": "https://example.com", "title": "T", "text_content": "abc", "char_count": 3, "success": True, "error": None})
    time.sleep(0.02)
    assert cache.get_document("https://example.com") is None


def test_cache_clear(tmp_path):
    cache = ResearchCache(db_path=tmp_path / "test.sqlite", ttl_seconds=60)
    cache.set_search("ai", "web", 2, [{"title": "A"}])
    cache.clear()
    assert cache.get_search("ai", "web", 2) is None
