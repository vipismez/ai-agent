from core.message_builder import build_messages


def test_build_messages_with_text_attachment_and_search():
    messages = build_messages(
        question="请总结内容",
        history=[{"role": "user", "content": "上一轮"}],
        attachments=[{"type": "text", "name": "a.txt", "content": "hello world"}],
        search_results=[{"title": "t", "url": "u", "snippet": "s"}],
    )
    assert messages[0]["role"] == "system"
    assert messages[-1]["role"] == "user"
    assert "附件内容" in messages[-1]["content"]
    assert "联网搜索结果" in messages[-1]["content"]


def test_build_messages_image_fallback_text_mode():
    messages = build_messages(
        question="看图回答",
        history=[],
        attachments=[
            {
                "type": "image",
                "name": "demo.png",
                "mime": "image/png",
                "base64": "AAA",
                "content": "[图片] demo.png",
            }
        ],
        allow_image_url=False,
    )
    assert messages[-1]["role"] == "user"
    assert isinstance(messages[-1]["content"], str)
    assert "图片附件" in messages[-1]["content"]


def test_build_messages_image_multimodal_mode():
    messages = build_messages(
        question="看图回答",
        history=[],
        attachments=[
            {
                "type": "image",
                "name": "demo.png",
                "mime": "image/png",
                "base64": "AAA",
                "content": "[图片] demo.png",
            }
        ],
        allow_image_url=True,
    )
    assert isinstance(messages[-1]["content"], list)
    assert messages[-1]["content"][1]["type"] == "image_url"
