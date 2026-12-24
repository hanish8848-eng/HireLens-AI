import React,{useState,useEffect,useRef} from 'react'
import {createRoot} from 'react-dom/client'
import './style.css'

async function api(path,options={}){
  const r=await fetch('/api/'+path,options)
  if(!r.ok){let msg='Request failed ('+r.status+')';try{const v=await r.json();msg=typeof v.detail==='string'?v.detail:msg}catch{}throw Error(msg)}
  return r
}
const post=(path,data)=>api(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)})
const Tag=({children,kind='good'})=><span className={'tag '+kind}>{children}</span>
const Empty=()=> <div className="empty"><span className="empty-icon">◎</span><h2>Your next career move starts here.</h2><p>Upload a resume or load the sample, add a job description, and run an analysis to see your match.</p></div>
function App(){
 const [dark,setDark]=useState(()=>localStorage.getItem('hirelens-theme')!=='light')
 const [role,setRole]=useState(''),[resume,setResume]=useState(''),[job,setJob]=useState(''),[file,setFile]=useState('')
 const [save,setSave]=useState(false),[ai,setAI]=useState(false),[busy,setBusy]=useState(false),[error,setError]=useState('')
 const [result,setResult]=useState(null),[snapshot,setSnapshot]=useState(null),[history,setHistory]=useState([]),[tab,setTab]=useState('Overview'),[health,setHealth]=useState({})
 const [view,setView]=useState('analysis')
 const input=useRef(null)
 useEffect(()=>{document.documentElement.classList.toggle('dark',dark);localStorage.setItem('hirelens-theme',dark?'dark':'light')},[dark])
 useEffect(()=>{api('health').then(r=>r.json()).then(setHealth).catch(()=>{})},[])
 const data=()=>({resume,job,role:role||'Target role',save,ai})
 const refresh=async()=>{try{setHistory(await (await api('history')).json())}catch(e){setError(e.message)}}
 const run=async()=>{setBusy(true);setError('');setResult(null);setSnapshot(null);try{const payload=data();const r=await (await post('analyze',payload)).json();setResult(r);setSnapshot(payload);setTab('Overview');if(save)await refresh()}catch(e){setError(e.message)}finally{setBusy(false)}}
 const demo=async()=>{setBusy(true);setError('');try{const d=await(await api('demo')).json();setResume(d.resume);setJob(d.job);setRole(d.role);setFile('Sample resume');setResult(null);setSnapshot(null);setView('analysis')}catch(e){setError(e.message)}finally{setBusy(false)}}
 const upload=async(f)=>{if(!f)return;setBusy(true);setError('');try{const body=new FormData();body.append('file',f);const r=await(await api('extract',{method:'POST',body})).json();setResume(r.text);setFile(f.name);setResult(null);setSnapshot(null)}catch(e){setError(e.message)}finally{setBusy(false);if(input.current)input.current.value=''}}
 const download=async()=>{try{let r=await post('report',{...snapshot,save:false,ai:false});let url=URL.createObjectURL(await r.blob());let a=document.createElement('a');a.href=url;a.download='hirelens-report.pdf';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}catch(e){setError(e.message)}}
 const clear=()=>{setRole('');setResume('');setJob('');setFile('');setResult(null);setSnapshot(null);setError('');setSave(false);setAI(false)}
 const showHistory=()=>{setView('history');refresh()}
 return <div className="layout">
  <aside><div className="brand"><div className="logo">H</div><div>HireLens<span className="accent"> AI</span><small>CAREER INTELLIGENCE</small></div></div>
   <div className="navlabel">WORKSPACE</div><button className={'nav '+(view==='analysis'?'active':'')} onClick={()=>setView('analysis')}>◈ <span>Resume analysis</span></button><button className={'nav '+(view==='history'?'active':'')} onClick={showHistory}>◷ <span>Analysis history</span></button>
   <div className="sidebar-bottom"><div className="privacy"><span className="accent">◉ Local-first</span><p>Raw documents are not saved in history. AI coaching is optional.</p></div><button className="nav" onClick={()=>setDark(!dark)}>{dark?'☀':'☾'} <span>{dark?'Light mode':'Dark mode'}</span></button></div>
  </aside>
  <main><header><div><div className="eyebrow">YOUR CAREER WORKSPACE</div><h1>{view==='analysis'?'Resume analysis':'Analysis history'}</h1><p>{view==='analysis'?'Understand your fit. Build the skills that matter.':'Review summaries you chose to save locally.'}</p></div><button className="secondary" disabled={busy} onClick={demo}>↗ Load sample</button></header>
  {error&&<div role="alert" className="error">{error}</div>}
  {view==='history'?<section className="panel"><div className="section-head"><h2>Saved analyses</h2><button className="secondary" onClick={async()=>{if(confirm('Delete all saved summaries?')){try{await api('history',{method:'DELETE'});await refresh()}catch(e){setError(e.message)}}}}>Clear history</button></div>{history.length===0?<p>No saved analyses yet.</p>:history.map(h=><div className="history" key={h.id}><div><strong>{h.score}/100 compatibility</strong><p>{new Date(h.created_at).toLocaleString()} · {h.method}</p></div><div>{h.matched.map(s=><Tag key={s}>{s}</Tag>)}</div></div>)}</section>:
  <div className="workspace"><section className="panel input-panel"><div className="section-head"><div><div className="eyebrow">INPUT</div><h2>Resume & target role</h2></div><button className="text-button" disabled={busy} onClick={clear}>Reset</button></div>
   <label>Resume document</label><button className="dropzone" disabled={busy} onClick={()=>input.current.click()} onDragOver={e=>e.preventDefault()} onDrop={e=>{e.preventDefault();if(!busy)upload(e.dataTransfer.files[0])}}><span className="upload-glyph">↑</span><strong>{file||'Click to upload or drop a file'}</strong><small>PDF or DOCX · up to 5 MB</small></button><input ref={input} type="file" accept=".pdf,.docx" hidden onChange={e=>upload(e.target.files[0])}/>
   <label htmlFor="resume">Resume text <span className="muted">· editable</span></label><textarea id="resume" rows="6" maxLength={60000} value={resume} onChange={e=>setResume(e.target.value)} placeholder="Paste resume text or upload a document…"/>
   <label htmlFor="role">Target role</label><input id="role" value={role} maxLength={100} onChange={e=>setRole(e.target.value)} placeholder="e.g. Junior Data Scientist"/>
   <label htmlFor="job">Job description</label><textarea id="job" rows="7" maxLength={15000} value={job} onChange={e=>setJob(e.target.value)} placeholder="Paste the job requirements…"/>
   <div className="check"><input id="save" type="checkbox" checked={save} onChange={e=>setSave(e.target.checked)}/><label htmlFor="save">Save score and skill labels locally</label></div>
   <div className="check"><input id="ai" type="checkbox" checked={ai} onChange={e=>setAI(e.target.checked)}/><label htmlFor="ai">Enable optional external AI coach (skill labels only)</label></div>
   {ai&&!health.ai_configured&&<small className="muted">No API key configured. Local suggestions still work.</small>}
   <button className="primary" disabled={busy||resume.trim().length<40||job.trim().length<25} onClick={run}>{busy?'Working…':'Analyze resume'} <span>→</span></button>
  </section><div className="results">{!result?<section className="panel empty-panel"><Empty/></section>:<>
   <section className="panel score-panel">{snapshot && (snapshot.resume!==resume||snapshot.job!==job||snapshot.role!==(role||"Target role"))&&<p className="method">Inputs changed. Re-run analysis to update these results.</p>}<div className="section-head"><div><div className="eyebrow">COMPATIBILITY ESTIMATE</div><h2>{result.role}</h2></div><button className="secondary" onClick={download}>↓ PDF report</button></div><div className="score-row"><div className="gauge" style={{'--score':result.score+'%'}}><div><strong>{result.score}</strong><small>OUT OF 100</small></div></div><div><h2>{result.score>=75?'Strong alignment':result.score>=50?'Room to improve':'Build your alignment'}</h2><p>{result.matched.length} of {result.matched.length+result.missing.length} recognized job skills matched.</p><div className="metrics"><div><strong>{result.similarity}%</strong><small>TEXT RELEVANCE</small></div><div><strong>{result.coverage===null?'N/A':result.coverage+'%'}</strong><small>SKILL COVERAGE</small></div></div></div></div><p className="method">{result.method}</p><p className="muted text-xs">{result.notice}</p></section>
   <section className="panel detail"><div className="tabs" role="tablist" aria-label="Analysis sections">{['Overview','Skills','Interview','Roadmap'].map(t=><button role="tab" aria-selected={tab===t} key={t} className={tab===t?'selected':''} onClick={()=>setTab(t)}>{t}</button>)}</div>
   {tab==='Overview'&&<><h2>Score breakdown</h2>{result.factors.map(f=><div className="factor" key={f.label}><div className="factor-title"><strong>{f.label}</strong><span>{f.score===null?'N/A':f.score+'%'} <small>· {f.weight}% base weight</small></span></div><div className="track"><div style={{width:(f.score||0)+'%'}}/></div><p>{f.detail}</p></div>)}<h2 className="mt-6">Recommended improvements</h2>{result.recommendations.map((x,i)=><div className="tip" key={i}><span>{String(i+1).padStart(2,'0')}</span>{x}</div>)}{result.ai_status&&<p className="muted">{result.ai_status}</p>}{result.ai_tips&&<p className="ai-tip">{result.ai_tips}</p>}</>}
   {tab==='Skills'&&<><h2>Matched skills</h2><div className="tags">{result.matched.length?result.matched.map(s=><Tag key={s}>{s}</Tag>):<p>None recognized.</p>}</div><h2 className="mt-6">Learning gaps</h2><div className="tags">{result.missing.length?result.missing.map(s=><Tag key={s} kind="gap">{s}</Tag>):<p>No catalog gaps detected.</p>}</div><h2 className="mt-6">All recognized resume skills</h2><div className="tags">{result.recognized.map(s=><Tag key={s} kind="neutral">{s}</Tag>)}</div></>}
   {tab==='Interview'&&<><h2>Practice questions</h2>{result.interview.map((q,i)=><div className="tip" key={i}><span>{String(i+1).padStart(2,'0')}</span>{q}</div>)}</>}
   {tab==='Roadmap'&&<><h2>Personal learning roadmap</h2>{result.roadmap.map((r,i)=><div className="tip" key={r.skill}><span>{String(i+1).padStart(2,'0')}</span><div><strong>{r.skill}</strong><p>{r.action}</p></div></div>)}</>}
   </section></>}</div></div>}
  <footer>HireLens AI · Built for learning and self-assessment · Not an employment decision tool</footer></main>
 </div>
}
createRoot(document.getElementById('root')).render(<App/>)
