# 本地 AI Agent（MVP）

一个基于 Python + PyQt6 的桌面应用，支持：

- 一问一答与流式回复
- 多轮会话与历史持久化（SQLite）
- 附件上传：图片、txt/md、pdf、docx、xlsx/csv
- 联网搜索（免费多源自动降级 + Google/Baidu/Bing，可选）
- OpenAI 兼容接口：Base URL + API Key + 模型名

## 项目结构

- `main.py`：程序入口
- `ui/`：桌面界面组件
- `core/`：模型调用、搜索、消息构建、会话与配置逻辑
- `models/`：配置数据模型
- `utils/`：日志与存储工具
- `tests/`：单元测试

## 1. 安装

```bash
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
```

## 2. 启动

```bash
python main.py
```

## 临时文件清理

缓存类临时文件可安全删除：

- `__pycache__/`
- `.pytest_cache/`

以下目录存放本地数据，通常不建议在日常清理中删除：

- `.agent_data/`（会话、日志、加密配置）

## 3. 使用

1. 点击“配置 API”，填写 Base URL / API Key / 模型名。
2. 需要联网搜索时，搜索引擎建议选 `free`（免绑卡免费模式）。
3. `free` 模式会自动尝试 DuckDuckGo、Wikipedia、StackOverflow、GitHub 并去重。
4. 也可手动选择 Google/Baidu/Bing。
5. 搜索 API Key 可留空；如有 SerpAPI Key 可填写提升稳定性。
6. 在聊天区输入问题，可添加附件后发送。
7. 左侧可新建会话、搜索会话、重命名与删除会话。
8. 生成中可点击“停止生成”中断当前响应。
9. 快捷键：`Enter` 发送，`Shift+Enter` 换行。

## 4. 数据存储

运行后会在项目目录创建 `.agent_data/`：

- `config.json`：配置（密钥为加密存储）
- `secret.key`：本地加密密钥
- `sessions.db`：会话与消息
- `app.log`：运行日志

## 5. 已知限制（当前阶段）

- 对超长附件仅做截断，未实现自动摘要。
- 图片 OCR 未集成（由多模态模型直接理解图片）。

## 提交前检查

1. 运行测试：`python -m pytest -q`
2. 运行程序冒烟：`python main.py`
3. 确认不提交临时文件目录（见 `.gitignore`）
4. 确认 README 与实际功能一致
