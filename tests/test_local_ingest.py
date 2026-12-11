from deep_dossier.local_ingest import ingest_local_directory


def test_ingest_local_directory(tmp_path):
    (tmp_path / "notes.md").write_text("# Internal Notes\nLatency dropped by 35% in v2.", encoding="utf-8")
    (tmp_path / "data.txt").write_text("Benchmark throughput: 1200 req/s.", encoding="utf-8")
    (tmp_path / "ignored.bin").write_bytes(b"\x00\x01\x02")

    docs = ingest_local_directory(tmp_path)
    assert len(docs) == 2
    titles = {d.title for d in docs}
    assert "Local: notes.md" in titles
    assert "Local: data.txt" in titles
    assert all(d.url.startswith("file://") for d in docs)


def test_ingest_missing_directory(tmp_path):
    assert ingest_local_directory(tmp_path / "does_not_exist") == []
