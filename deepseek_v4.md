# DeepSeek V4 API 调用说明

本文档根据 DeepSeek 官方文档“思考模式”整理，供当前 `EmbbedingAI/Project` 后续接入论文阅读、论文分析、记忆检索和 Agent 工具调用流程使用。

官方参考：

- 思考模式：https://api-docs.deepseek.com/zh-cn/guides/thinking_mode
- 首次调用 API：https://api-docs.deepseek.com/zh-cn/

## 1. 当前项目推荐配置

项目计划中原先写的是 `deepseek-v4`，但官方当前对外调用的 V4 模型名是：

- `deepseek-v4-pro`：推荐作为主力模型，适合论文理解、结构化总结、复杂推理、研究想法生成。
- `deepseek-v4-flash`：适合低成本、低延迟任务，例如标题清洗、简单分类、短文本摘要。

建议当前项目默认使用：

```bash
DEEPSEEK_API_KEY=你的 DeepSeek API Key
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-v4-pro
DEEPSEEK_REASONING_EFFORT=high
```

安全注意：不要把真实 API Key 写入 Markdown、Git 仓库或代码文件。建议放入项目根目录的 `.env`，再由配置模块读取。若当前文件或历史记录中曾出现明文 Key，后续提交前应清理。

## 2. 思考模式调用规则

DeepSeek V4 支持“思考模式”。开启后，模型会先生成 `reasoning_content`，再生成最终回答 `content`。

OpenAI 兼容格式下的核心参数：

```json
{
  "thinking": { "type": "enabled" },
  "reasoning_effort": "high"
}
```

规则：

- `thinking` 默认是 `enabled`，但建议显式传入，避免后续配置不清晰。
- `reasoning_effort` 支持 `high` 和 `max`。普通论文分析建议 `high`，复杂 Agent 任务可使用 `max`。
- 在 Python OpenAI SDK 中，`thinking` 需要放到 `extra_body` 中。
- 思考模式下，`temperature`、`top_p`、`presence_penalty`、`frequency_penalty` 不生效。即使传入也不会报错，但不要依赖这些参数控制输出。

## 3. Python OpenAI SDK 调用方式

安装依赖：

```bash
pip install openai python-dotenv
```

最小调用示例：

```python
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    api_key=os.environ["DEEPSEEK_API_KEY"],
    base_url=os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
)

response = client.chat.completions.create(
    model=os.environ.get("DEEPSEEK_MODEL", "deepseek-v4-pro"),
    messages=[
        {"role": "system", "content": "你是一个严谨的论文阅读助手。"},
        {"role": "user", "content": "请总结这篇论文的核心贡献。"},
    ],
    reasoning_effort=os.environ.get("DEEPSEEK_REASONING_EFFORT", "high"),
    extra_body={"thinking": {"type": "enabled"}},
    stream=False,
)

print(response.choices[0].message.content)
```

如果需要读取思考内容：

```python
message = response.choices[0].message
reasoning_content = getattr(message, "reasoning_content", None)
final_content = message.content
```

项目中建议默认只保存 `content` 作为用户可见结果。`reasoning_content` 可以用于调试，但不建议写入长期记忆库，避免污染论文证据和摘要结果。

## 4. 流式输出方式

论文分析时间较长，前端使用 Streamlit 或命令行交互时可以启用流式输出：

```python
stream = client.chat.completions.create(
    model=os.environ.get("DEEPSEEK_MODEL", "deepseek-v4-pro"),
    messages=messages,
    reasoning_effort="high",
    extra_body={"thinking": {"type": "enabled"}},
    stream=True,
)

reasoning_content = ""
content = ""

for chunk in stream:
    delta = chunk.choices[0].delta
    if getattr(delta, "reasoning_content", None):
        reasoning_content += delta.reasoning_content
    elif getattr(delta, "content", None):
        content += delta.content
        print(delta.content, end="", flush=True)
```

建议前端只实时展示 `content`。如果需要开发调试，可把 `reasoning_content` 写入本地临时日志，但不要进入论文知识库。

## 5. 多轮对话上下文拼接

普通多轮对话中，如果模型没有进行工具调用：

- 可以把上一轮 assistant 消息追加进 `messages`。
- `reasoning_content` 即使回传，API 也会忽略。
- 项目实现时建议只保留 `role` 和 `content`，减少上下文体积。

示例：

```python
messages = [
    {"role": "user", "content": "请总结论文 A 的方法。"}
]

response = client.chat.completions.create(
    model="deepseek-v4-pro",
    messages=messages,
    reasoning_effort="high",
    extra_body={"thinking": {"type": "enabled"}},
)

assistant_text = response.choices[0].message.content
messages.append({"role": "assistant", "content": assistant_text})
messages.append({"role": "user", "content": "再和论文 B 对比。"})
```

## 6. 工具调用场景的关键规则

当前项目后续会涉及工具调用，例如：

- PDF 文本读取工具
- 图片提取工具
- SQLite 精确检索
- Chroma 语义检索
- 论文知识 JSON 写入工具

在思考模式下，只要某一轮 assistant 触发了 `tool_calls`，后续请求必须完整回传该 assistant 消息中的：

- `content`
- `reasoning_content`
- `tool_calls`

否则 DeepSeek API 可能返回 `400` 错误。

推荐写法是直接追加 SDK 返回的完整 assistant 消息：

```python
response = client.chat.completions.create(
    model="deepseek-v4-pro",
    messages=messages,
    tools=tools,
    reasoning_effort="high",
    extra_body={"thinking": {"type": "enabled"}},
)

assistant_message = response.choices[0].message
messages.append(assistant_message)

if assistant_message.tool_calls:
    for tool_call in assistant_message.tool_calls:
        tool_result = run_project_tool(tool_call)
        messages.append({
            "role": "tool",
            "tool_call_id": tool_call.id,
            "content": tool_result,
        })
```

项目实现建议：

- 非工具对话：只保留 `content`，减少上下文污染。
- 工具调用对话：保留完整 assistant message，不要手动裁剪 `reasoning_content`。
- 写入长期记忆时，只写经过校验的论文事实、摘要、证据路径和用户可见回答，不写模型思考链。

## 7. LangChain 接入建议

如果使用 LangChain 的 OpenAI 兼容接口，可优先尝试 `ChatOpenAI`：

```python
import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()

llm = ChatOpenAI(
    model=os.environ.get("DEEPSEEK_MODEL", "deepseek-v4-pro"),
    api_key=os.environ["DEEPSEEK_API_KEY"],
    base_url=os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
    model_kwargs={
        "reasoning_effort": "high",
        "extra_body": {"thinking": {"type": "enabled"}},
    },
)

result = llm.invoke("请用中文总结这篇论文的三点贡献。")
print(result.content)
```

如果当前 LangChain 版本不接受 `extra_body`，建议在 `src/llm.py` 中封装 DeepSeek 原生 OpenAI SDK 调用，再由业务层调用该封装，避免被 LangChain 参数兼容性阻塞。

## 8. 建议封装接口

后续项目可以新增 `src/llm.py`，统一封装 DeepSeek 调用：

```python
import os
from openai import OpenAI


def get_deepseek_client() -> OpenAI:
    return OpenAI(
        api_key=os.environ["DEEPSEEK_API_KEY"],
        base_url=os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
    )


def call_deepseek(messages, *, tools=None, stream=False, effort="high"):
    client = get_deepseek_client()
    kwargs = {
        "model": os.environ.get("DEEPSEEK_MODEL", "deepseek-v4-pro"),
        "messages": messages,
        "reasoning_effort": effort,
        "extra_body": {"thinking": {"type": "enabled"}},
        "stream": stream,
    }
    if tools:
        kwargs["tools"] = tools
    return client.chat.completions.create(**kwargs)
```

论文分析模块、检索模块和 Agent 模块都应通过这个统一入口调用模型，避免各处散落 `base_url`、模型名和思考模式参数。

## 9. 当前项目落地建议

建议按以下顺序接入：

1. 新建 `.env`，写入 `DEEPSEEK_API_KEY`、`DEEPSEEK_BASE_URL`、`DEEPSEEK_MODEL`。
2. 新增 `src/config.py` 统一读取环境变量。
3. 新增 `src/llm.py` 封装 DeepSeek OpenAI SDK 调用。
4. 在论文分析流程中默认使用 `deepseek-v4-pro` + `thinking enabled` + `reasoning_effort high`。
5. 对简单任务提供可选 `deepseek-v4-flash` 配置，降低成本。
6. 工具调用流程中必须保留完整 assistant message，尤其是 `reasoning_content` 和 `tool_calls`。
7. 数据库存储只保存最终回答和可验证证据，不保存思维链。

