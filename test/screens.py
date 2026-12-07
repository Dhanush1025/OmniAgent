# Takes real screenshots of the running app (mock Ollama backend, demo data). Run: python3 test/screens.py
import subprocess,os,time,json,sys,urllib.request
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));OUT=os.path.join(ROOT,'docs','screenshots');os.makedirs(OUT,exist_ok=True)
mock=subprocess.Popen(['node','-e','''
const h=require("http");h.createServer((q,r)=>{let b="";q.on("data",c=>b+=c);q.on("end",()=>{r.setHeader("Content-Type","application/json");
if(q.url==="/api/tags")return r.end(JSON.stringify({models:[{name:"llama3.2:latest"},{name:"qwen3:latest"}]}));
if(q.url==="/v1/chat/completions"){const j=JSON.parse(b),l=j.messages.at(-1),u=[...j.messages].reverse().find(m=>m.role==="user").content;
if(l.role==="tool"){const t=JSON.parse(l.content);let m="Done.";if(t.result&&t.result.schedule)m="Here is your **4-hour study plan**. Harder subjects (Maths, Physics) come first while you are fresh, with a 10-minute break after every 50-minute block.\\n\\nAllocation: "+t.result.allocation.map(a=>a.subject+" "+a.minutes+" min").join(", ")+".";else if(t.result&&t.result.result!==undefined)m="The answer is **"+t.result.result+"**.";else if(t.result&&t.result.id)m="I added the task (id "+t.result.id+") and saved it to your Task Manager.";return r.end(JSON.stringify({choices:[{message:{content:m}}]}))}
const c=(n,a)=>r.end(JSON.stringify({choices:[{message:{content:null,tool_calls:[{id:"c1",type:"function",function:{name:n,arguments:JSON.stringify(a)}}]}}]}));
if(/study/i.test(u))return c("study_planner",{subjects:[{name:"Maths",difficulty:"hard"},{name:"Physics",difficulty:"hard"},{name:"English",difficulty:"easy"}],hours:4});
if(/task/i.test(u))return c("task_manager",{action:"add",title:"Finish CIA-3 report",priority:"high",deadline:"2026-12-12",category:"College"});
return c("calculator",{expression:"(12+8)*3/4+sqrt(16)"})}r.statusCode=404;r.end("{}")})}).listen(11999)'''])
env=dict(os.environ,PORT='3939',OLLAMA_BASE_URL='http://127.0.0.1:11999',OMNI_DB='/tmp/shots.db',SESSION_SECRET_KEY='s'*64)
if os.path.exists('/tmp/shots.db'):os.remove('/tmp/shots.db')
srv=subprocess.Popen([sys.executable,'server.py'],cwd=ROOT,env=env);time.sleep(2)
B='http://127.0.0.1:3939'
try:
 with sync_playwright() as p:
  br=p.chromium.launch();ctx=br.new_context(viewport={'width':1440,'height':860},device_scale_factor=1);pg=ctx.new_page();errs=[]
  pg.on('response',lambda r:print('HTTP',r.status,r.url) if r.status>=400 else None);pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
  def shot(n):time.sleep(.5);pg.screenshot(path=f'{OUT}/{n}.png');print('shot',n)
  pg.goto(B);pg.wait_for_selector('.auth');shot('01_login_dark')
  pg.click('#sw');pg.fill('#nm','Ananya');pg.fill('#em','ananya@example.com');pg.fill('#pw','password123');pg.click('#go');pg.wait_for_selector('.qa')
  # seed data
  def tool(n,a):return pg.evaluate("([n,a])=>fetch('/api/tool',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:n,args:a,confirmed:true})}).then(r=>r.json())",[n,a])
  for t,pr,c,d in [('Revise Maths – Calculus','high','Maths','2026-12-09'),('Physics lab record','medium','Physics','2026-12-10'),('Read AI chapter 4','low','AI','2026-12-14'),('Submit CIA-3 report','high','College','2026-12-12')]:tool('task_manager',{'action':'add','title':t,'priority':pr,'category':c,'deadline':d})
  tool('task_manager',{'action':'complete','id':1});tool('notes_manager',{'action':'add','title':'Viva prep','body':'ReAct loop: reason → act (tool) → observe → verify.\nTools run on the backend, never simulated.','folder':'College','tags':['viva','agent']})
  tool('notes_manager',{'action':'add','title':'Formulas','body':'E = mc²\nF = ma','folder':'Physics','tags':['physics']});tool('goal_planner',{'action':'add','title':'Finish semester project','steps':['Backend','UI polish','Report','Viva rehearsal']})
  tool('reminder_manager',{'action':'add','text':'Submit report','due':'2026-12-12T09:00'})
  pg.reload();pg.wait_for_selector('.qa');shot('02_dashboard_dark')
  pg.click('.nav[data-t=chat]');pg.wait_for_selector('.welcome');time.sleep(1);shot('03_chat_welcome_dark')
  pg.fill('#in','Make a study plan for Maths, Physics and English with four hours');pg.click('#sd');pg.wait_for_selector('.mrow.assistant .meta',timeout=15000);pg.evaluate("document.querySelector('.mrow.assistant details').open=true");shot('04_chat_agent_steps_dark')
  pg.fill('#in','Add a task to finish the CIA-3 report');pg.click('#sd');time.sleep(2.5);shot('05_chat_tool_task_dark')
  pg.click('.nav[data-t=home]');pg.wait_for_selector('.qa');time.sleep(.8);shot('05b_dashboard_after_agent')
  pg.click('.nav[data-t=tasks]');pg.wait_for_selector('table');shot('06_tasks_dark')
  pg.click('.nav[data-t=notes]');pg.wait_for_selector('.card');shot('07_notes_dark');pg.click('.nav[data-t=goals]');time.sleep(.6);shot('07b_goals_dark')
  pg.click('.nav[data-t=study]');pg.fill('#ss','Maths:hard, Physics:hard, English:easy');pg.click('#sg');pg.wait_for_selector('.tl');shot('08_study_planner_dark')
  pg.click('.nav[data-t=insights]');pg.fill('#ce','(12+8)*3/4+sqrt(16)');pg.click('#cg');time.sleep(.6);shot('09_insights_dark')
  pg.click('.nav[data-t=settings]');pg.wait_for_selector('.swg');shot('10_settings_appearance_dark')
  pg.click('[data-p=openai]');time.sleep(.4);pg.evaluate("document.querySelector('.page').scrollTo(0,500)");shot('11_settings_api_keys');pg.evaluate("document.querySelector('.page').scrollTo(0,0)");pg.click('[data-p=ollama]');time.sleep(.5);shot('11b_settings_ollama')
  pg.click('#tt');time.sleep(.5);pg.evaluate("document.querySelector('.page').scrollTo(0,0)");shot('12_settings_light')
  pg.click('.nav[data-t=home]');pg.wait_for_selector('.qa');shot('13_dashboard_light')
  pg.click('.nav[data-t=chat]');time.sleep(1);pg.click('.conv');time.sleep(1);shot('14_chat_light')
  for name,col in [('emerald','#10b981'),('rose','#f43f7e'),('gold','#eab308')]:
   pg.click('.nav[data-t=settings]');pg.click(f'[data-ac="{col}"]');time.sleep(.4);pg.click('.nav[data-t=home]');pg.wait_for_selector('.qa');shot(f'15_accent_{name}_light')
  pg.click('.nav[data-t=settings]');pg.click('[data-ac="#2f6bff"]');pg.click('[data-th=dark]');time.sleep(.3)
  m=br.new_context(viewport={'width':390,'height':800},device_scale_factor=2,is_mobile=True,has_touch=True);mp=m.new_page();mp.goto(B);mp.wait_for_selector('.auth')
  mp.fill('#em','ananya@example.com');mp.fill('#pw','password123');mp.click('#go');mp.wait_for_selector('.qa');time.sleep(.6);mp.screenshot(path=f'{OUT}/16_mobile_dashboard.png')
  mp.click('.bnav [data-t=chat]');time.sleep(1.2);mp.screenshot(path=f'{OUT}/17_mobile_chat.png');mp.close()
  print('JS ERRORS:',[e for e in errs if 'favicon' not in e and '404' not in e] or 'none');br.close()
finally:
 srv.terminate();mock.terminate()
