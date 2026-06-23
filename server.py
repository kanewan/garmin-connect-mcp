#!/usr/bin/env python3
"""MCP Server for Garmin Connect (China region).

Exposes Garmin Connect health/fitness data as MCP tools for Claude Code.

Environment variables:
    GARMIN_EMAIL    — Garmin Connect login email
    GARMIN_PASSWORD — Garmin Connect password
"""

import logging
import os
import sys
from datetime import date, datetime, timedelta

from garminconnect import (
    Garmin,
    GarminConnectAuthenticationError,
    GarminConnectConnectionError,
    GarminConnectTooManyRequestsError,
)
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

# ── Logging ──────────────────────────────────────────────────────────
logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger("garmin-mcp")
logger.setLevel(logging.INFO)

# ── Garmin client singleton ──────────────────────────────────────────
_api: Garmin | None = None


def _get_api() -> Garmin:
    """Return an authenticated Garmin client, creating it if needed."""
    global _api
    if _api is not None:
        return _api

    email = os.environ.get("GARMIN_EMAIL", "")
    password = os.environ.get("GARMIN_PASSWORD", "")

    if not email or not password:
        raise RuntimeError(
            "请设置环境变量 GARMIN_EMAIL 和 GARMIN_PASSWORD。\n"
            "例如: export GARMIN_EMAIL=your@email.com"
        )

    token_dir = os.path.join(os.path.expanduser("~"), ".garminconnect")
    os.makedirs(token_dir, exist_ok=True)

    _api = Garmin(email, password, is_cn=True)

    if _api.login():
        logger.info("✅ Garmin Connect (中国区) 登录成功")
    else:
        raise RuntimeError("❌ 登录失败，请检查账号密码或 MFA 验证")

    return _api


def _parse_date(date_str: str | None) -> str:
    """Parse a date string or return today's date in ISO format."""
    if date_str:
        try:
            return datetime.strptime(date_str, "%Y-%m-%d").strftime("%Y-%m-%d")
        except ValueError:
            raise ValueError(f"无效的日期格式: {date_str}，请使用 YYYY-MM-DD")
    return date.today().isoformat()


def _safe_call(fn, *args, **kwargs):
    """Wrap Garmin API calls with error handling."""
    try:
        result = fn(*args, **kwargs)
        return result
    except GarminConnectAuthenticationError as e:
        raise RuntimeError(f"Garmin 认证失败: {e}")
    except GarminConnectTooManyRequestsError as e:
        raise RuntimeError(f"请求过于频繁，请稍后再试: {e}")
    except GarminConnectConnectionError as e:
        raise RuntimeError(f"Garmin 连接错误: {e}")
    except Exception as e:
        raise RuntimeError(f"调用失败: {e}")


# ── MCP Server ───────────────────────────────────────────────────────
server = Server("garmin-connect")


@server.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="garmin_daily_summary",
            description="获取指定日期的 Garmin 每日摘要，包含步数、卡路里、距离、活动分钟数、心率等。日期格式 YYYY-MM-DD，不传则查今天。",
            inputSchema={
                "type": "object",
                "properties": {
                    "date": {
                        "type": "string",
                        "description": "查询日期，格式 YYYY-MM-DD，默认今天",
                    }
                },
            },
        ),
        Tool(
            name="garmin_heart_rate",
            description="获取指定日期的心率数据，包含静息心率、最大/最小心率等。日期格式：YYYY-MM-DD，默认今天。",
            inputSchema={
                "type": "object",
                "properties": {
                    "date": {
                        "type": "string",
                        "description": "查询日期，格式 YYYY-MM-DD，默认今天",
                    }
                },
            },
        ),
        Tool(
            name="garmin_sleep",
            description="获取指定日期的睡眠数据，包含深睡/浅睡/REM 时长、睡眠评分等。日期格式：YYYY-MM-DD，默认今天。",
            inputSchema={
                "type": "object",
                "properties": {
                    "date": {
                        "type": "string",
                        "description": "查询日期，格式 YYYY-MM-DD，默认今天",
                    }
                },
            },
        ),
        Tool(
            name="garmin_stress",
            description="获取指定日期的压力数据。日期格式：YYYY-MM-DD，默认今天。",
            inputSchema={
                "type": "object",
                "properties": {
                    "date": {
                        "type": "string",
                        "description": "查询日期，格式 YYYY-MM-DD，默认今天",
                    }
                },
            },
        ),
        Tool(
            name="garmin_body_composition",
            description="获取指定日期的身体成分数据：体重、BMI、体脂率、肌肉量等。日期格式：YYYY-MM-DD，默认今天。",
            inputSchema={
                "type": "object",
                "properties": {
                    "date": {
                        "type": "string",
                        "description": "查询日期，格式 YYYY-MM-DD，默认今天",
                    }
                },
            },
        ),
        Tool(
            name="garmin_spo2",
            description="获取指定日期的血氧饱和度 (SpO2) 数据。日期格式：YYYY-MM-DD，默认今天。",
            inputSchema={
                "type": "object",
                "properties": {
                    "date": {
                        "type": "string",
                        "description": "查询日期，格式 YYYY-MM-DD，默认今天",
                    }
                },
            },
        ),
        Tool(
            name="garmin_hrv",
            description="获取心率变异性 (HRV) 数据。日期格式：YYYY-MM-DD，默认今天。",
            inputSchema={
                "type": "object",
                "properties": {
                    "date": {
                        "type": "string",
                        "description": "查询日期，格式 YYYY-MM-DD，默认今天",
                    }
                },
            },
        ),
        Tool(
            name="garmin_respiration",
            description="获取呼吸频率数据。日期格式：YYYY-MM-DD，默认今天。",
            inputSchema={
                "type": "object",
                "properties": {
                    "date": {
                        "type": "string",
                        "description": "查询日期，格式 YYYY-MM-DD，默认今天",
                    }
                },
            },
        ),
        Tool(
            name="garmin_activities",
            description="获取最近的活动列表。可指定数量（默认 5）和活动类型（running/cycling/swimming/walking/hiking/all）。",
            inputSchema={
                "type": "object",
                "properties": {
                    "count": {
                        "type": "integer",
                        "description": "返回活动数量，默认 5，最大 20",
                    },
                    "activity_type": {
                        "type": "string",
                        "description": "活动类型过滤: running, cycling, swimming, walking, hiking, all（默认）",
                    },
                },
            },
        ),
        Tool(
            name="garmin_steps",
            description="获取指定日期范围内的步数详情。",
            inputSchema={
                "type": "object",
                "properties": {
                    "start_date": {
                        "type": "string",
                        "description": "开始日期，格式 YYYY-MM-DD，默认 7 天前",
                    },
                    "end_date": {
                        "type": "string",
                        "description": "结束日期，格式 YYYY-MM-DD，默认今天",
                    },
                },
            },
        ),
        Tool(
            name="garmin_weekly_stats",
            description="获取最近一周的运动统计摘要。",
            inputSchema={
                "type": "object",
                "properties": {},
            },
        ),
        Tool(
            name="garmin_personal_records",
            description="获取个人最佳记录（跑步最快配速、最长距离等）。",
            inputSchema={
                "type": "object",
                "properties": {},
            },
        ),
        Tool(
            name="garmin_calendar",
            description="获取指定月份的训练日历（已完成的训练和计划的训练）。",
            inputSchema={
                "type": "object",
                "properties": {
                    "year": {"type": "integer", "description": "年份，默认当前年"},
                    "month": {"type": "integer", "description": "月份 (1-12)，默认当前月"},
                },
            },
        ),
    ]


# ── Tool handlers ────────────────────────────────────────────────────

@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    import json

    try:
        api = _get_api()
    except Exception as e:
        return [TextContent(type="text", text=f"❌ 登录失败: {e}")]

    try:
        if name == "garmin_daily_summary":
            d = _parse_date(arguments.get("date"))
            data = _safe_call(api.get_user_summary, d)
            return [TextContent(type="text", text=_format_json(data))]

        elif name == "garmin_heart_rate":
            d = _parse_date(arguments.get("date"))
            data = _safe_call(api.get_heart_rates, d)
            # Extract key fields for readability
            summary = {
                "date": d,
                "restingHeartRate": data.get("restingHeartRate"),
                "minHeartRate": data.get("minHeartRate"),
                "maxHeartRate": data.get("maxHeartRate"),
                "lastSevenDaysAvgRestingHeartRate": data.get(
                    "lastSevenDaysAvgRestingHeartRate"
                ),
            }
            return [
                TextContent(
                    type="text",
                    text=f"📊 心率数据 ({d}):\n{_format_json(summary)}",
                )
            ]

        elif name == "garmin_sleep":
            d = _parse_date(arguments.get("date"))
            data = _safe_call(api.get_sleep_data, d)
            return [TextContent(type="text", text=_format_json(data))]

        elif name == "garmin_stress":
            d = _parse_date(arguments.get("date"))
            data = _safe_call(api.get_stress_data, d)
            return [TextContent(type="text", text=_format_json(data))]

        elif name == "garmin_body_composition":
            d = _parse_date(arguments.get("date"))
            data = _safe_call(api.get_body_composition, d)
            return [TextContent(type="text", text=_format_json(data))]

        elif name == "garmin_spo2":
            d = _parse_date(arguments.get("date"))
            data = _safe_call(api.get_spo2_data, d)
            return [TextContent(type="text", text=_format_json(data))]

        elif name == "garmin_hrv":
            d = _parse_date(arguments.get("date"))
            data = _safe_call(api.get_hrv_data, d)
            return [TextContent(type="text", text=_format_json(data))]

        elif name == "garmin_respiration":
            d = _parse_date(arguments.get("date"))
            data = _safe_call(api.get_respiration_data, d)
            return [TextContent(type="text", text=_format_json(data))]

        elif name == "garmin_activities":
            count = min(int(arguments.get("count", 5)), 20)
            act_type = arguments.get("activity_type", "all")
            data = _safe_call(api.get_activities, 0, count)

            # Build a readable summary
            lines = [f"🏃 最近 {len(data)} 条活动:\n"]
            for a in data:
                lines.append(
                    f"• {a.get('startTimeLocal','?')[:10]} | "
                    f"{_zh(a.get('activityType',{}).get('typeKey','?')):8s} | "
                    f"{_fmt_dist(a.get('distance',0)):8s} | "
                    f"{_fmt_dur(a.get('duration',0)):8s} | "
                    f"❤️ {a.get('averageHR','?')} bpm"
                )
            return [TextContent(type="text", text="\n".join(lines))]

        elif name == "garmin_steps":
            start = _parse_date(arguments.get("start_date") or
                                (date.today() - timedelta(days=7)).isoformat())
            end = _parse_date(arguments.get("end_date"))
            data = _safe_call(api.get_steps_data, start, end)
            return [TextContent(type="text", text=_format_json(data))]

        elif name == "garmin_weekly_stats":
            data = _safe_call(api.get_stats, date.today().isoformat())
            return [TextContent(type="text", text=_format_json(data))]

        elif name == "garmin_personal_records":
            data = _safe_call(api.get_personal_record)
            lines = ["🏆 个人记录:\n"]
            if isinstance(data, list):
                for r in data:
                    lines.append(
                        f"• {r.get('activityType', '?')}: "
                        f"{r.get('recordValue', '?')} "
                        f"({r.get('recordType', '?')})"
                    )
            return [TextContent(type="text", text="\n".join(lines))]

        elif name == "garmin_calendar":
            year = int(arguments.get("year", date.today().year))
            month = int(arguments.get("month", date.today().month))
            data = _safe_call(api.get_calendar, year, month)
            return [TextContent(type="text", text=_format_json(data))]

        else:
            return [TextContent(type="text", text=f"未知工具: {name}")]

    except Exception as e:
        return [TextContent(type="text", text=f"❌ 错误: {e}")]


# ── Helpers ───────────────────────────────────────────────────────────

def _format_json(obj) -> str:
    import json as _json
    return _json.dumps(obj, ensure_ascii=False, indent=2, default=str)


def _zh(key: str) -> str:
    """Translate common activity type keys to Chinese."""
    return {
        "running": "跑步",
        "cycling": "骑行",
        "swimming": "游泳",
        "walking": "步行",
        "hiking": "徒步",
        "strength_training": "力量训练",
        "yoga": "瑜伽",
        "other": "其他",
    }.get(key, key)


def _fmt_dist(meters: float) -> str:
    if not meters:
        return "—"
    if meters >= 1000:
        return f"{meters/1000:.2f} km"
    return f"{meters:.0f} m"


def _fmt_dur(seconds: float) -> str:
    if not seconds:
        return "—"
    h, r = divmod(int(seconds), 3600)
    m, s = divmod(r, 60)
    if h:
        return f"{h}h{m:02d}m"
    return f"{m}m{s:02d}s"


# ── Entrypoint ────────────────────────────────────────────────────────

async def main():
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
