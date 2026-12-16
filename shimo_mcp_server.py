import sys, os, json, time, csv, re
from playwright.sync_api import sync_playwright
try:  # Windows: force UTF-8 on stdio so Chinese JSON survives
    sys.stdin.reconfigure(encoding='utf-8')
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
except Exception:
    pass
BASE=os.path.dirname(os.path.abspath(__file__))
PROFILE=os.environ.get('SHIMO_MCP_PROFILE',os.path.join(BASE,'pwprofile'))
HEADLESS=os.environ.get('SHIMO_MCP_HEADLESS','1').lower() not in ('0','false','no')
EXPORT_DIR=os.environ.get('SHIMO_MCP_EXPORT_DIR',os.path.join(BASE,'exports'))
os.makedirs(EXPORT_DIR,exist_ok=True)
def log(*a): print(*a,file=sys.stderr,flush=True)
class ShimoBrowser:
    def __init__(self):
        self.pw=None; self.ctx=None; self.page=None; self.guid=None
    def ensure(self):
        if self.ctx is not None and self.page is not None and not self.page.is_closed():
            return
        self.pw=sync_playwright().start()
        self.ctx=self.pw.chromium.launch_persistent_context(PROFILE,headless=HEADLESS,args=['--no-first-run','--no-default-browser-check'])
        self.page=self.ctx.pages[0] if self.ctx.pages else self.ctx.new_page()
        self.page.goto('https://shimo.im/recent',wait_until='domcontentloaded',timeout=60000)
        self.page.wait_for_timeout(2500)
        try:
            raw=self.page.evaluate("""async () => { const r=await fetch('/lizard-api/users/me',{credentials:'include'}); return await r.text(); }""")
            me=json.loads(raw)
            if not me.get('id'): raise RuntimeError('not logged in')
        except Exception as e:
            raise RuntimeError('Shimo login not available. Set SHIMO_MCP_HEADLESS=0 and log in once. '+str(e))
    def api_text(self,url):
        self.ensure()
        return self.page.evaluate("""async (u) => { const r=await fetch(u,{credentials:'include'}); return await r.text(); }""",url)
    def current_user(self):
        return json.loads(self.api_text('/lizard-api/users/me'))
    def recent_files(self,limit=200):
        txt=self.api_text('/lizard-api/files?type=used&limit=%d'%int(limit))
        return json.loads(txt).get('list',[])
    def file_meta(self,guid):
        u='/lizard-api/files/%s?_t=%d&collaboratorCount=true&encryptedContentUrl=true'%(guid,int(time.time()*1000))
        return json.loads(self.api_text(u))
    def open_sheet(self,guid):
        self.ensure()
        if self.guid==guid and self.page is not None and not self.page.is_closed():
            return
        self.page.goto('https://shimo.im/sheets/%s/MODOC'%guid,wait_until='domcontentloaded',timeout=60000)
        self.page.wait_for_selector('.sm-sheet-view',state='attached',timeout=60000)
        self.page.wait_for_timeout(5000)
        self.guid=guid
    def list_sheets(self,guid):
        self.open_sheet(guid)
        return self.page.evaluate("""() => {
          let ev=document.querySelector('.sm-sheet-view');
          if(ev===null) throw new Error('sheet view not found');
          let rk=Object.keys(ev).find(k=>k.startsWith('__reactInternalInstance'));
          let f=ev[rk]; while(f && f.tag>1) f=f.return;
          let U=f.memoizedProps.U; let out=[];
          let arr=U._AS.getSheets();
          for(let i=0;i<arr.length;i++){
            let s=arr[i], w=s._AGS;
            out.push({index:i,name:s.name,id:s.id,rows:w.a(),cols:w.b()});
          }
          return out;
        }""")
    def activate_sheet(self,name):
        self.page.get_by_title(str(name),exact=True).click()
        self.page.wait_for_timeout(2500)
    def read_sheet(self,guid,sheet='',start_row=0,max_rows=200,max_cols=100):
        self.open_sheet(guid)
        if sheet and not str(sheet).isdigit():
            self.activate_sheet(str(sheet))
        args={'sheet':str(sheet or ''),'start_row':int(start_row),'max_rows':int(max_rows),'max_cols':int(max_cols)}
        return self.page.evaluate("""(args) => {
          let ev=document.querySelector('.sm-sheet-view');
          if(ev===null) throw new Error('sheet view not found');
          let rk=Object.keys(ev).find(k=>k.startsWith('__reactInternalInstance'));
          let f=ev[rk]; while(f && f.tag>1) f=f.return;
          let U=f.memoizedProps.U; let arr=U._AS.getSheets();
          let si=0;
          if(args.sheet){
            let found=-1;
            for(let i=0;i<arr.length;i++){ if(arr[i].name===args.sheet) found=i; }
            if(found>=0) si=found;
            else if(/^[0-9]+$/.test(args.sheet)) si=parseInt(args.sheet,10);
          }
          if(si<0 || si>=arr.length) throw new Error('sheet not found');
          let s=arr[si], w=s._AGS;
          let nr=w.a(), nc=w.b();
          let endR=Math.min(nr,args.start_row+args.max_rows), endC=Math.min(nc,args.max_cols);
          let rows=[];
          for(let r=args.start_row;r<endR;r++){
            let row=[];
            for(let c=0;c<endC;c++){ let v=''; try{v=w.getText(r,c)}catch(e){}; row.push(v===null?'':String(v)); }
            rows.push(row);
          }
          return {sheet_name:s.name,sheet_index:si,row_count:nr,col_count:nc,start_row:args.start_row,rows:rows,truncated:(endR<nr || endC<nc)};
        }""",args)
    def _find_rows_on_sheet(self,query,sheet_name,max_results):
        return self.page.evaluate("""(args) => {
          let ev=document.querySelector('.sm-sheet-view');
          if(ev===null) throw new Error('sheet view not found');
          let rk=Object.keys(ev).find(k=>k.startsWith('__reactInternalInstance'));
          let f=ev[rk]; while(f && f.tag>1) f=f.return;
          let U=f.memoizedProps.U; let arr=U._AS.getSheets(); let q=args.query.toLowerCase();
          let results=[];
          for(let i=0;i<arr.length;i++){
            if(arr[i].name!==args.sheet) continue;
            let s=arr[i], w=s._AGS; let nr=w.a(), nc=w.b();
            for(let r=0;r<nr;r++){
              let hit=false;
              for(let c=0;c<nc;c++){ let t=''; try{t=w.getText(r,c)}catch(e){}; if(String(t).toLowerCase().indexOf(q)>=0){hit=true;break;} }
              if(hit){ let row=[]; for(let c=0;c<nc;c++){ let v=''; try{v=w.getText(r,c)}catch(e){}; row.push(v===null?'':String(v)); } results.push({sheet:s.name,row_index:r,values:row}); }
              if(results.length>=args.max_results) return {matches:results,truncated:true};
            }
          }
          return {matches:results,truncated:false};
        }""",{'query':str(query),'sheet':str(sheet_name),'max_results':int(max_results)})
    def find_rows(self,guid,query,sheet='',max_results=50):
        self.open_sheet(guid)
        sheets=self.list_sheets(guid)
        names=[]
        if sheet:
            if str(sheet).isdigit():
                idx=int(sheet)
                if 0<=idx<len(sheets): names=[sheets[idx]['name']]
            else: names=[str(sheet)]
        else:
            names=[x['name'] for x in sheets]
        matches=[]; truncated=False
        for name in names:
            try:
                self.activate_sheet(name)
                part=self._find_rows_on_sheet(query,name,max_results-len(matches))
                matches.extend(part.get('matches',[]))
                truncated=truncated or part.get('truncated',False)
            except Exception as e:
                log('find_rows sheet failed',name,repr(e))
            if len(matches)>=max_results:
                truncated=True; break
        return {'matches':matches[:max_results],'truncated':truncated}
    def export_csv(self,guid,sheet='',output_path=''):
        data=self.read_sheet(guid,sheet,0,100000,500)
        safe=re.sub(r'[^0-9A-Za-z_.-]+','_',str(data['sheet_name']))[:80]
        path=output_path or os.path.join(EXPORT_DIR,'%s_%s.csv'%(guid,safe))
        os.makedirs(os.path.dirname(path) or '.',exist_ok=True)
        with open(path,'w',newline='',encoding='utf-8-sig') as f:
            w=csv.writer(f)
            for row in data['rows']: w.writerow(row)
        return {'path':path,'sheet_name':data['sheet_name'],'rows':data['row_count'],'cols':data['col_count'],'written_rows':len(data['rows'])}
B=ShimoBrowser()
def text_result(obj):
    if isinstance(obj,str): s=obj
    else: s=json.dumps(obj,ensure_ascii=False,indent=2)
    return {'content':[{'type':'text','text':s}]}
def err_result(msg):
    return {'content':[{'type':'text','text':str(msg)}],'isError':True}
def tool(name,desc,props=None,required=None):
    return {'name':name,'description':desc,'inputSchema':{'type':'object','properties':props or {},'required':required or []}}
TOOLS=[]
TOOLS.append(tool('shimo_status','Check whether Shimo is logged in and show current user.'))
TOOLS.append(tool('shimo_list_recent','List recent Shimo files.',{'limit':{'type':'integer','description':'Max files, default 200'}}))
TOOLS.append(tool('shimo_search_docs','Search recent Shimo files by name keyword.',{'query':{'type':'string','description':'Keyword in file name'},'limit':{'type':'integer','description':'Max recent files to scan, default 200'}},['query']))
TOOLS.append(tool('shimo_get_file','Get Shimo file metadata by GUID.',{'guid':{'type':'string','description':'Shimo file GUID'}},['guid']))
TOOLS.append(tool('shimo_list_sheets','List worksheet tabs in a Shimo spreadsheet.',{'guid':{'type':'string','description':'Shimo spreadsheet GUID'}},['guid']))
TOOLS.append(tool('shimo_read_sheet','Read rows from a Shimo worksheet.',{'guid':{'type':'string'},'sheet':{'type':'string','description':'Sheet name or numeric index; empty means first sheet'},'start_row':{'type':'integer','description':'Zero-based start row, default 0'},'max_rows':{'type':'integer','description':'Max rows, default 200'},'max_cols':{'type':'integer','description':'Max columns, default 100'}},['guid']))
TOOLS.append(tool('shimo_find_rows','Search text in one or all worksheets and return matching rows.',{'guid':{'type':'string'},'query':{'type':'string'},'sheet':{'type':'string','description':'Sheet name or index; empty means all sheets'},'max_results':{'type':'integer','description':'Max matching rows, default 50'}},['guid','query']))
TOOLS.append(tool('shimo_export_csv','Export a worksheet to a UTF-8 CSV file.',{'guid':{'type':'string'},'sheet':{'type':'string','description':'Sheet name or index'},'output_path':{'type':'string','description':'Optional output CSV path'}},['guid']))
def call_tool(name,args):
    args=args or {}
    if name=='shimo_status':
        u=B.current_user()
        return {'logged_in':True,'user':{k:u.get(k) for k in ['id','name','email']}}
    if name=='shimo_list_recent':
        files=B.recent_files(int(args.get('limit',200)))
        return [{'id':f.get('id'),'guid':f.get('guid'),'name':f.get('name'),'type':f.get('type'),'updatedAt':f.get('updatedAt'),'createdAt':f.get('createdAt')} for f in files]
    if name=='shimo_search_docs':
        q=str(args.get('query','')).lower(); files=B.recent_files(int(args.get('limit',200)))
        out=[f for f in files if q in str(f.get('name','')).lower()]
        return [{'id':f.get('id'),'guid':f.get('guid'),'name':f.get('name'),'type':f.get('type'),'updatedAt':f.get('updatedAt')} for f in out]
    if name=='shimo_get_file':
        m=B.file_meta(str(args.get('guid','')))
        keys=['id','guid','name','type','updatedAt','createdAt','role','permissions','url','fileSize','userId','updatedUser']
        return {k:m.get(k) for k in keys if k in m}
    if name=='shimo_list_sheets':
        return B.list_sheets(str(args.get('guid','')))
    if name=='shimo_read_sheet':
        return B.read_sheet(str(args.get('guid','')),str(args.get('sheet','')),int(args.get('start_row',0)),int(args.get('max_rows',200)),int(args.get('max_cols',100)))
    if name=='shimo_find_rows':
        return B.find_rows(str(args.get('guid','')),str(args.get('query','')),str(args.get('sheet','')),int(args.get('max_results',50)))
    if name=='shimo_export_csv':
        return B.export_csv(str(args.get('guid','')),str(args.get('sheet','')),str(args.get('output_path','')))
    raise ValueError('unknown tool: '+name)
def send(obj):
    sys.stdout.write(json.dumps(obj,ensure_ascii=False,separators=(',',':'))+'\n'); sys.stdout.flush()
def handle(req):
    method=req.get('method'); rid=req.get('id'); params=req.get('params') or {}
    if method=='initialize':
        return {'jsonrpc':'2.0','id':rid,'result':{'protocolVersion':params.get('protocolVersion','2024-11-05'),'capabilities':{'tools':{}},'serverInfo':{'name':'shimo-mcp','version':'1.0.0'},'instructions':'Use these tools to search/read Shimo documents and spreadsheets. Shimo must be logged in in the Playwright profile.'}}
    if method=='ping':
        return {'jsonrpc':'2.0','id':rid,'result':{}}
    if method=='tools/list':
        return {'jsonrpc':'2.0','id':rid,'result':{'tools':TOOLS}}
    if method=='tools/call':
        try:
            out=call_tool(params.get('name',''),params.get('arguments') or {})
            return {'jsonrpc':'2.0','id':rid,'result':text_result(out)}
        except Exception as e:
            log('tool error',params.get('name'),repr(e))
            return {'jsonrpc':'2.0','id':rid,'result':err_result(str(e))}
    if method and method.startswith('notifications/'):
        return None
    if method=='shutdown':
        return {'jsonrpc':'2.0','id':rid,'result':{}}
    return {'jsonrpc':'2.0','id':rid,'error':{'code':-32601,'message':'Method not found: '+str(method)}}
def main():
    log('shimo-mcp started')
    for line in sys.stdin:
        line=line.strip()
        if not line: continue
        try: req=json.loads(line)
        except Exception as e: log('bad json',e); continue
        resp=handle(req)
        if resp is not None: send(resp)
if __name__=='__main__':
    main()
