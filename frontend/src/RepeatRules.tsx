import {useEffect,useState} from 'react';

type Subject={id:string;name:string};
type Rule={id:string;subject_id:string;title:string;start_date:string;end_date:string;weekdays_mask:number};
const base=import.meta.env.VITE_API_BASE_URL||'/api/v1';
const days=['월','화','수','목','금','토','일'];
const today=()=>new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Seoul',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
async function request<T>(path:string,method='GET',body?:unknown):Promise<T>{
  const response=await fetch(base+path,{method,headers:{'Content-Type':'application/json'},body:body===undefined?undefined:JSON.stringify(body)});
  if(!response.ok){const data=await response.json().catch(()=>({}));throw new Error(data?.detail?.message||'요청에 실패했습니다.');}
  return response.json();
}
export default function RepeatRules({subjects,onChange}:{subjects:Subject[];onChange:()=>Promise<void>}){
  const[rules,setRules]=useState<Rule[]>([]),[error,setError]=useState(''),[subject,setSubject]=useState(''),[busy,setBusy]=useState(false);
  const[title,setTitle]=useState(''),[minutes,setMinutes]=useState(60),[mask,setMask]=useState(31),[start,setStart]=useState(today()),[end,setEnd]=useState(today());
  useEffect(()=>{request<Rule[]>('/schedule-rules').then(setRules).catch(e=>setError(String(e)));},[]);
  useEffect(()=>{if(!subject&&subjects.length)setSubject(subjects[0].id);},[subjects,subject]);
  async function reload(){setRules(await request<Rule[]>('/schedule-rules'));await onChange();}
  async function create(){
    if(!subject||!mask||busy)return;
    setBusy(true);
    try{await request('/schedule-rules','POST',{subject_id:subject,title,estimated_minutes:minutes,priority:'medium',weekdays_mask:mask,start_date:start,end_date:end});setTitle('');setError('');await reload();}
    catch(e){setError(String(e));}finally{setBusy(false);}
  }
  async function remove(id:string){
    if(!confirm('반복 규칙을 삭제할까요? 이미 만든 할 일은 유지됩니다.'))return;
    try{await request(`/schedule-rules/${id}`,'DELETE');setError('');await reload();}catch(e){setError(String(e));}
  }
  return <section className="panel"><h2>반복 일정</h2><p className="muted">선택한 기간의 할 일을 한 번에 만듭니다. 이후 각 할 일의 날짜와 상태를 따로 바꿀 수 있습니다. 규칙 삭제 후에도 할 일은 유지됩니다.</p>
    <form onSubmit={e=>{e.preventDefault();void create();}}>
      <div className="two"><label>과목<select required value={subject} onChange={e=>setSubject(e.target.value)}><option value="">과목 선택</option>{subjects.map(s=><option key={s.id} value={s.id}>{s.name}</option>)}</select></label><label>할 일 이름<input required maxLength={160} value={title} onChange={e=>setTitle(e.target.value)}/></label></div>
      <div className="two"><label>시작일<input required type="date" value={start} onChange={e=>setStart(e.target.value)}/></label><label>종료일<input required type="date" min={start} value={end} onChange={e=>setEnd(e.target.value)}/></label></div>
      <label>예상 시간 (분)<input required type="number" min={1} max={1440} value={minutes} onChange={e=>setMinutes(Number(e.target.value))}/></label>
      <fieldset className="weekday-picker"><legend>반복 요일</legend>{days.map((day,i)=><label key={day}><input type="checkbox" checked={Boolean(mask&(1<<i))} onChange={()=>setMask(mask^(1<<i))}/>{day}</label>)}</fieldset>
      <button className="primary" disabled={!subjects.length||!mask||busy}>{busy?'생성 중...':'반복 할 일 만들기'}</button>
    </form>
    {error&&<div className="error" role="alert">{error}</div>}
    {rules.map(r=><div className="task-row" key={r.id}><div className="task-title"><b>{r.title}</b><small>{subjects.find(s=>s.id===r.subject_id)?.name} · {r.start_date} ~ {r.end_date} · {days.filter((_,i)=>r.weekdays_mask&(1<<i)).join('·')}</small></div><button onClick={()=>void remove(r.id)}>규칙 삭제</button></div>)}
  </section>;
}
