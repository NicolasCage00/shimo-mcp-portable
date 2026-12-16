import json, os, subprocess, sys
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass
SERVER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shimo_mcp_server.py')
PYTHON = sys.executable
class ShimoMCP:
    def __init__(self):
        self.p = None; self.rid = 0
    def __enter__(self):
        self.p = subprocess.Popen([PYTHON, SERVER], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, text=True, encoding='utf-8', bufsize=1)
        self._send({'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2024-11-05','capabilities':{},'clientInfo':{'name':'dsh','version':'1'}}})
        self._recv(1); self.rid = 1
        self.p.stdin.write(json.dumps({'jsonrpc':'2.0','method':'notifications/initialized','params':{}})+'\n'); self.p.stdin.flush()
        return self
    def __exit__(self, *a):
        if self.p:
            try: self.p.terminate()
            except Exception: pass
    def _send(self, obj):
        self.p.stdin.write(json.dumps(obj, ensure_ascii=False)+'\n'); self.p.stdin.flush()
    def _recv(self, rid):
        while True:
            line = self.p.stdout.readline()
            if not line: raise RuntimeError('MCP server closed')
            obj = json.loads(line)
            if obj.get('id') == rid: return obj
    def call(self, name, arguments=None):
        self.rid += 1
        self._send({'jsonrpc':'2.0','id':self.rid,'method':'tools/call','params':{'name':name,'arguments':arguments or {}}})
        obj = self._recv(self.rid); res = obj.get('result',{})
        if res.get('isError'): raise RuntimeError(res['content'][0].get('text','MCP error'))
        text = res.get('content',[{}])[0].get('text','')
        try: return json.loads(text)
        except Exception: return text
if __name__ == '__main__':
    with ShimoMCP() as c:
        print(json.dumps(c.call(sys.argv[1], json.loads(sys.argv[2]) if len(sys.argv)>2 else {}), ensure_ascii=False, indent=2))
