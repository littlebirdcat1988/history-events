#!/usr/bin/env python3
import argparse
import concurrent.futures
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request


API_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
DEFAULT_MODEL = os.getenv("QWEN_MODEL", "qwen-plus")
FIELDS = ["time", "place", "both_parties", "result", "description"]
SYSTEM_PROMPT = (
    "你是事件抽取器。只返回JSON对象:{\"events\":[...]}。"
    "逐行处理输入，每行都必须检查，优先抽取每行开头标题里的主事件，不要只概括全文。"
    "字段:source_line,time,place,both_parties,result,description。"
    "both_parties是事件参与主体，可含国家、地区、人、组织等，"
    "用JSON数组字符串表示，如\"[\\\"中国\\\",\\\"苏联\\\"]\"，无则\"[]\"。"
    "place优先取事件发生地；若标题只有国家/地区身份，如美国副总统，可用该国家/地区。"
    "只要一行标题中能推断time/place/description就必须返回，不要因信息不完美而漏掉。"
    "规则:必须有time/place/description才记录; result可空; "
    "按time/place/both_parties/result完全相同去重; description极简。"
)
PLACE_WORDS = (
    "中国|美国|英国|法国|德国|奥地利|苏联|俄国|俄罗斯|日本|韩国|朝鲜|印度|意大利|西班牙|"
    "葡萄牙|荷兰|比利时|瑞士|波兰|捷克|土耳其|埃及|伊朗|伊拉克|越南|泰国|缅甸|"
    "北京|上海|天津|重庆|纽约|伦敦|巴黎|柏林|维也纳|莫斯科|东京|华盛顿|勒芒|"
    "河北|河南|山东|山西|陕西|四川|广东|广西|江苏|浙江|福建|湖北|湖南|云南|贵州|"
    "辽宁|吉林|黑龙江|甘肃|青海|新疆|西藏|内蒙古|香港|澳门|台湾"
)


def read_text(path):
    for enc in ("utf-8", "utf-8-sig", "gb18030"):
        try:
            with open(path, "r", encoding=enc) as f:
                return f.read()
        except UnicodeDecodeError:
            continue
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def line_batches(text, batch_size):
    lines = [(i, x.strip()) for i, x in enumerate(text.splitlines(), 1) if x.strip()]
    return [lines[i : i + batch_size] for i in range(0, len(lines), batch_size)]


def format_batch(batch):
    return "\n".join(f"{i}. {line}" for i, line in batch)


def call_qwen(text, api_key, model, timeout, retries):
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": text},
        ],
        "temperature": 0,
        "response_format": {"type": "json_object"},
    }
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        API_URL,
        data=data,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    for n in range(retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            return body["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", errors="ignore")
            if e.code < 500 or n == retries:
                raise RuntimeError(f"Qwen API HTTP {e.code}: {detail}") from e
        except Exception:
            if n == retries:
                raise
        time.sleep(2**n)


def parse_events(content):
    content = content.strip()
    try:
        obj = json.loads(content)
    except json.JSONDecodeError:
        start, end = content.find("["), content.rfind("]")
        if start == -1 or end == -1 or end <= start:
            raise
        obj = json.loads(content[start : end + 1])
    if isinstance(obj, dict):
        for key in ("events", "data", "result", "items"):
            if isinstance(obj.get(key), list):
                obj = obj[key]
                break
    if not isinstance(obj, list):
        return []
    rows = []
    for item in obj:
        if not isinstance(item, dict):
            continue
        row = {k: norm_value(item.get(k, "")) for k in FIELDS}
        row["both_parties"] = norm_parties(item.get("both_parties", ""))
        row["_source_line"] = norm_line_no(item.get("source_line"))
        if row["time"] and row["place"] and row["description"]:
            rows.append(row)
    return rows


def norm_line_no(value):
    try:
        return int(str(value).strip())
    except Exception:
        return None


def norm_value(value):
    if value is None:
        return ""
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False)
    return str(value).strip()


def norm_parties(value):
    if value is None or value == "":
        return "[]"
    if isinstance(value, list):
        return json.dumps([str(x).strip() for x in value if str(x).strip()], ensure_ascii=False)
    if isinstance(value, str):
        value = value.strip()
        if not value:
            return "[]"
        try:
            arr = json.loads(value)
            if isinstance(arr, list):
                return json.dumps([str(x).strip() for x in arr if str(x).strip()], ensure_ascii=False)
        except json.JSONDecodeError:
            pass
        return json.dumps([x.strip() for x in value.replace("，", ",").split(",") if x.strip()], ensure_ascii=False)
    return json.dumps([str(value).strip()], ensure_ascii=False)


def fallback_event(line_no, line):
    m = re.match(r"^\s*((?:公元前)?\d{1,4}年(?:\d{1,2}月(?:\d{1,2}日)?)?)\s*(.+)$", line)
    if not m:
        return None
    time_value, rest = m.group(1), m.group(2).strip()
    title = rest.split(maxsplit=1)[0].split("...")[0].split("。")[0].strip()
    place_match = re.search(PLACE_WORDS, title)
    if not place_match:
        return None
    return {
        "time": time_value,
        "place": place_match.group(0),
        "both_parties": "[]",
        "result": "",
        "description": title,
        "_source_line": line_no,
        "_fallback": True,
    }


def parse_qwen_output(content):
    try:
        return parse_events(content)
    except Exception as e:
        print(f"警告: 模型返回解析失败，已跳过本次返回: {e}", file=sys.stderr)
        return []


def attach_single_line_no(rows, batch):
    if len(batch) == 1:
        line_no = batch[0][0]
        for row in rows:
            if not row.get("_source_line"):
                row["_source_line"] = line_no
    return rows


def extract_batch(batch, api_key, args):
    rows = parse_qwen_output(call_qwen(format_batch(batch), api_key, args.model, args.timeout, args.retries))
    rows = attach_single_line_no(rows, batch)
    got = {r.get("_source_line") for r in rows if r.get("_source_line")}
    missing = [(i, line) for i, line in batch if i not in got]
    fallback_count = 0
    if args.retry_missing:
        for item in missing:
            one_rows = parse_qwen_output(call_qwen(format_batch([item]), api_key, args.model, args.timeout, args.retries))
            one_rows = attach_single_line_no(one_rows, [item])
            if one_rows:
                rows.extend(one_rows)
                got.update(r.get("_source_line") for r in one_rows if r.get("_source_line"))
                continue
            fb = fallback_event(*item)
            if fb:
                rows.append(fb)
                fallback_count += 1
    return rows, fallback_count


def dedupe(rows):
    seen, out = set(), []
    for r in rows:
        key = tuple(r[k] for k in ("time", "place", "both_parties", "result"))
        if key not in seen:
            seen.add(key)
            out.append(r)
    return out


def progress(done, total, rows_count, fallback_count, start_time, force=False):
    if not force and done < total:
        return
    elapsed = max(time.time() - start_time, 0.001)
    speed = done / elapsed
    print(
        f"进度: {done}/{total} 行，已抽取 {rows_count} 条，兜底 {fallback_count} 条，"
        f"耗时 {elapsed:.1f}s，速度 {speed:.2f} 行/s",
        file=sys.stderr,
        flush=True,
    )


def event_id(row):
    seed = f"{row.get('time', '').strip()}|{row.get('description', '').strip()}"
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()


def save_mongodb(rows, uri, db_name, collection_name):
    try:
        from pymongo import MongoClient, UpdateOne
    except ImportError as e:
        raise RuntimeError("缺少 pymongo，请先执行: pip install pymongo --break-system-packages") from e

    client = MongoClient(uri)
    col = client[db_name][collection_name]
    col.create_index("_id", unique=True)
    ops = []
    for row in rows:
        doc = {k: row.get(k, "") for k in FIELDS}
        doc["_id"] = event_id(row)
        ops.append(
            UpdateOne(
                {"_id": doc["_id"]},
                {
                    "$set": doc,
                    "$setOnInsert": {"is_deleted": 0, "is_dealed": 0},
                },
                upsert=True,
            )
        )
    if not ops:
        return {"matched": 0, "modified": 0, "upserted": 0}
    result = col.bulk_write(ops, ordered=False)
    client.close()
    return {
        "matched": result.matched_count,
        "modified": result.modified_count,
        "upserted": len(result.upserted_ids or {}),
    }


def main():
    p = argparse.ArgumentParser(description="用阿里千问抽取历史事件并写入MongoDB")
    p.add_argument("-i", "--input", default="test.txt")
    p.add_argument("--model", default=DEFAULT_MODEL)
    p.add_argument("--mongo-uri", default=os.getenv("MONGODB_URI", "mongodb://localhost:27017"))
    p.add_argument("--mongo-db", default=os.getenv("MONGODB_DB", "history_events"))
    p.add_argument("--mongo-collection", default=os.getenv("MONGODB_COLLECTION", "events"))
    p.add_argument("--line-batch-size", type=int, default=1)
    p.add_argument("--retry-missing", action=argparse.BooleanOptionalAction, default=True)
    p.add_argument("--progress-every", type=int, default=10)
    p.add_argument("--max-workers", type=int, default=3)
    p.add_argument("--timeout", type=int, default=120)
    p.add_argument("--retries", type=int, default=2)
    args = p.parse_args()

    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key:
        sys.exit("缺少环境变量 DASHSCOPE_API_KEY")
    if not os.path.exists(args.input):
        sys.exit(f"找不到输入文件: {args.input}")

    text = read_text(args.input)
    batches = line_batches(text, args.line_batch_size)
    total_lines = sum(len(x) for x in batches)
    all_rows, fallback_count, done_lines = [], 0, 0
    next_report = max(args.progress_every, 1)
    start_time = time.time()
    print(
        f"开始处理: 共 {total_lines} 行，批大小 {args.line_batch_size}，并发 {args.max_workers}，"
        f"漏行重试 {'开启' if args.retry_missing else '关闭'}",
        file=sys.stderr,
        flush=True,
    )

    if args.max_workers <= 1:
        for batch in batches:
            rows, count = extract_batch(batch, api_key, args)
            all_rows.extend(rows)
            fallback_count += count
            done_lines += len(batch)
            if done_lines >= next_report or done_lines == total_lines:
                progress(done_lines, total_lines, len(all_rows), fallback_count, start_time, True)
                while next_report <= done_lines:
                    next_report += max(args.progress_every, 1)
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.max_workers) as ex:
            futs = {ex.submit(extract_batch, batch, api_key, args): len(batch) for batch in batches}
            for fut in concurrent.futures.as_completed(futs):
                rows, count = fut.result()
                all_rows.extend(rows)
                fallback_count += count
                done_lines += futs[fut]
                if done_lines >= next_report or done_lines == total_lines:
                    progress(done_lines, total_lines, len(all_rows), fallback_count, start_time, True)
                    while next_report <= done_lines:
                        next_report += max(args.progress_every, 1)

    all_rows.sort(key=lambda x: (x.get("_source_line") or 10**12, x.get("time", "")))
    rows = dedupe(all_rows)
    result = save_mongodb(rows, args.mongo_uri, args.mongo_db, args.mongo_collection)
    print(
        f"完成: MongoDB {args.mongo_db}.{args.mongo_collection}，事件数: {len(rows)}，"
        f"新增 {result['upserted']}，更新 {result['modified']}，已存在 {result['matched']}"
    )
    if fallback_count:
        print(f"提示: {fallback_count} 条为兜底事件，建议人工复核。")


if __name__ == "__main__":
    main()
