import os, sys
from playwright.sync_api import sync_playwright
try:
    sys.stdin.reconfigure(encoding='utf-8'); sys.stdout.reconfigure(encoding='utf-8'); sys.stderr.reconfigure(encoding='utf-8')
except Exception:
    pass
BASE=os.path.dirname(os.path.abspath(__file__))
PROFILE=os.environ.get('SHIMO_MCP_PROFILE',os.path.join(BASE,'pwprofile'))
with sync_playwright() as p:
    ctx=p.chromium.launch_persistent_context(PROFILE,headless=False,args=['--no-first-run','--no-default-browser-check'])
    page=ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto('https://shimo.im/recent',wait_until='domcontentloaded',timeout=60000)
    print('Browser opened. Log in to Shimo if needed, then press Enter here to save the session.')
    input()
    print('Profile saved:',PROFILE)
    ctx.close()
