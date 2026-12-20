import React,{useState as state,useEffect} from 'react'
import {createRoot} from 'react-dom/client'
import {LayoutDashboard,Users,ClipboardList,ChartNoAxesCombined,UserCog,LogOut,Plus,Menu,X,Search,ChevronRight,ChevronLeft,ArrowRight,CalendarDays,Download,UserRoundPlus,Activity,ShieldCheck,TriangleAlert,Info,Eye,EyeOff,ArrowLeft,Leaf,Check,FileSpreadsheet,Printer,ChartSpline,Pencil,Archive,RotateCcw} from 'lucide-react'
import {ResponsiveContainer,AreaChart,Area,CartesianGrid,XAxis,YAxis,Tooltip,PieChart,Pie,BarChart,Bar} from 'recharts'
import '@fontsource-variable/manrope'
import './styles.css'

const pages=['Dashboard','Children','Assessments','Reports','User management','Aged out','CSV assessment']
const icons=[LayoutDashboard,Users,ClipboardList,ChartNoAxesCombined,UserCog,CalendarDays,FileSpreadsheet]
const bands=['Low','Moderate','High'],colors=['#079887','#f4b34b','#ec7276']
const band=p=>p>=.7?2:p>=.4?1:0
const code=n=>'NC-'+String(n).padStart(4,'0')
const sex=n=>n===1?'Male':'Female'
const pct=n=>(n*100).toFixed(1)+'%'
const initials=n=>n.split(' ').map(x=>x[0]).join('').slice(0,2).toUpperCase()
const fmt=d=>new Date(d+'T12:00').toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric'})
const form=e=>Object.fromEntries(new FormData(e.currentTarget))
async function api(url,body){
 const r=await fetch('/api/'+url,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{})
 const d=await r.json()
 if(!r.ok){
 if(r.status===401 && url!=='login')window.dispatchEvent(new Event('expired'))
 throw Error(Array.isArray(d.detail)?d.detail[0].msg:d.detail||'Request failed')}
 return d
}
function Logo(){return <div className="logo"><img width="39" src="/leaf.svg"/>Nutri<span>Care</span></div>}
function Landing({enter}){
 const dialog=React.useRef(null)
 const [signup,mode]=state(false)
 const [menu,setMenu]=state(false)
 const [metric,setMetric]=state('Weight')
 const weight=metric==='Weight'
 const values=weight?[8.4,8.8,9.1,9.7,10,10.6]:[71,74,76,78,81,83]
 const unit=weight?'kg':'cm'
 const label=metric+' ('+unit+')'
 const rows=values.map((value,i)=>({name:['Jan','Mar','May','Jul','Sep','Nov'][i],[label]:value}))
 const start=(create=false)=>{setMenu(false);mode(create);dialog.current.showModal()}
 const jump=id=>{setMenu(false);document.getElementById(id)?.scrollIntoView({behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'})}
 return <div className="welcome" id="top">
 <div className="homeBar"><div className="homeNav wrapHome">
 <Logo/>
 <nav className={menu?'expanded':''} aria-label="Main navigation">
 <button onClick={()=>jump('steps')}>How it works</button>
 <button onClick={()=>jump('preview')}>Growth tracking</button>
 <button onClick={()=>jump('questions')}>FAQs</button>
 </nav>
 <button className="primary" onClick={()=>start()}>Sign in <ArrowRight/></button>
 <button className="mobileNav" aria-expanded={menu} aria-label="Toggle navigation" onClick={()=>setMenu(!menu)}>{menu?<X/>:<Menu/>}</button>
 </div></div>
 <section className="homeHero wrapHome">
 <div className="homeCopy">
 <div className="kicker"><Leaf/> Child nutrition in Rwanda</div>
 <h1>Every visit tells<br/>a <em>growth story.</em></h1>
 <p>Whether you’re a parent, family member, guardian, babysitter or health worker, NutriCare helps you track growth and screen for malnutrition risk in children under five.</p>
 <div className="heroLinks"><button className="primary" onClick={()=>start(true)}>Create account<ArrowRight/></button><button className="tour" onClick={()=>jump('preview')}><ChartSpline/> See an example</button></div>
 </div>
 <div className="portrait">
 <img src="/children.png" alt="Two children laughing together outdoors in the sunshine" fetchPriority="high"/>
 <svg viewBox="0 0 85 76" aria-hidden="true"><path d="M10 41Q25 20 26 6M33 51Q52 33 66 28M42 68L79 66" stroke="#edaa38" fill="none" strokeLinecap="round" strokeWidth="9"/></svg>
 </div></section>
 <section id="steps"><div className="wrapHome">
 <h2>How NutriCare works</h2>
 <div className="steps">{[
 [Users,'Find a child','Search by name or ID, or create a profile with the child’s birth date and district.'],
 [ClipboardList,'Record a visit','Enter weight and height to review a screening score. Use a CSV file to assess a group.'],
 [ChartSpline,'Follow growth','Compare measurements across visits and review reports by district or age group.']
 ].map(([Icon,title,body],i)=><div key={title}><span><Icon/></span><h3>{title}</h3><p>{body}</p></div>)}</div>
 </div></section>
 <section id="preview" className="wrapHome">
 <div><div className="kicker">Growth tracking</div><h2>Six visits, <br/>at a glance.</h2>
 <p>Explore six visits from a fictional child’s record. Switch between weight and height to see how each measurement changed.</p></div>
 <div className="sampleChart">
 <div className="between wrap"><div><small>Latest {metric.toLowerCase()} · November</small><strong>{values[5]} {unit}</strong></div>
 <div className="switch">{['Weight','Height'].map(m=><button key={m} aria-pressed={metric===m} onClick={()=>setMetric(m)}>{m}</button>)}</div></div>
 <Trend rows={rows} keys={[label]}/>
 </div></section>
 <section id="questions" className="wrapHome"><h2>Common questions</h2>
 <div>{[
 ['Who can use NutriCare?','Parents, relatives, guardians and babysitters can create a caregiver account to track children in their care. Health workers sign in with an account provided by an administrator.'],
 ['What ages can I screen?','Screening covers birth through 59 months. From age five, children appear in Aged out and their previous visits remain available.'],
 ['What does the score mean?','The model estimates how likely the measurements are to match a stunting or wasting label in the historical survey. A score is a screening aid, not a diagnosis or prediction of future growth.'],
 ['Can I assess several children at once?','Yes. Under CSV assessment, download the template and upload up to 1,000 rows. Valid assessments are saved to the registry. Use fictional records in this local installation.']
 ].map(([q,a])=><details key={q}><summary>{q}<Plus/></summary><p>{a}</p></details>)}</div></section>
 <footer><div className="wrapHome"><Logo/><small>© {new Date().getFullYear()} NutriCare</small><button onClick={()=>jump('top')}>Back to top ↑</button></div></footer>
 <dialog className="authDialog" aria-label={signup?'Create account':'Sign in'} ref={dialog} onClick={e=>{if(e.target===dialog.current)dialog.current.close()}}>
 <div><button aria-label="Close dialog" className="closeSign" onClick={()=>dialog.current.close()}><X/></button><Logo/><Login key={String(signup)} signup={signup} mode={mode} reload={enter}/></div>
 </dialog></div>
}
function AccountFields({districts}){
 return <>
 <label>Full name<input name="name" autoComplete="name" placeholder="Your full name" minLength={2} maxLength={80} required/></label>
 <label>Phone number<input name="phone" type="tel" autoComplete="tel" placeholder="078 123 4567" maxLength={32} required/></label>
 <label>District<select name="district" required defaultValue=""><option value="">Select your district</option>{districts.map(d=><option key={d}>{d}</option>)}</select></label>
 <label>Email address <span>(optional)</span><input name="email" type="email" autoComplete="email" maxLength={120} placeholder="you@example.com"/></label>
 </>
}
function Login({reload,signup,mode}){
 const [show,toggle]=state(false),[err,error]=state(''),[busy,set]=state(false),[districts,list]=state([])
 useEffect(()=>{if(signup)api('districts').then(list).catch(()=>error('Could not load districts. Please reopen the form.'))},[signup])
 async function submit(e){
 e.preventDefault()
 const body=form(e)
 if(signup&&!body.relationship)body.relationship=null
 set(true);error('')
 try{await api(signup?'register':'login',body);await reload()}
 catch(ex){error(ex.message);set(false)}
 }
 return <form className="accountForm" onSubmit={submit}>
 <h2>{signup?'Create account':'Welcome back'}</h2>
 <p>{signup?'Sign up to track your child’s growth and review past assessments.':'Enter your full name or phone number to sign in.'}</p>
 {signup?<><AccountFields districts={districts}/><Relationship/></>:<label>Full name or phone number<input name="identifier" autoComplete="username" placeholder="Full name or phone number" maxLength={120} required/></label>}
 <label>Password<div className="relative"><input type={show?'text':'password'} name="password" autoComplete={signup?'new-password':'current-password'} minLength={8} maxLength={128} placeholder={signup?'At least 8 characters':'Your password'} required/><button type="button" className="eye" aria-label="Show or hide password" onClick={()=>toggle(!show)}>{show?<EyeOff/>:<Eye/>}</button></div></label>
 {err&&<p role="alert">{err}</p>}<button className="primary w-full mt-6" disabled={busy||signup&&!districts.length}>{busy?'Please wait…':signup?'Create account':'Sign in'} <ArrowRight/></button>
 <div className="authSwitch">{signup?'Already have an account?':'New to NutriCare?'} <button type="button" className="link" disabled={busy} onClick={()=>mode(!signup)}>{signup?'Sign in':'Create account'}</button></div>
 </form>
}
// Visits arrive newest first, with descending IDs for same-day entries.
function previousVisits(visits){
 const older=new Map(), byVisit=new Map()
 for(let i=visits.length-1;i>=0;i--){
   const v=visits[i]
   byVisit.set(v.id,older.get(v.child))
   older.set(v.child,v)
 }
 return byVisit
}
function riskChange(current,previous){
 if(!previous)return 'First visit'
 const now=band(current.score),before=band(previous.score)
 if(now===before)return ['Low risk maintained','Still moderate risk','Still high risk'][now]
 return (now<before?'Risk decreased':'Risk increased')+' from '+bands[before].toLowerCase()
}
function VisitRisk({visit,prior}){
 return <span className="visitRisk"><Badge p={visit.score}/><small>{riskChange(visit,prior)}</small></span>
}
function Badge({p}){return <span className={'badge b'+band(p)}><i/>{bands[band(p)]} risk</span>}
function Trend({rows,keys=['Assessments']}){
 return <ResponsiveContainer width="100%" height={224}><AreaChart data={rows} margin={{left:-24,right:16,top:15,bottom:0}}>
 <defs><linearGradient id="wash" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#12b29c" stopOpacity=".26"/><stop offset="100%" stopColor="#12b29c" stopOpacity=".01"/></linearGradient></defs>
 <CartesianGrid vertical={false} stroke="#e0e9ea" strokeDasharray="4 5"/><XAxis dataKey="name" axisLine={false} tickLine={false} tickMargin={10} fontSize={11}/><YAxis axisLine={false} tickLine={false} fontSize={11} allowDecimals={false}/><Tooltip/>
 {keys.map((k,i)=><Area key={k} type="monotone" dataKey={k} stroke={i?'#7383dd':'#008e7c'} strokeWidth={3} dot={{fill:'white',r:4,strokeWidth:2}} fill={i?'transparent':'url(#wash)'}/>)}</AreaChart></ResponsiveContainer>
}
function Overview({visits:v,children:cs}){
 const [span,range]=state(6)
 let counts=bands.map((name,i)=>({name:name+' risk',value:v.filter(x=>band(x.score)===i).length,fill:colors[i]}))
 let now=new Date(),rows=Array.from({length:span},(_,i)=>{
 let d=new Date(now.getFullYear(),now.getMonth()-span+i+1,1)
 return {name:d.toLocaleString('en',{month:'short'}),Assessments:v.filter(x=>x.day.startsWith(d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0'))).length}})
 return <><div className="stats">{[['Registered children',cs.filter(c=>!c.archived).length,Users],['Total assessments',v.length,ClipboardList],['Low risk',counts[0].value,ShieldCheck],['High risk',counts[2].value,TriangleAlert]].map(([label,n,I],i)=><section key={label}><div className={'tile t'+i}><I/></div><div><p>{label}</p><strong>{n}</strong></div></section>)}</div>
 <div className="charts"><section><div className="between mb-4"><h2>Assessment trends</h2><select aria-label="Trend period" value={span} onChange={e=>range(+e.target.value)}>{[3,6,12].map(n=><option key={n} value={n}>Last {n} months</option>)}</select></div><Trend rows={rows}/></section>
 <section><h2>Risk distribution</h2><div className="riskWheel"><PieChart width={184} height={184}><Pie data={counts} dataKey="value" innerRadius={65} outerRadius={87} paddingAngle={2} cornerRadius={5} startAngle={90} endAngle={-270} stroke="none"/></PieChart><div><strong>{v.length}</strong><p>Assessments</p></div></div>
 <div className="legend">{counts.map(t=><div key={t.name}><span><i style={{background:t.fill}}/>{t.name}</span><b>{t.value} <small>({Math.round(t.value*100/(v.length||1))}%)</small></b></div>)}</div></section></div></>
}
function GroupReport({v}){
 const [by,set]=state('Province')
 let groups={}
 for(let x of v){
 let k=by!=='Age group'?(x[by.toLowerCase()]||'Unrecorded'):Math.floor(x.age/12)*12+'–'+(Math.floor(x.age/12)*12+11)+' mo'
 groups[k]??={name:k,Low:0,Moderate:0,High:0}
 groups[k][bands[band(x.score)]]++
 }
 return <section><div className="between mb-6"><h2>Assessments by group</h2><select aria-label="Report grouping" onChange={e=>set(e.target.value)}><option>Province</option><option>District</option><option>Age group</option></select></div>
 <ResponsiveContainer width="100%" height={Math.max(210,Object.keys(groups).length*34+48)}><BarChart layout="vertical" data={Object.values(groups).sort((a,b)=>a.name.localeCompare(b.name,undefined,{numeric:true}))}><XAxis type="number" allowDecimals={false}/><YAxis width={125} dataKey="name" type="category" fontSize={11}/><Tooltip/>{bands.map((b,i)=><Bar key={b} stackId="a" dataKey={b} fill={colors[i]}/>)}</BarChart></ResponsiveContainer><p>Green · Low risk　 Amber · Moderate risk　 Coral · High risk</p></section>
}
function LocationFields({districts,initial}){
 const [district,setDistrict]=state(initial||'')
 return <div className="locations">
 <label>District<select name="district" required value={district} onChange={e=>setDistrict(e.target.value)}>
 <option value="">Select district</option>{Object.keys(districts).map(d=><option key={d}>{d}</option>)}</select></label>
 <label>Province<input readOnly value={districts[district]||''} placeholder="Auto-filled" /></label>
 </div>
}
const matches=(c,q)=>q.trim().toLowerCase().split(/\s+/).every(t=>[c.name,code(c.id),c.district,c.province].join(' ').toLowerCase().includes(t))
const ageLabel=c=>c.months==null?'Age unknown':c.months+' months'+(c.birth_date?'':' (estimated)')
function AgeStatus({c}){
 if(!c)return null
 const [style,label]=c.aged_out?['out','Aged out · 60+ months']:c.months==null?['unknown','Age needed']:c.months===59?['last','Eligible · final month']:['in','Within age range']
 return <span className={'ageStatus '+style} title="Current screening age range is 0–59 months">{label}</span>
}
function ChildPicker({records,selected,pick}){
 const [term,type]=state('')
 const results=records.filter(c=>matches(c,term))
 if(selected)return <div className="picked"><div><b>{selected.name}</b><small>{code(selected.id)} · {selected.district||'District missing'} · {selected.province} · {ageLabel(selected)}</small></div><button type="button" className="link" onClick={()=>{pick(null);type('')}}>Change</button></div>
 return <div className="picker">
 <div className="search"><Search/><input autoFocus aria-label="Find a child" autoComplete="off" placeholder="Type a name or child ID" value={term} onChange={e=>type(e.target.value)} onKeyDown={e=>{if(e.key==='Enter'){e.preventDefault();if(results.length===1)pick(results[0])}}}/></div>
 <small aria-live="polite">{results.length} {results.length===1?'match':'matches'} · Under-five screening</small>
 <div className="choices">{results.map(c=><button type="button" key={c.id} onClick={()=>pick(c)}><span className={'avatar a'+c.id%4}>{initials(c.name)}</span><div>{c.name}<small>{code(c.id)} · {sex(c.sex)} · {c.district||'District missing'} · {c.province} · {ageLabel(c)}</small></div><ChevronRight/></button>)}
 {!results.length&&<p>No eligible matches. Try another name or check Aged out.</p>}</div></div>
}
function Batch({reload}){
 const [file,choose]=state(null),[result,setResult]=state(null),[busy,setBusy]=state(false),[error,fail]=state('')
 useEffect(()=>()=>{if(result)URL.revokeObjectURL(result.url)},[result])
 function select(f){
   choose(null);fail('');setResult(null)
   if(!f)return
   if(!/\.csv$/i.test(f.name))return fail('Only .csv files are accepted. Export the spreadsheet as CSV first.')
   if(!f.size||f.size>1048576)return fail('Choose a nonempty CSV up to 1 MB.')
   choose(f)
 }
 async function run(){
   setBusy(true);fail('');setResult(null)
   try{
     const response=await fetch('/api/batch/assess?filename='+encodeURIComponent(file.name),{method:'POST',headers:{'Content-Type':'text/csv'},body:file})
     if(response.status===401){window.dispatchEvent(new Event('expired'));return}
     if(!response.ok)throw Error((await response.json()).detail)
     const counts=JSON.parse(response.headers.get('X-Counts'))
     const url=URL.createObjectURL(await response.blob())
     const saved=JSON.parse(response.headers.get('X-Saved'))
     setResult({url,counts,saved})
     try{await reload()}catch{fail('Import saved. Refresh the page to see the updated totals.')}
   }catch(e){fail(e.message||'Could not assess this file.')}
   finally{setBusy(false)}
 }
 return <>
 <div className="batchGrid">
 <section><h2>Upload a CSV</h2>
 <label className="fileArea"><FileSpreadsheet/><b>{file?file.name:'Choose a CSV file'}</b><small>{file?'Select a different CSV':'CSV only · Up to 1 MB or 1,000 rows'}</small>
 <input aria-label="Choose a CSV file" type="file" accept=".csv,text/csv" disabled={busy} onChange={e=>{select(e.target.files[0]);e.target.value=''}}/></label>
 {error&&<p role="alert">{error}</p>}
 <button disabled={!file||busy} className="primary w-full mt-4" onClick={run}><Activity/>{busy?'Assessing children…':'Assess CSV'}</button>
 <p className="mt-4 text-sm">Use fictional records only. Scored visits are saved to Assessments. Aged-out children enter the registry only. Repeated rows and invalid records are skipped.</p></section>
 <section><h2>Prepare your file</h2><p className="my-3">Use one child per row with these six column names. Keep the header row and save as UTF-8 CSV.</p>
 <div className="fields">{['name','sex','age_months','weight_kg','height_cm','district'].map(k=><code key={k}>{k}</code>)}</div>
 <p className="my-4">Use Male or Female, whole months, kg and cm. Province is filled from district. Use child_id to link visits. For an existing profile use its NC- number. Without an ID, changed rows create new profiles.</p>
 <div className="flex flex-wrap gap-3"><a className="secondary" href="/NutriCare-template.csv" download><Download/>Blank template</a><a className="secondary" href="/NutriCare-100.csv" download><Download/>100-child sample</a></div></section>
 </div>
 {result&&<section role="status"><div className="between wrap"><h2>{Object.values(result.counts).reduce((a,b)=>a+b,0)} rows processed</h2>
 <a className="primary" href={result.url} download="NutriCare-results.csv"><Download/>Download results CSV</a></div>
 <div className="note mt-4"><Check/>{result.saved.children} new children · {result.saved.visits} assessments saved · {result.saved.duplicates} duplicates skipped</div><div className="batchSummary">{Object.entries(result.counts).map(([label,n],i)=><div key={label}><strong>{n}</strong><span className={'badge b'+i}><i/>{label}</span></div>)}</div>
 <p>Results include province, score_percent, status and notes. Aged out and Needs review rows have no score. Download before leaving this page.</p></section>}
 <div className="note"><Info/>Under-five SVM demo · Low below 40%, moderate from 40% to below 70%, high from 70%. Children aged 60 months or more are outside the model range.</div>
 </>
}
function Relationship({initial}){
 return <label>Your relationship to the child <span>(optional)</span>
 <select name="relationship" defaultValue={initial||''}>
 <option value="">Prefer not to say</option>
 {['Parent','Guardian','Grandparent','Sibling','Other family member','Babysitter','Other caregiver'].map(r=><option key={r}>{r}</option>)}
 </select></label>
}
function FamilyHome({records,visits,add,view,assess}){
 const [q,search]=state('')
 const children=records.filter(c=>!c.archived)
 if(!children.length)return <section className="familyEmpty">
 <span><Leaf/></span><h2>Add your first child</h2>
 <p>Start with a name and date of birth. After each visit, you’ll see the latest measurements here.</p>
 <button className="primary" onClick={add}><UserRoundPlus/>Add child</button></section>
 return <>
 {children.length>4&&<input className="familySearch" placeholder="Search your children" aria-label="Search your children" value={q} onChange={e=>search(e.target.value)}/>}
 <div className="familyCards">{children.filter(c=>matches(c,q)).map(c=>{
 const [latest,prior]=visits.filter(v=>v.child===c.id)
 return <section className="familyCard" key={c.id}>
 <div className="between wrap"><button className="person" onClick={()=>view(c)}><span className={'avatar a'+c.id%4}>{initials(c.name)}</span>
 <div>{c.name}<small>{ageLabel(c)}</small></div></button>
 {c.aged_out?<span className="ageStatus out">Aged out</span>:null}</div>
 {latest?<><p>Last visit · {fmt(latest.day)}</p><div className="familyMeasures">
 <div>Weight<strong>{latest.weight} kg</strong></div><div>Height<strong>{latest.height} cm</strong></div>
 </div></>:<p>{c.aged_out?'Under-five screening has ended.':'No visits yet. Add a first measurement to start tracking growth.'}</p>}
 <div className="between wrap"><button className="link" onClick={()=>view(c)}>{latest?'Growth & history':'View profile'} <ChevronRight/></button>
 {!c.aged_out&&<button className="primary" onClick={()=>assess(c.id)}><Plus/>New visit</button>}</div>
 </section>})}</div>
 {!children.some(c=>matches(c,q))&&<p>No matching children.</p>}
 </>
}
function FamilyHistory({visits,records,show}){
 const prior=previousVisits(visits)
 return <section className="familyHistory"><h2>Visit history</h2>
 {!visits.length&&<p>No saved visits yet.</p>}
 {visits.map(v=><button key={v.id} onClick={()=>show(v)}>
 <div><b>{records.find(c=>c.id===v.child)?.name}</b><small>{fmt(v.day)} · {v.age} months</small></div>
 <span>{v.weight} kg · {v.height} cm</span><VisitRisk visit={v} prior={prior.get(v.id)}/><ChevronRight/>
 </button>)}</section>
}
function restoredView({me,children},saved){
 if(!saved||saved.uid!==me.id||saved.role!==me.role)return null
 const {page,cid}=saved
 if(!Number.isInteger(page)||!pages[page]||(page===4&&me.role!=='Administrator'))return null
 if(cid!=null&&(![1,5].includes(page)||!children.some(c=>c.id===cid)))return null
 if(me.role==='Caregiver'&&cid==null&&![0,2].includes(page))return null
 return saved
}
function App(){
 const [checking,check]=state(true)
 const [data,update]=state(),[page,go]=state(0),[drawer,menu]=state(false),[modal,open]=state(null),[query,search]=state(''),[filter,select]=state(''),[offset,jump]=state(0),[size,setSize]=state(10),[cid,focus]=state(null),[err,error]=state(''),[msg,notify]=state(''),[busy,lock]=state(false),[metric,choose]=state('Weight (kg)')
 async function reload(){update(await api('data'))}
 function nav(p,id=null){go(p);menu(false);search('');select('');jump(0);focus(id);open(null);window.scrollTo(0,0)}
 function leave(){
   window.history.replaceState(null,'')
   update(null);nav(0);setSize(10)
 }
 useEffect(()=>{
   let active=true
   window.addEventListener('expired',leave)
   api('data').then(fresh=>{
     if(!active)return
     const view=restoredView(fresh,window.history.state)
     if(view){
       go(view.page);focus(view.cid);search(view.query);select(view.filter)
       jump(view.offset);setSize(view.size);choose(view.metric)
     }
     update(fresh)
   }).catch(()=>{if(active)update(null)}).finally(()=>{if(active)check(false)})
   return ()=>{active=false;window.removeEventListener('expired',leave)}
 },[])
 useEffect(()=>{
   if(data)window.history.replaceState({uid:data.me.id,role:data.me.role,page,cid,query,filter,offset,size,metric},'')
 },[data,page,cid,query,filter,offset,size,metric])
 useEffect(()=>{if(msg){const t=setTimeout(()=>notify(''),3000);return ()=>clearTimeout(t)}},[msg])
 useEffect(()=>{error('');const esc=e=>{if(e.key==='Escape'&&!busy){open(null);menu(false)}};window.addEventListener('keydown',esc);return ()=>window.removeEventListener('keydown',esc)},[modal])
 if(checking)return <p role="status" className="p-8 text-center">Loading NutriCare…</p>
 if(!data)return <Landing enter={async()=>{await reload();nav(0)}}/>
 const {me,users,visits:v,children:cs,districts}=data
 const family=me.role==='Caregiver'
 const familyHome=family&&page===0
 const pageName=i=>family?({0:'My children',1:'Child profile',2:'Visit history',5:'Child profile'}[i]||pages[i]):pages[i]
 const admin=me.role==='Administrator',profile=cs.find(c=>c.id===cid),child=id=>cs.find(c=>c.id===id),history=v.filter(x=>x.child===cid)
 const active=cs.filter(x=>!x.archived&&!x.aged_out)
 const selected=active.find(c=>c.id===modal?.child)
 const registry=page===1||page===5
 const older=modal?.kind==='New assessment'&&Number(modal.age)>=60
 const title=profile?profile.name:pageName(page)
 const assessment=(id,age=child(id)?.months)=>open({kind:'New assessment',child:id,age:age??''})
 const register=(c,back=false)=>open({kind:c?'Edit child':'Register child',c,back})
 const person=c=><button className="person" onClick={()=>nav(c.aged_out?5:1,c.id)}><span className={'avatar a'+c.id%4}>{initials(c.name)}</span><div>{c.name}<small>{code(c.id)}</small></div></button>
 async function run(fn){if(busy)return;lock(true);error('');try{await fn()}catch(e){error(e.message)}finally{lock(false)}}
 async function change(path,body,message){await api(path,body);await reload();open(null);notify(message)}
 function submit(e){
 e.preventDefault();let a=form(e)
 run(async()=>{
 if(modal.kind==='New assessment'){
 if(!selected||!districts[selected.district])return
 if(older){
 await change('children/'+selected.id+'/age',{age:+a.age},'Moved to Aged out')
 nav(family?0:5)
 return
 }
 const inputs={child:selected.id,weight:+a.weight,height:+a.height,age:+a.age}
 open({kind:'Assessment result',result:await api('predict',inputs),inputs})
 }else if(modal.kind==='Add user')await change('users',a,'Account created')
 else{
 const c=await api('children',{...a,relationship:a.relationship||null,birth_date:a.birth_date||null,id:modal.c?.id,sex:+a.sex})
 await reload();notify(modal.c?'Child updated':'Child registered')
 if(modal.back&&!c.aged_out)assessment(c.id,c.months);else nav(c.aged_out?5:1,c.id)
 }
 })
 }
 const prior=previousVisits(v)
 const rows=(page===4?[...users].sort((a,b)=>a.id-b.id):profile?history:registry?cs:page===0?v.slice(0,5):v).filter(x=>{
 const c=page===4||registry&&!profile?x:child(x.child)
 return (registry&&!profile?matches(c,query):[c.name,code(c.id),x.district,x.province,c.email,c.phone].join(' ').toLowerCase().includes(query.trim().toLowerCase()))&&
 (registry&&!profile?(page===5?x.aged_out:filter==='Archived'?x.archived:!x.archived&&(!!query.trim()||!x.aged_out)):!filter||bands[band(x.score)]===filter)})
 const directory=registry&&!profile
 const pageCount=Math.max(1,Math.ceil(rows.length/size))
 const idx=Math.min(offset,(pageCount-1)*size)
 if(offset!==idx)jump(idx)
 function turnPage(start){
   jump(start)
   const table=document.querySelector('.tablebox')
   if(table?.getBoundingClientRect().top<0)table.scrollIntoView({block:'start'})
 }
 const table=<section className="tablebox"><div className="between wrap">
 <h2>{page===0?'Recent assessments':profile?'Visit history':directory?(page===5?'Children aged 5 and over':'Child registry'):page===4?'Team members':'Assessment history'}</h2>
 {page===0?<button className="link" onClick={()=>nav(2)}>View all <ArrowRight/></button>:!profile&&<div className="flex gap-2 flex-wrap"><div className="search"><Search/><input placeholder={page===4?'Find a user':'Name, ID or location'} value={query} onChange={e=>{search(e.target.value);jump(0)}}/></div>{page!==4&&page!==5&&<select aria-label="Filter" value={filter} onChange={e=>{select(e.target.value);jump(0)}}><option value="">{directory?'Current':'All risks'}</option>{(directory?['Archived']:bands).map(b=><option key={b}>{b}</option>)}</select>}</div>}</div>
 {!directory&&page!==4&&<p className="ageKey">The badge shows current age eligibility. Each score reflects the visit date.</p>}<div className="overflow-x-auto"><table><thead><tr>{(directory?['Child','Age','Sex','District','Province','Last visit','Latest risk','']:page===4?['Name','Phone','Email','District','Role','Status','']:['Child','Age at visit','District','Province','Visit date','SVM score','Risk level','']).map(t=><th key={t}>{t}</th>)}</tr></thead>
 <tbody>{rows.slice(idx,idx+size).map(x=>{
 if(page===4)return <tr key={x.id}><td>{x.name}</td><td>{x.phone||"—"}</td><td>{x.email||"—"}</td><td>{x.district||"—"}</td><td>{x.role}</td><td>{x.active?'Active':'Disabled'}</td><td>{me.id!==x.id&&<button className="link" onClick={()=>run(()=>change('users/'+x.id+'/toggle',{},'Account updated'))}>{x.active?'Disable':'Enable'}</button>}</td></tr>
 if(directory){let last=v.find(t=>t.child===x.id);return <tr key={x.id}><td>{person(x)}</td><td>{ageLabel(x)}<AgeStatus c={x}/></td><td>{sex(x.sex)}</td><td>{x.district||'Unrecorded'}</td><td>{x.province||'—'}</td><td>{last?fmt(last.day):<>No saved visits{x.recorded_on&&<small className="block">Age recorded {fmt(x.recorded_on)}</small>}</>}</td><td>{last?<VisitRisk visit={last} prior={prior.get(last.id)}/>:x.aged_out?'Not assessed (60+ months)':'Not assessed'}</td><td><button onClick={()=>nav(x.aged_out?5:1,x.id)} aria-label="View profile"><ChevronRight/></button></td></tr>}
 return <tr key={x.id}><td>{person(child(x.child))}<AgeStatus c={child(x.child)}/></td><td>{x.age} mo</td><td>{x.district||'Unrecorded'}</td><td>{x.province||'—'}</td><td>{fmt(x.day)}</td><td>{pct(x.score)}</td><td><VisitRisk visit={x} prior={prior.get(x.id)}/></td><td><button aria-label="View assessment" onClick={()=>open({kind:'Assessment details',result:x})}><ChevronRight/></button></td></tr>
 })}</tbody></table></div>{!rows.length?<p className="p-8 text-center">No matching records.</p>:page!==0&&<div className="between footer flex-wrap gap-3">
 <p aria-live="polite">{pageCount>1&&<>Showing {idx+1} to {Math.min(idx+size,rows.length)} of </>}{rows.length} {page===4?(rows.length===1?'team member':'team members'):directory?(rows.length===1?'child':'children'):(rows.length===1?'assessment':'assessments')}</p>
 {pageCount===1&&<span className="ml-auto">Page 1 of 1</span>}
 {rows.length>10&&<div className="flex flex-wrap items-center gap-2">
 <label>Rows <select value={size} onChange={e=>{setSize(Number(e.target.value));turnPage(0)}}>{[10,25,50].map(n=><option key={n}>{n}</option>)}</select></label>
 {pageCount>1&&<>
 <button aria-label="Previous page" disabled={idx===0} onClick={()=>turnPage(idx-size)}><ChevronLeft/></button>
 <label>Page <select value={idx/size+1} onChange={e=>turnPage((Number(e.target.value)-1)*size)}>{Array.from({length:pageCount},(_,i)=><option key={i}>{i+1}</option>)}</select> of {pageCount}</label>
 <button aria-label="Next page" disabled={idx+size>=rows.length} onClick={()=>turnPage(idx+size)}><ChevronRight/></button>
 </>}
 </div>}
 </div>}</section>
 const result=modal?.result

 return <div className="shell">{drawer&&<div className="shade" onClick={()=>menu(false)}/>}
 <aside className={drawer?'shown':''}><Logo/><p className="eyebrow">WORKSPACE</p>
 {pages.map((p,i)=>{let Icon=icons[i];return (family&&![0,2].includes(i))||(i===4&&!admin)?null:<button key={p} className={'nav '+((family&&profile?0:page)===i?'selected':'')} onClick={()=>nav(i)}><Icon/>{pageName(i)}</button>})}
 <div className="spacer"/>
 <button className="nav" onClick={()=>run(async()=>{await api('logout',{});leave()})}><LogOut/>Sign out</button></aside>
 <main><header><button className="hamburger" aria-label="Menu" onClick={()=>menu(true)}><Menu/></button><div className="crumb">Workspace <ChevronRight/> <b>{pageName(page)}</b></div>
 <div className="spacer"/><div className="date"><CalendarDays/>{new Date().toLocaleDateString('en-GB',{weekday:'short',day:'numeric',month:'short',year:'numeric'})}</div>
 <div className="person"><span className="avatar">{initials(me.name)}</span><div>{me.name}<small>{me.relationship||me.role}</small></div></div></header>
 <article>{profile&&<button className="link" onClick={()=>nav(family?0:page)}><ArrowLeft/>Back to {family?'my children':page===5?'aged out':'children'}</button>}
 <div className="between wrap heading"><div><h1>{title}</h1>{profile&&<AgeStatus c={profile}/>}<p>{familyHome?'Welcome, '+me.name.split(' ')[0]+'. Follow each child’s growth and record a new visit here.':family&&profile?[ageLabel(profile),profile.relationship?'You are their '+profile.relationship.toLowerCase():null,profile.district].filter(Boolean).join(' · '):profile?[code(cid),sex(profile.sex),ageLabel(profile),profile.district||'District needed',profile.province||'Edit profile',profile.archived?'Archived':profile.aged_out?'Aged out':'Active'].join(' · '):['Each child counts once. Every saved visit counts as an assessment.','Manage registered children and their growth records.','Review saved screenings and individual results.','Visit counts and experimental SVM risk bands for all recorded assessments.','Manage access to the NutriCare workspace.','Screening ends at 60 months. Previous visits remain available here.','Screen multiple children and download a CSV with one result per row.'][page]}</p></div>
 <div className="flex gap-3 flex-wrap">{page===3||profile&&!family?<a className="secondary" href={'/api/report.xlsx'+(profile?'?child='+cid:'')}><Download/>Export Excel</a>:null}
 {familyHome&&cs.length>0&&<button className="primary" onClick={()=>register()}><UserRoundPlus/>Add child</button>}
 {page===0&&!family&&<button className="secondary" onClick={()=>register()}><UserRoundPlus/>Register child</button>}
 {(!family||profile)&&page!==6&&page!==3&&page!==5&&!profile?.aged_out&&!profile?.archived&&<button className="primary" onClick={()=>page===4?open({kind:'Add user'}):directory?register():assessment(cid)}><Plus/>{page===4?'Add user':directory?'Register child':family?'New visit':'New assessment'}</button>}</div></div>
 {err&&!modal&&<p role="alert">{err}</p>}
 {!family&&(page===0||page===3)&&<Overview visits={v} children={cs}/>}
 {familyHome?<FamilyHome records={cs} visits={v} add={()=>register()} view={c=>nav(c.aged_out?5:1,c.id)} assess={assessment}/>:page===6?<Batch reload={reload}/>:page===3?<GroupReport v={v}/>:<>
 {profile&&<>{profile.aged_out&&<div className="note"><CalendarDays/>Aged out · This child is outside the 0–59 month assessment range.</div>}<div className="flex gap-5"><button className="link" onClick={()=>register(profile)}><Pencil/>Edit child</button>{admin&&<button className="link" onClick={()=>run(async()=>{await change('children/'+cid+'/archive',{},'Registry updated')})}>{profile.archived?<><RotateCcw/>Restore</>:<><Archive/>Archive</>}</button>}</div>
 {history.length>0&&<section><div className="between mb-4"><h2>Growth over time</h2><select value={metric} aria-label="Measurement" onChange={e=>choose(e.target.value)}><option>Weight (kg)</option><option>Height (cm)</option></select></div><Trend rows={history.slice().reverse().map(x=>({name:fmt(x.day),[metric]:metric.startsWith('W')?x.weight:x.height}))} keys={[metric]}/></section>}</>}
 {family?<FamilyHistory records={cs} visits={profile?history:v} show={result=>open({kind:"Visit details",result})}/>:table}</>}
 </article></main>
 {msg&&<div className="toast" role="status"><Check/>{msg}</div>}
 {modal&&<div className="overlay"><section className="dialog" role="dialog" aria-modal="true" aria-label={modal.kind}>
 <div className="between mb-5"><h2>{modal.kind}</h2><button aria-label="Close" disabled={busy} onClick={()=>open(null)}><X/></button></div>
 {result?<><div className="between"><b>{child(result.child).name}</b><p>{fmt(result.day)}</p></div>
 <AgeStatus c={child(result.child)}/><p>Age at visit · {result.age} months · {sex(result.sex)} · {result.district||'District unrecorded'} {result.province&&'· '+result.province}</p>
 <div className="result"><Badge p={result.score}/><h1>{pct(result.score)}</h1><p>SVM probability</p><div className="track"><div style={{width:pct(result.score),background:colors[band(result.score)]}}/></div>
 <div className="between"><b>{result.weight} kg</b><b>{result.height} cm</b></div></div>
 <div className="note"><Info/>Experimental model score, not a diagnosis. Moderate starts at 40% and high at 70%. These bands do not measure severity.</div>
 <p className="mt-3">Assessed by {result.worker}</p>
 {modal.inputs?<div className="actions"><button className="secondary" onClick={()=>open({kind:'New assessment',...modal.inputs})}>Edit inputs</button><button className="primary" disabled={busy} onClick={()=>run(async()=>{await change('save',modal.inputs,'Assessment saved');nav(1,result.child)})}><Check/>Save assessment</button></div>:<button className="primary mt-5" onClick={()=>window.print()}><Printer/>Print / PDF</button>}</>:
 <form onSubmit={submit} key={modal.kind}>
 {modal.kind==='New assessment'?<>
 <div className="between"><b>Child</b><button className="link" type="button" onClick={()=>register(null,true)}><Plus/>Register child</button></div>
 <ChildPicker records={active} selected={selected} pick={c=>assessment(c?.id)}/>
 {selected&&!districts[selected.district]&&<div className="mt-5"><p>Choose the child's district before recording measurements.</p><button className="link mt-3" type="button" onClick={()=>register(selected,true)}><Pencil/>Add district and continue</button></div>}
 {selected&&districts[selected.district]&&<><label>Age (months)<input required type="number" name="age" value={modal.age??''} onChange={e=>open({...modal,age:e.target.value})} readOnly={!!selected.birth_date} min="0" max="215" placeholder="Completed months"/></label>
 {older?<div className="note mt-5"><span className="ageStatus out">Aged out</span>At 60 months or older, save the age to move this child to Aged out. No prediction will be made.</div>:<>
 <div className="grid grid-cols-2 gap-4"><label>Weight (kg)<input required type="number" name="weight" defaultValue={modal.weight} min="2" max="25" step=".01" placeholder="2–25"/></label><label>Height (cm)<input required type="number" name="height" defaultValue={modal.height} min="40" max="130" step=".1" placeholder="40–130"/></label></div>
 <div className="note mt-5"><Activity/>{family?'Check the measurements before saving this visit.':'District and province are for reporting. New scores average the SVM results across historical survey locations.'}</div></>}</>}
 </>:<>
 {modal.kind!=='Add user'&&<label>Full name<input name="name" required minLength="2" maxLength="80" defaultValue={modal.c?.name} placeholder="Enter full name"/></label>}
 {modal.kind==='Add user'?<><AccountFields districts={Object.keys(districts)}/><label>Password<input type="password" required minLength="8" name="password" placeholder="At least 8 characters"/></label><label>Role<select name="role"><option>Health worker</option><option>Administrator</option></select></label></>:<>
 <label>Sex<select name="sex" required defaultValue={modal.c?.sex||''}><option value="">Select sex</option><option value="1">Male (1)</option><option value="2">Female (2)</option></select></label>
 <label>Date of birth<input type="date" name="birth_date" max={data.today} defaultValue={modal.c?.birth_date||''} required={!modal.c||!!modal.c.birth_date}/></label>
 <small>At age 5, children automatically move to Aged out.</small>
 {family&&<Relationship initial={modal.c?modal.c.relationship:me.relationship}/>}
 <LocationFields districts={districts} initial={modal.c?.district||me.district}/>
 <div className="note mt-5"><Info/>Use fictional details. The sex codes are assumed for this demonstration.</div></>}
 </>}
 <div className="actions"><button className="secondary" type="button" onClick={()=>open(null)}>Cancel</button><button className="primary" disabled={busy||(modal.kind==='New assessment'&&!districts[selected?.district])}>{modal.kind==='New assessment'?(older?'Save age':'Predict risk'):modal.kind==='Edit child'?'Save changes':modal.kind}<ArrowRight/></button></div>
 </form>}
 {err&&<p role="alert">{err}</p>}</section></div>}
 </div>
}
createRoot(document.getElementById('root')).render(<App/>)
