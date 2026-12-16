#!/usr/bin/env python3
"""把当前设备的 Python 与 shimo_mcp_server.py 的绝对路径写进 DSH 插件配置。

用法（在解压后的 shimo-mcp-portable 目录里）：
    python3 prepare_bundle.py        # Windows 用: py prepare_bundle.py
"""
import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
bundle = here / "dsh-shimo-mcp"
server = here / "shimo_mcp_server.py"

if not server.exists():
    raise SystemExit(f"找不到 {server}")

patch = "\n".join([
    "- insert:",
    "    - id: shimo-mcp",
    "      name: '@deepseek-ai/dsh-mcp-client'",
    "      config:",
    "        serverName: shimo",
    "        transport: stdio",
    f"        command: {json.dumps(sys.executable)}",
    "        args:",
    f"          - {json.dumps(str(server))}",
    "        env:",
    "          SHIMO_MCP_HEADLESS: 'true'",
    f"        cwd: {json.dumps(str(here))}",
    "        toolCallTimeoutMs: 180000",
    "        startupTimeoutMs: 30000",
    "        failOnStartupError: true",
    "",
])
(bundle / "cordis.patch.yml").write_text(patch, encoding="utf-8")

print("已写入:", bundle / "cordis.patch.yml")
print("python:", sys.executable)
print("server:", server)
print()
print("下一步: 打开 DSH → 插件(Plugins) → 添加插件(Add plugin) → 选择这个目录:")
print("   ", bundle)
