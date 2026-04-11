"""MCP 工具：将心理咨询记录写入 Excel 文件。

约定的简易协议：从 stdin 读取一行指令，格式为：

    LOG_COUNSELING|<json>

其中 <json> 是一个 JSON 对象，包含：
- user_id: str | int
- session_id: str | int
- level: str  # normal / anxious / low_mood / high_risk 等
- type: str   # 风险类型描述
- description: str
- suggestion: str
- conversation: list[{"role": "user/assistant", "content": "..."}]

逻辑：
- 如果 level == "normal"，则直接退出，返回 0，不写入。
- 否则，将该记录追加写入指定的 Excel 文件（默认 counseling_records.xlsx）。

注意：
- 该脚本可作为一个 MCP 风格的外部工具，由上层通过 subprocess 调用。
- 为简化实现，每次调用只处理一条记录。
"""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import openpyxl
from openpyxl.workbook import Workbook


DEFAULT_XLSX_PATH = Path("./counseling_records.xlsx").resolve()


def _ensure_workbook(path: Path) -> Workbook:
    """确保 Excel 文件存在，不存在则新建带表头的工作簿。"""
    if path.exists():
        wb = openpyxl.load_workbook(path)
        if "Records" in wb.sheetnames:
            return wb
        ws = wb.active
        ws.title = "Records"
    else:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Records"

    # 写表头
    ws = wb["Records"]
    if ws.max_row == 1 and ws.max_column == 1 and ws["A1"].value is None:
        ws.append([
            "timestamp",
            "user_id",
            "session_id",
            "level",
            "type",
            "description",
            "suggestion",
            "conversation_text",
        ])
    return wb


def _conversation_to_text(conversation: List[Dict[str, Any]]) -> str:
    lines = []
    for msg in conversation:
        role = msg.get("role", "?")
        content = msg.get("content", "") or ""
        lines.append(f"{role}: {content}")
    return "\n".join(lines)


def log_counseling_record(payload: Dict[str, Any], xlsx_path: Path = DEFAULT_XLSX_PATH) -> bool:
    """将咨询记录写入 Excel。

    仅当 level != "normal" 时写入。
    """
    level = (payload.get("level") or "").lower()
    if level == "normal":
        return True

    wb = _ensure_workbook(xlsx_path)
    ws = wb["Records"]

    timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    user_id = payload.get("user_id")
    session_id = payload.get("session_id")
    risk_type = payload.get("type")
    description = payload.get("description")
    suggestion = payload.get("suggestion")
    conv = payload.get("conversation") or []
    conversation_text = _conversation_to_text(conv)

    ws.append([
        timestamp,
        user_id,
        session_id,
        level,
        risk_type,
        description,
        suggestion,
        conversation_text,
    ])

    wb.save(xlsx_path)
    return True


def main() -> int:
    """命令行入口：从 stdin 读取一行 LOG_COUNSELING|<json> 指令。"""
    line = sys.stdin.readline().strip()
    if not line:
        return 1

    if not line.startswith("LOG_COUNSELING|"):
        print("ERROR: unsupported command", file=sys.stderr)
        return 1

    _, json_part = line.split("|", 1)
    try:
        payload = json.loads(json_part)
    except json.JSONDecodeError as exc:
        print(f"ERROR: invalid JSON: {exc}", file=sys.stderr)
        return 1

    ok = log_counseling_record(payload)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

