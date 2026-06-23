#!/usr/bin/env python3
"""Garmin Connect 初始化登录脚本（处理 MFA 验证码）。

运行一次，完成首次登录并缓存 token，之后 MCP server 就能直接用了。
"""

import os
import sys

from garminconnect import (
    Garmin,
    GarminConnectAuthenticationError,
    GarminConnectConnectionError,
    GarminConnectTooManyRequestsError,
)

EMAIL = os.environ.get("GARMIN_EMAIL") or input("Garmin 邮箱: ").strip()
PASSWORD = os.environ.get("GARMIN_PASSWORD") or input("Garmin 密码: ").strip()


def get_mfa():
    """交互式获取 MFA 验证码"""
    return input("请输入 Garmin 验证码 (MFA): ").strip()


print("正在登录 Garmin Connect (中国区)...")
try:
    api = Garmin(EMAIL, PASSWORD, is_cn=True, prompt_mfa=get_mfa)
    api.login()
    print("✅ 登录成功！Token 已缓存到 ~/.garminconnect/")
    print("现在可以在 Claude Code 中直接调用 Garmin 相关工具了。")

    # 快速测试
    from datetime import date
    summary = api.get_user_summary(date.today().isoformat())
    steps = summary.get("totalSteps", "?")
    cals = summary.get("totalKilocalories", "?")
    print(f"\n📊 今日数据预览: {steps} 步, {cals} 千卡")

except GarminConnectAuthenticationError as e:
    print(f"❌ 认证失败: {e}")
    sys.exit(1)
except GarminConnectTooManyRequestsError as e:
    print(f"❌ 请求太频繁: {e}")
    sys.exit(1)
except GarminConnectConnectionError as e:
    print(f"❌ 连接错误: {e}")
    sys.exit(1)
except Exception as e:
    print(f"❌ 错误: {e}")
    sys.exit(1)
