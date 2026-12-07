from docx import Document
from docx.shared import Pt, Inches, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import os
D='/home/claude/omni/docs/'; SS=D+'screenshots/'
doc=Document(); sec=doc.sections[0]; sec.page_width=Cm(21); sec.page_height=Cm(29.7)
for m in ('left_margin','right_margin'): setattr(sec,m,Cm(2.3))
sec.top_margin=Cm(2.2); sec.bottom_margin=Cm(2.2)
st=doc.styles['Normal']; st.font.name='Calibri'; st.font.size=Pt(11); st.element.rPr.rFonts.set(qn('w:eastAsia'),'Calibri'); st.paragraph_format.space_after=Pt(6); st.paragraph_format.line_spacing=1.15
ACC=RGBColor(0xE8,0x5D,0x2A)
for n,sz in (('Heading 1',18),('Heading 2',14),('Heading 3',12)):
    h=doc.styles[n]; h.font.name='Calibri'; h.font.size=Pt(sz); h.font.bold=True; h.font.color.rgb=RGBColor(0x1B,0x25,0x3F); h.element.rPr.rFonts.set(qn('w:ascii'),'Calibri'); h.element.rPr.rFonts.set(qn('w:hAnsi'),'Calibri')
    h.paragraph_format.space_before=Pt(14 if n=='Heading 1' else 10); h.paragraph_format.space_after=Pt(6); h.paragraph_format.keep_with_next=True
def P(t='',b=False,i=False,al=None,sz=None,col=None):
    p=doc.add_paragraph(); r=p.add_run(t); r.bold=b; r.italic=i
    if sz: r.font.size=Pt(sz)
    if col: r.font.color.rgb=col
    if al: p.alignment=al
    return p
def B(t,lvl=0):
    p=doc.add_paragraph(style='List Bullet'); 
    if ': ' in t and t.index(': ')<40:
        a,b=t.split(': ',1); r=p.add_run(a+': '); r.bold=True; p.add_run(b)
    else: p.add_run(t)
    return p
def N(t): return doc.add_paragraph(t,style='List Number')
def shade(c,color):
    tcPr=c._tc.get_or_add_tcPr(); s=OxmlElement('w:shd'); s.set(qn('w:val'),'clear'); s.set(qn('w:color'),'auto'); s.set(qn('w:fill'),color); tcPr.append(s)
def T(rows,widths=None,hdr=True):
    t=doc.add_table(rows=len(rows),cols=len(rows[0])); t.style='Table Grid'; t.alignment=WD_TABLE_ALIGNMENT.CENTER
    for i,row in enumerate(rows):
        for j,v in enumerate(row):
            c=t.cell(i,j); c.text=''; p=c.paragraphs[0]; r=p.add_run(str(v)); r.font.size=Pt(9.5); p.paragraph_format.space_after=Pt(2)
            if i==0 and hdr: r.bold=True; r.font.color.rgb=RGBColor(255,255,255); shade(c,'1B253F')
            elif i%2==0: shade(c,'F3F5FA')
            if widths: c.width=Cm(widths[j])
    doc.add_paragraph().paragraph_format.space_after=Pt(2); return t
fig=[0]
def IMG(path,cap,w=15.5):
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.keep_with_next=True; p.add_run().add_picture(path,width=Cm(w))
    fig[0]+=1; c=P('Figure %d: %s'%(fig[0],cap),i=True,al=WD_ALIGN_PARAGRAPH.CENTER,sz=9.5,col=RGBColor(0x55,0x5E,0x70))
def pagenum(par):
    r=par.add_run(); 
    for t,txt in (('begin',None),(None,'PAGE'),('end',None)):
        if t: e=OxmlElement('w:fldChar'); e.set(qn('w:fldCharType'),t)
        else: e=OxmlElement('w:instrText'); e.set(qn('xml:space'),'preserve'); e.text=txt
        r._r.append(e)
fp=sec.footer.paragraphs[0]; fp.alignment=WD_ALIGN_PARAGRAPH.CENTER; fr=fp.add_run('OmniAgent – CIA-3, BTAM531 Artificial Intelligence  |  Page '); fr.font.size=Pt(9); pagenum(fp)
# ---------- title page
for _ in range(4): P()
P('CIA-3',b=True,al=WD_ALIGN_PARAGRAPH.CENTER,sz=16,col=ACC)
P('Design and Development of an Intelligent AI Agent',b=True,al=WD_ALIGN_PARAGRAPH.CENTER,sz=24)
P('OmniAgent – A Multi-Provider Autonomous AI Agent with a Real Tool Registry',al=WD_ALIGN_PARAGRAPH.CENTER,sz=15)
for _ in range(2): P()
P('Course: BTAM531 – Artificial Intelligence',al=WD_ALIGN_PARAGRAPH.CENTER,sz=13)
P('Programme: B.Tech Artificial Intelligence and Machine Learning',al=WD_ALIGN_PARAGRAPH.CENTER,sz=13)
P('Assessment: Practical / Software Development Assignment (10 marks)',al=WD_ALIGN_PARAGRAPH.CENTER,sz=13)
for _ in range(3): P()
P('Student name: ______________________________',al=WD_ALIGN_PARAGRAPH.CENTER); P('Roll / Register number: ______________________',al=WD_ALIGN_PARAGRAPH.CENTER); P('GitHub repository: ___________________________',al=WD_ALIGN_PARAGRAPH.CENTER)
P('Submission date: 7 December 2026',al=WD_ALIGN_PARAGRAPH.CENTER,b=True)
doc.add_page_break()
# ---------- 1
doc.add_heading('1. Abstract',1)
P('OmniAgent is a software-based intelligent agent written in Python. A user states a goal in natural language (for example “Make a study plan for Maths, Physics and English with four hours”). The agent understands the request, decides which of its registered tools to use, calls that tool on the backend with validated arguments, observes the real result, verifies it, and replies. It follows the perceive–reason–act–observe cycle that defines a rational agent, and the reasoning step can be performed by any of eleven AI providers (Google Gemini, Groq, OpenRouter, NVIDIA NIM, Cloudflare Workers AI, Mistral, OpenAI, Anthropic Claude, xAI Grok, DeepSeek and the local Ollama runtime) or by a built-in rule-based reasoner that works offline. The application includes a Study Planner, Task Manager, Notes Manager, Goal Planner, Reminder Manager, Calculator, Decision Assistant, Productivity Analyzer and Data Analysis tool, a secure API-key vault, conversation memory and a responsive dark/light interface with 15 accent colours.')
doc.add_heading('2. Problem Statement and Real-World Relevance',1)
P('Students and professionals juggle study schedules, deadlines, notes and goals across many separate tools. A conventional chatbot can talk about planning but cannot actually create a task, store a note or build and save a timetable. The problem chosen is therefore: design an agent that does not merely answer, but acts – it must decide what to do, perform the action through real software functions, and report results that can be trusted because they come from the system, not from the model’s imagination.')
doc.add_heading('3. Objectives',1)
for t in ['Build a functional AI agent that demonstrates intelligent decision-making (tool selection) and problem solving (planning, scheduling, analysis).','Keep one shared agent architecture that works with many interchangeable AI back-ends.','Guarantee honesty: every tool result shown to the user comes from an executed backend function.','Protect users: encrypted API keys, per-user data isolation, human confirmation for destructive actions.','Deliver a polished, accessible interface suitable for a real user.']: B(t)
doc.add_heading('4. Agent Model (AI Concepts Applied)',1)
P('The agent is described below using the PEAS framework taught in the course.')
T([['PEAS element','OmniAgent'],['Performance measure','Correct tool chosen; valid arguments; task completed; result verified; no fabricated output; response time.'],['Environment','The user’s data (tasks, notes, plans, goals, reminders), the chat conversation, and the AI provider APIs. Partially observable, dynamic, single-agent, sequential.'],['Actuators','Backend tool functions that write to the database (add task, save study plan, store note …) and the reply to the user.'],['Sensors','User messages, conversation history, database state, tool return values and error codes.']],[4,12])
P('Agent type: a goal-based, utility-aware agent with memory. It keeps conversation history (model-based behaviour), selects among tools to achieve the user’s goal (goal-based), and uses weighted scoring in the Decision Assistant and difficulty-weighted time allocation in the Study Planner (utility-based). The control loop is a ReAct-style cycle: Reason → Act (tool call) → Observe → repeat until the goal is met or the step limit is reached.')
doc.add_heading('5. System Architecture',1)
IMG(D+'architecture.png','OmniAgent layered architecture',14.5)
P('The browser UI (HTML, CSS, JavaScript) talks to a Python standard-library HTTP server. The server authenticates the user and passes chat requests to the Agent Engine. The engine asks a Provider Adapter for the next action, and executes tools from the Tool Registry. Data is stored in SQLite. Only one third-party Python package (cryptography) is used, for API-key encryption.')
doc.add_heading('6. Agent Workflow',1)
IMG(D+'workflow.png','Agent control loop',15.5)
N('Understand: the user message and the last 20 messages of memory are assembled with a system prompt that lists the rules.')
N('Plan and choose a tool: the model (or the built-in reasoner) returns either an answer or one or more tool calls.')
N('Validate and execute: arguments are checked against the tool’s JSON schema; the real backend function runs, scoped to the signed-in user.')
N('Observe: the actual result (or error) is fed back to the model; nothing is simulated.')
N('Verify and loop: the model checks the result and may call another tool; one automatic retry is allowed for transient errors (HTTP 429/5xx); the loop stops after at most 6 steps.')
N('Answer: the final response is stored in memory together with the exact steps taken, which the interface displays as “Agent activity”.')
P('Safety: delete operations are never executed by the agent. They are held as “pending” and the user must press a confirmation button in the interface. This enforces human-in-the-loop control for destructive actions.')
doc.add_heading('7. AI Provider Architecture',1)
P('All providers implement the same function – chat(messages, tools) → {content, tool_calls} – so the Agent Engine is provider-independent. Most providers expose an OpenAI-compatible chat-completions interface, handled by one adapter; Anthropic uses its native Messages API with tool_use blocks, and Ollama is reached at its local address (default http://localhost:11434) with no API key. A built-in rule-based reasoner provides a zero-setup option.')
T([['Provider','Interface','Key needed'],['Google Gemini','OpenAI-compatible endpoint','GEMINI_API_KEY'],['Groq','OpenAI-compatible','GROQ_API_KEY'],['OpenRouter','OpenAI-compatible','OPENROUTER_API_KEY'],['NVIDIA NIM','OpenAI-compatible','NVIDIA_NIM_API_KEY'],['Cloudflare Workers AI','OpenAI-compatible (account ID + token)','CLOUDFLARE_API_TOKEN, CLOUDFLARE_ACCOUNT_ID'],['Mistral AI','OpenAI-compatible','MISTRAL_API_KEY'],['OpenAI','OpenAI-compatible','OPENAI_API_KEY'],['Anthropic Claude','Native Messages API','ANTHROPIC_API_KEY'],['xAI Grok','OpenAI-compatible','XAI_API_KEY'],['DeepSeek','OpenAI-compatible','DEEPSEEK_API_KEY'],['Ollama (local)','OpenAI-compatible, local','none'],['Built-in agent','Rule-based, offline','none']],[4.2,6.3,5.5])
P('Auto mode tests the configured providers in order and uses the first that responds; the interface always shows which AI actually answered, and a provider chosen manually is never silently replaced. Model lists are discovered from each provider’s model endpoint where one exists; model names are never invented.')
doc.add_heading('8. Tool Registry',1)
P('Every tool has a name, description, JSON input schema, validation, backend function, execution status (ok / error / needs_confirmation) and error handling. The agent can only act through these tools.')
T([['Tool','What it does'],['study_planner','Allocates available hours across subjects by difficulty weight (easy 1, medium 1.5, hard 2), schedules hardest subjects first in 50-minute blocks with 10-minute breaks, and saves the plan.'],['task_manager','Add, list, filter, search, update, complete and delete tasks (delete needs confirmation).'],['notes_manager','Add, list, search, update, pin and delete notes with folders and tags.'],['goal_planner','Create and list goals with milestone steps.'],['reminder_manager','Add, list and complete reminders.'],['calculator','Evaluates expressions with a safe recursive-descent parser (no eval).'],['decision_assistant','Weighted decision matrix to rank options.'],['productivity_analyzer','Completion rate, pending and overdue tasks from stored data.'],['data_analysis','Count, min, max, mean, median and standard deviation.']],[4,12])
doc.add_heading('9. Database Design',1)
P('SQLite (Python sqlite3) stores all data in data/omniagent.db. Tables are created with CREATE TABLE IF NOT EXISTS and columns are added by non-destructive migration, so existing records are never deleted.')
T([['Table','Purpose'],['users, sessions','Accounts (scrypt-hashed passwords) and login sessions.'],['settings','Per-user theme, accent colour, selected provider and model.'],['credentials','API keys, encrypted (Fernet: AES with HMAC) – never stored in plain text.'],['conversations, messages','Chat history and memory; assistant messages store provider, model and agent steps.'],['tasks, notes, study_plans, goals, reminders','Productivity data, always filtered by user_id.'],['agent_runs','Execution history of every agent run (feeds the dashboard analytics).']],[4.5,11.5])
doc.add_heading('10. Security',1)
for t in ['API keys: entered locally, encrypted at rest, masked in the interface, never returned by any endpoint and redacted from error messages.','Authentication: scrypt password hashing, HttpOnly SameSite=Strict session cookies, login and chat rate limiting.','Authorization: every query is scoped by user_id; one user can never read another user’s data (verified by tests).','Web protections: Origin check against cross-site requests, Content-Security-Policy and related headers, path-traversal-safe static file server, input validation on every endpoint.','Agent safety: validated tool arguments, no shell execution, no eval, step limit, and human confirmation for deletions.']: B(t)
doc.add_heading('11. Implementation Summary',1)
T([['File','Role'],['server.py','HTTP server, routes, sessions, Server-Sent Events for live agent steps'],['omniagent/agent.py','Agent Engine: loop, retry, step limit, destructive-action hold, Auto mode'],['omniagent/providers.py','Provider adapters, model discovery, connection tests'],['omniagent/tools.py','Tool registry, validation and all tool functions'],['omniagent/builtin.py','Offline rule-based reasoner'],['omniagent/db.py, security.py, config.py','Database layer, password hashing and encryption, .env loading'],['public/ (index.html, app.js, app.css)','Single-page interface'],['test/run_tests.py, test/screens.py','43 automated tests; screenshot generator'],['setup.bat, start.bat, stop.bat','Windows installation and run scripts']],[6,10])
doc.add_page_break()
doc.add_heading('12. Screenshots of the Working Application',1)
P('The screenshots below were captured from the running application in a real browser (headless Chromium) using demo data and a test model server.')
for f,c in [('01_login_dark.png','Sign-in page'),('02_dashboard_dark.png','Overview dashboard'),('04_chat_agent_steps_dark.png','Agent chat – the agent calls the real study_planner tool; the activity steps are shown'),('05b_dashboard_after_agent.png','Dashboard updated after the agent used tools (activity by tool, recent agent actions)'),('06_tasks_dark.png','My tasks – filter, search, priorities, progress'),('08_study_planner_dark.png','Study planner – generated timetable with breaks'),('07_notes_dark.png','My notes – folders, tags, pin, AI summary'),('07b_goals_dark.png','Goals'),('09_insights_dark.png','AI insights – productivity, calculator, reminders'),('10_settings_appearance_dark.png','Settings – theme switcher and 15 accent colours'),('11_settings_api_keys.png','Settings – AI providers and encrypted API keys'),('11b_settings_ollama.png','Settings – local Ollama address and model'),('13_dashboard_light.png','Light mode'),('15_accent_emerald_light.png','Accent colour changed to Emerald Green (light mode)'),('16_mobile_dashboard.png','Mobile layout – dashboard'),('17_mobile_chat.png','Mobile layout – chat')]:
    if os.path.exists(SS+f): IMG(SS+f,c,13.5 if f.startswith('1') and 'mobile' in f else 15.5) if 'mobile' not in f else IMG(SS+f,c,6.2)
doc.add_heading('13. Testing',1)
P('Automated tests (python test/run_tests.py) run the real server against a mock model server, so no real API keys are used. Result: 43 passed, 0 failed.')
T([['Area','Result'],['Authentication, sessions, rate limit, CSRF, path traversal','PASSED'],['Encrypted key storage, masking, no key in responses','PASSED'],['Per-user data isolation','PASSED'],['Agent loop with provider tool-calling (mock)','PASSED'],['Destructive action held for confirmation; argument validation','PASSED'],['Study planner, tasks, calculator (injection-safe), dashboard data','PASSED'],['Auto mode; built-in rule-based agent','PASSED'],['Browser UI: all pages, dark/light, accents, mobile','PASSED (screenshots, no JS errors)'],['Ollama with real llama3.2 / qwen3','NOT TESTED in build environment – run on the student’s PC'],['Eleven cloud/local providers with real keys','REQUIRES REAL API KEY – not claimed as tested'],['Windows .bat scripts','NOT TESTED in build environment']],[10,6])
doc.add_heading('14. Limitations and Future Work',1)
for t in ['Provider endpoints were written from vendor documentation known at build time and not re-verified online; use Settings → Test connection.','Answers are returned whole; token-by-token streaming is not implemented (agent steps do stream live).','Web Research, Document Assistant and Knowledge Assistant tools are not implemented.','The built-in agent understands only a fixed set of phrasings.','Future work: streaming, retrieval over notes, calendar integration, multi-agent collaboration, voice input.']: B(t)
doc.add_heading('15. Conclusion',1)
P('OmniAgent demonstrates an actual software-based intelligent agent: it perceives a request, reasons about it, chooses and executes real tools, verifies results and keeps memory, while remaining independent of any single AI provider and safe for the user’s data.')
doc.add_heading('16. How to Run (Windows)',1)
for t in ['Install Python 3.9 or newer from python.org (tick “Add python.exe to PATH”).','Extract the ZIP and open the folder in File Explorer.','Double-click setup.bat (installs the one dependency and creates .env).','Optional: open .env in Notepad and add API keys, or add them later in Settings. For local AI keep Ollama running; check models with: ollama list.','Double-click start.bat – the browser opens at http://localhost:8000.','Register an account, open Settings → AI agent, choose a provider (Built-in agent needs no setup), then try the agent in Agent chat.','Run stop.bat to stop the app. Run automated tests with: python test\\run_tests.py']: N(t)
doc.add_heading('17. GitHub Setup',1)
for t in ['Create a free account at github.com and click New repository (name: omniagent, set Public, do not add a README).','In CMD inside the project folder run: git init','git add .   (the .gitignore already excludes .env, data/ and logs, so no keys are uploaded)','git commit -m "OmniAgent CIA-3 submission"','git branch -M main','git remote add origin https://github.com/<your-username>/omniagent.git','git push -u origin main','Open the repository link in a private browser window to confirm it is accessible, then submit the link.']: N(t)
doc.add_heading('18. Viva Preparation',1)
for q,a in [('Why is this an agent and not a chatbot?','It runs a loop: perceive the request, reason, act through tools that change real data, observe the result and verify. A chatbot only produces text.'),('Which AI concepts are used?','Rational/goal-based agent, PEAS, ReAct reasoning-acting loop, tool/function calling, memory, utility-based allocation (study planner, decision matrix), rule-based expert system (built-in agent).'),('How do you prevent made-up results?','Results come only from backend functions; the interface shows the real trace; the system prompt forbids claiming an unexecuted tool.'),('What happens if the model sends wrong arguments?','Arguments are validated against the schema; the error is returned to the model, which may correct it once; otherwise the user is told honestly.'),('How are API keys protected?','Encrypted with a key from the local .env, masked in the UI, never returned by the API, never logged.'),('What does Auto mode do?','Tries configured providers in order, uses the first reachable one, and displays which one answered.'),('Why the built-in agent?','It makes the system work without any key or model and shows the same loop with a transparent rule-based reasoner.'),('What are the limitations?','See Section 14 – unverified live providers, no token streaming, fixed built-in phrasings.')]:
    p=doc.add_paragraph(); r=p.add_run('Q: '+q); r.bold=True; p2=doc.add_paragraph('A: '+a); p2.paragraph_format.left_indent=Cm(0.6)
doc.add_heading('19. References',1)
for t in ['Russell, S. and Norvig, P. Artificial Intelligence: A Modern Approach, 4th ed., Pearson.','Yao, S. et al. ReAct: Synergizing Reasoning and Acting in Language Models, 2022.','Python documentation: http.server, sqlite3, hashlib (scrypt), urllib.','Provider documentation: Ollama, OpenAI, Anthropic, Google Gemini, Groq, OpenRouter, NVIDIA NIM, Cloudflare Workers AI, Mistral, xAI, DeepSeek.']: B(t)
doc.save(D+'OmniAgent_Project_Report.docx'); print('saved')
