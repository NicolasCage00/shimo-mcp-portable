# 石墨文档 MCP（shimo）

通过本机 Playwright 浏览器登录态访问 shimo.im，把石墨文档 / 表格的读取能力接入会话。
工具名形如 `mcp__shimo__shimo_status`。

## 前置

1. 已解压便携包并安装依赖（`pip install -r requirements.txt`、`python3 -m playwright install chromium`）
2. 已运行 `python3 shimo_login.py` 登录过一次（登录态存在本机 `pwprofile/`，不会上传）

登录过期后重新运行 `python3 shimo_login.py` 即可。

## 工具

| 工具 | 用途 |
|---|---|
| `shimo_status` | 检查登录状态，返回当前石墨账号 |
| `shimo_list_recent` | 列出最近访问的石墨文件 |
| `shimo_search_docs` | 按文件名关键字搜索最近文件 |
| `shimo_get_file` | 按 GUID 获取文件元信息 |
| `shimo_list_sheets` | 列出表格里的所有工作表（tab） |
| `shimo_read_sheet` | 读取某个工作表（支持 start_row / max_rows / max_cols） |
| `shimo_find_rows` | 在工作表中搜索文本并返回匹配行 |
| `shimo_export_csv` | 把工作表导出为 UTF-8 CSV |

## 路径

本 bundle 的 `cordis.patch.yml` 由解压目录里的 `prepare_bundle.py` 生成，
里面写的是那台设备上的 Python 与 `shimo_mcp_server.py` 的绝对路径。
换设备 / 挪目录后，重新运行一次 `python3 prepare_bundle.py`。
