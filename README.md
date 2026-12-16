# 石墨文档 MCP · 便携版

把石墨文档 / 表格的读取能力接到 DSH（或其他支持 MCP 的客户端）。
本包**只有代码和说明，不含任何登录凭证**，登录请在新设备上做一次。

## 包里有什么

| 文件 | 作用 |
|---|---|
| `shimo_mcp_server.py` | MCP 服务端（stdio），核心 |
| `shimo_login.py` | 登录助手：打开浏览器登录石墨，把登录态保存到本机 `pwprofile/` |
| `mcp_client.py` | 命令行测试客户端 |
| `prepare_bundle.py` | 一键把本机路径写进 DSH 插件配置 |
| `dsh-shimo-mcp/` | DSH 插件（配置型 bundle），装完 DSH 里出现 `mcp__shimo__*` 工具 |
| `requirements.txt` | `playwright` |

## 第一步：解压 + 装依赖

建议解压到 `~/shimo_work`（Windows：`%USERPROFILE%\shimo_work`，路径别带空格最好）。

**macOS / Linux**
```bash
cd ~/shimo_work
python3 -m pip install -r requirements.txt
python3 -m playwright install chromium
```

**Windows（PowerShell）**
```powershell
cd $HOME\shimo_work
py -m pip install -r requirements.txt
py -m playwright install chromium
```

> 已在别的设备配过环境可以跳过重装。

**Windows 全套命令（PowerShell，可按顺序盲抄）**
```powershell
cd $HOME\shimo_work
Expand-Archive .\shimo-mcp-portable.zip -DestinationPath .
cd .\shimo-mcp-portable

py -m pip install -r requirements.txt
py -m playwright install chromium
py shimo_login.py
py mcp_client.py shimo_status
py prepare_bundle.py
```

Windows 需要先装 Python 3.9+（https://www.python.org/downloads/windows/ ，安装时勾选
「Add python.exe to PATH」）。Windows 上所有命令都用 `py` 代替 `python3`。

也可以直接**双击 `windows_setup.bat`**，它会自动按顺序跑完上面 5 条命令（装依赖 → 装浏览器 → 登录 → 验证 → 生成路径）。

## 第二步：登录石墨（每台设备只需一次）

```bash
python3 shimo_login.py        # Windows: py shimo_login.py
```

会弹出一个浏览器 → 用微信扫码或手机号登录 shimo.im → 回到终端按回车。
登录态保存在本目录 `pwprofile/`（只在本机，不会上传）。
登录过期后重新跑一次这条命令即可。

## 第三步：验证

```bash
python3 mcp_client.py shimo_status
```

返回你的石墨账号信息就说明 OK。

## 第四步：接入 DSH

1. 在本目录运行一次（把本机 Python / 脚本路径写进插件配置）：
   ```bash
   python3 prepare_bundle.py        # Windows: py prepare_bundle.py
   ```
2. 打开 DSH → **插件（Plugins）→ 添加插件（Add plugin）→ 选择 `dsh-shimo-mcp` 这个文件夹**。
3. 新开一个会话，工具列表里应能看到 `mcp__shimo__shimo_status` 等。

> 以后挪了目录，重新跑一次 `prepare_bundle.py` 再重装这个插件即可。

## 对接其他 MCP 客户端（Claude Desktop 等）

在它的 MCP 配置里加（把 python 路径和脚本路径换成那台机器的真实路径）：

```json
{
  "mcpServers": {
    "shimo": {
      "command": "/usr/bin/python3",
      "args": ["/Users/你/shimo_work/shimo_mcp_server.py"],
      "env": { "SHIMO_MCP_HEADLESS": "true" }
    }
  }
}
```

Windows 上 `command` 用 `py` 或 python.exe 的完整路径。

## 可用工具

`shimo_status`、`shimo_list_recent`、`shimo_search_docs`、`shimo_get_file`、`shimo_list_sheets`、`shimo_read_sheet`、`shimo_find_rows`、`shimo_export_csv`

## 环境变量（可选）

- `SHIMO_MCP_PROFILE`：登录态目录，默认脚本旁边的 `pwprofile/`
- `SHIMO_MCP_EXPORT_DIR`：CSV 导出目录，默认脚本旁边的 `exports/`
- `SHIMO_MCP_HEADLESS`：`true`=无头模式（默认），`false`=显示浏览器窗口

## 常见问题

- `ModuleNotFoundError: No module named 'playwright'` → 先 `python3 -m pip install -r requirements.txt`
- 提示浏览器不存在 → `python3 -m playwright install chromium`
- 报 `Shimo login not available` → 登录过期，重新运行 `python3 shimo_login.py`
- 想调试 → 设 `SHIMO_MCP_HEADLESS=false` 再跑
