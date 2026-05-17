from typing import Any


def build_messages(
    question: str,
    history: list[dict[str, Any]],
    attachments: list[dict[str, Any]],
    search_results: list[dict[str, Any]] | None = None,
    allow_image_url: bool = True,
) -> list[dict[str, Any]]:
    messages: list[dict[str, Any]] = [
        {
            "role": "system",
            "content": "你是一个中文助手。回答要准确、简洁，并根据附件和联网信息作答。",
        }
    ]

    for item in history:
        messages.append({"role": item["role"], "content": item["content"]})

    text_parts = [question]

    text_attachments = [a for a in attachments if a.get("type") == "text"]
    if text_attachments:
        text_parts.append("\n\n[附件内容]")
        for file_item in text_attachments:
            text_parts.append(f"\n### {file_item['name']}\n{file_item['content'][:12000]}")

    image_attachments = [a for a in attachments if a.get("type") == "image"]
    if image_attachments and not allow_image_url:
        # 对不支持多模态输入的模型，降级为文本提示避免 400。
        text_parts.append("\n\n[图片附件]")
        for image in image_attachments:
            text_parts.append(f"\n- 图片文件: {image.get('name', 'unknown')}")

    if search_results:
        text_parts.append("\n\n[联网搜索结果]")
        for idx, item in enumerate(search_results, start=1):
            text_parts.append(
                f"\n{idx}. {item.get('title', '')}\n链接: {item.get('url', '')}\n摘要: {item.get('snippet', '')}"
            )

    if image_attachments and allow_image_url:
        # OpenAI 兼容的多模态消息格式。
        content: list[dict[str, Any]] = [{"type": "text", "text": "\n".join(text_parts)}]
        for image in image_attachments:
            content.append(
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:{image['mime']};base64,{image['base64']}"
                    },
                }
            )
        messages.append({"role": "user", "content": content})
    else:
        messages.append({"role": "user", "content": "\n".join(text_parts)})

    return messages
