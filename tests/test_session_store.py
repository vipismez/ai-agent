from core.session_store import SessionStore


def test_session_store_roundtrip(tmp_path):
    db = tmp_path / "sessions.db"
    store = SessionStore(db)

    sid = store.create_session("t1")
    store.add_message(sid, "user", "你好")
    store.add_message(sid, "assistant", "你好，我在")

    sessions = store.list_sessions()
    assert len(sessions) == 1

    messages = store.get_messages(sid)
    assert [m["role"] for m in messages] == ["user", "assistant"]


def test_session_store_search_rename_delete(tmp_path):
    db = tmp_path / "sessions.db"
    store = SessionStore(db)

    sid1 = store.create_session("报表分析")
    sid2 = store.create_session("代码助手")

    found = store.search_sessions("报表")
    assert len(found) == 1
    assert found[0]["id"] == sid1

    store.rename_session(sid2, "代码评审")
    renamed = store.get_session(sid2)
    assert renamed is not None
    assert renamed["title"] == "代码评审"

    store.delete_session(sid1)
    assert store.get_session(sid1) is None
