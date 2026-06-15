# history-events

用阿里千问从 `test.txt` 抽取事件，并写入 MongoDB。

## 使用方法

1. 配置 API Key：

```bash
export DASHSCOPE_API_KEY="你的DashScope API Key"
```

2. 安装依赖：

```bash
pip install pymongo --break-system-packages
```

3. 配置 MongoDB：

```bash
export MONGODB_URI="mongodb://localhost:27017"
export MONGODB_DB="history_events"
export MONGODB_COLLECTION="events"
```

4. 将 `test.txt` 放在本目录。

5. 运行：

```bash
python3 extract_events.py -i test.txt
```

运行时会输出进度，例如已处理行数、已抽取事件数、兜底事件数、耗时和速度。默认每 10 行提示一次：

```bash
python3 extract_events.py -i test.txt --progress-every 10
```

脚本默认开启 3 个并发请求来提升速度：

```bash
python3 extract_events.py -i test.txt --max-workers 3
```

如果遇到接口限流，可以降低并发：

```bash
python3 extract_events.py -i test.txt --max-workers 1
```

脚本默认逐行传给模型，优先保证不漏事件：

```bash
python3 extract_events.py -i test.txt
```

如果想降低调用次数，可以调大批次，但召回率可能下降：

```bash
python3 extract_events.py -i test.txt --line-batch-size 5
```

默认开启漏行重试：如果某一行没有返回事件，会自动对该行单独再请求一次。可以关闭，但不建议：

```bash
python3 extract_events.py -i test.txt --no-retry-missing
```

如果你的阿里控制台里模型 ID 不是默认的 `qwen-plus`，可以指定模型：

```bash
python3 extract_events.py -i test.txt --model "你的模型ID"
```

也可以使用环境变量：

```bash
export QWEN_MODEL="你的模型ID"
python3 extract_events.py
```

## 输出字段

MongoDB 文档写入到默认集合 `history_events.events`，也可以用 `--mongo-db` 和 `--mongo-collection` 指定。文档结构包含：

- `_id`：用 `time + description` 作为种子生成的 SHA-256 唯一 ID
- `time`
- `place`
- `both_parties`：事件参与主体，可以是国家、地区、人、组织等多个主体，保存为 JSON 数组字符串，例如 `["中国","苏联"]`；没有明确参与方时为 `[]`
- `result`
- `description`
- `is_deleted`：默认 `0`，表示数据是否删除
- `is_dealed`：默认 `0`，表示是否完成下游的数据处理

写入使用 upsert。如果同一个 `_id` 已存在，会更新 `time/place/both_parties/result/description`，但不会重置已有的 `is_deleted` 和 `is_dealed`。

脚本只保留同时具备 `time`、`place`、`description` 的事件，并按 `time`、`place`、`both_parties`、`result` 四个字段完全一致进行去重。

抽取时会优先识别每行开头标题里的主事件。例如 `1825年美国副总统丹尼尔·汤普金斯去世` 会作为一条主事件处理，地点可取标题中的国家/地区信息。

如果模型重试后仍漏掉某行，脚本会尝试根据行首标题生成兜底事件，并在控制台输出“建议人工复核”的提示。
