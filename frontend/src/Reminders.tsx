import {useEffect,useState} from 'react';
import {Link} from 'react-router-dom';

type Subject={id:string;name:string};
type Task={id:string;subject_id:string;title:string};
type Reminder={id:string;subject_id:string;task_id:string|null;title:string;due_date:string;repeat_days:number|null;is_active:boolean;completed_count:number};
const base=import.meta.env.VITE_API_BASE_URL||'/api/v1';
const today=()=>new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Seoul',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
async function request<T>(path:string,method='GET',body?:unknown):Promise<T>{
  const response=await fetch(base+path,{method,headers:{'Content-Type':'application/json'},body:body===undefined?undefined:JSON.stringify(body)});
  if(!response.ok){const data=await response.json().catch(()=>({}));throw new Error(data?.detail?.message||'요청에 실패했습니다.');}
  return response.json();
}

export function ReminderNotifier({enabled}:{enabled:boolean}){
  useEffect(()=>{if(!enabled||typeof Notification==='undefined'||Notification.permission!=='granted')return;
    async function notify(){try{const due=await request<Reminder[]>(`/reminders?due_before=${today()}`);for(const item of due){const key=`studyflow-reminder:${item.id}:${item.due_date}`;if(localStorage.getItem(key))continue;new Notification('StudyFlow 복습 알림',{body:item.title});localStorage.setItem(key,'1');}}catch{/* 알림 실패는 화면 작업을 막지 않는다. */}}
    void notify();const timer=setInterval(()=>void notify(),60000);return()=>clearInterval(timer);
  },[enabled]);return null;
}

export function DueReminders(){
  const[due,setDue]=useState<Reminder[]>([]);
  useEffect(()=>{request<Reminder[]>(`/reminders?due_before=${today()}`).then(setDue).catch(()=>{});},[]);
  if(!due.length)return null;
  return <section className="panel"><div className="section-head"><h2>복습할 내용 {due.length}개</h2><Link to="/reminders">알림 관리</Link></div>{due.slice(0,3).map(item=><div className="task-row" key={item.id}><div className="task-title"><b>{item.title}</b><small>{item.due_date}</small></div></div>)}</section>;
}

export default function Reminders(){
  const[subjects,setSubjects]=useState<Subject[]>([]),[tasks,setTasks]=useState<Task[]>([]),[reminders,setReminders]=useState<Reminder[]>([]);
  const[subject,setSubject]=useState(''),[task,setTask]=useState(''),[title,setTitle]=useState(''),[due,setDue]=useState(today()),[repeat,setRepeat]=useState('');
  const[editing,setEditing]=useState<string|null>(null),[enabled,setEnabled]=useState(false),[error,setError]=useState(''),[busy,setBusy]=useState(false),[loading,setLoading]=useState(true);
  async function load(){setLoading(true);try{const [s,t,r,c]=await Promise.all([request<Subject[]>('/subjects'),request<Task[]>('/tasks'),request<Reminder[]>('/reminders'),request<{browser_reminders_enabled:boolean}>('/settings')]);
    setSubjects(s);setTasks(t);setReminders(r);setEnabled(c.browser_reminders_enabled);setSubject(prev=>prev||s[0]?.id||'');setError('');
  }catch(e){setError(String(e));}finally{setLoading(false);}}
  useEffect(()=>{void load();},[]);
  function reset(){setEditing(null);setTask('');setTitle('');setDue(today());setRepeat('');}
  async function submit(){if(!subject||!title.trim()||busy)return;setBusy(true);try{
    const body={title:title.trim(),due_date:due,repeat_days:repeat?Number(repeat):null};
    if(editing)await request(`/reminders/${editing}`,'PATCH',body);
    else await request('/reminders','POST',{...body,subject_id:subject,task_id:task||null});
    reset();await load();
  }catch(e){setError(String(e));}finally{setBusy(false);}}
  async function complete(item:Reminder){try{await request(`/reminders/${item.id}/complete`,'POST',{expected_due_date:item.due_date});await load();}catch(e){setError(String(e));}}
  async function remove(item:Reminder){if(!confirm('이 복습 알림을 삭제할까요?'))return;try{await request(`/reminders/${item.id}`,'DELETE');await load();}catch(e){setError(String(e));}}
  async function toggleNotifications(){if(!enabled){if(typeof Notification==='undefined'){setError('이 브라우저에서는 알림을 지원하지 않습니다.');return;}const permission=await Notification.requestPermission();if(permission!=='granted'){setError('브라우저 알림 권한이 허용되지 않았습니다.');return;}}
    try{const next=!enabled;await request('/settings','PATCH',{browser_reminders_enabled:next});setEnabled(next);setError('');}catch(e){setError(String(e));}}
  return <><section className="panel"><h2>{editing?'복습 알림 수정':'복습 알림 추가'}</h2><p className="muted">예정일이 되면 앱에서 알림을 확인할 수 있습니다. 반복 간격을 설정하면 완료할 때 다음 예정일로 이동합니다.</p>
    <form onSubmit={e=>{e.preventDefault();void submit();}}><div className="two"><label>과목<select required disabled={!!editing} value={subject} onChange={e=>{setSubject(e.target.value);setTask('');}}><option value="">선택</option>{subjects.map(s=><option key={s.id} value={s.id}>{s.name}</option>)}</select></label><label>연결할 할 일 (선택)<select disabled={!!editing} value={task} onChange={e=>setTask(e.target.value)}><option value="">선택 안 함</option>{tasks.filter(t=>t.subject_id===subject).map(t=><option key={t.id} value={t.id}>{t.title}</option>)}</select></label></div>
      <label>복습할 내용<input required maxLength={160} value={title} onChange={e=>setTitle(e.target.value)}/></label><div className="two"><label>예정일<input required type="date" value={due} onChange={e=>setDue(e.target.value)}/></label><label>반복 간격 (일, 선택)<input type="number" min={1} max={365} value={repeat} onChange={e=>setRepeat(e.target.value)}/></label></div>
      <div className="actions"><button className="primary" disabled={!subject||busy}>{busy?'저장 중...':'저장'}</button>{editing&&<button type="button" onClick={reset}>취소</button>}</div>
    </form><div className="actions"><button onClick={()=>void toggleNotifications()}>{enabled?'브라우저 알림 끄기':'브라우저 알림 켜기'}</button><span className="muted">브라우저 알림은 앱이 열린 동안에만 표시됩니다.</span></div>
    {error&&<div className="error" role="alert">{error}</div>}
  </section><section className="panel"><h2>예정된 복습</h2>{loading?<p className="muted">알림을 불러오는 중...</p>:!reminders.length?<p className="muted">예정된 복습이 없습니다.</p>:reminders.map(item=><div className="task-row" key={item.id}><div className="task-title"><b>{item.title}</b><small>{item.due_date}{item.due_date<=today()?' · 복습할 차례':''} · {subjects.find(s=>s.id===item.subject_id)?.name}{item.repeat_days?` · ${item.repeat_days}일 간격`:''}</small></div><div className="actions"><button onClick={()=>{setEditing(item.id);setSubject(item.subject_id);setTask(item.task_id||'');setTitle(item.title);setDue(item.due_date);setRepeat(item.repeat_days?String(item.repeat_days):'');}}>편집</button><button onClick={()=>void complete(item)}>완료</button><button onClick={()=>void remove(item)}>삭제</button></div></div>)}</section></>;
}
