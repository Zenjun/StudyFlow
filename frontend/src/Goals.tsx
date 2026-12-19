import {useEffect,useState} from 'react';

type Milestone={id:string;title:string;sort_order:number;is_completed:boolean};
type Goal={id:string;title:string;description:string|null;start_date:string;target_date:string;status:'active'|'paused'|'completed';milestones:Milestone[]};
const base=import.meta.env.VITE_API_BASE_URL||'/api/v1';
async function request<T>(path:string,method='GET',body?:unknown):Promise<T>{
  const response=await fetch(base+path,{method,headers:{'Content-Type':'application/json'},body:body===undefined?undefined:JSON.stringify(body)});
  if(!response.ok){const data=await response.json().catch(()=>({}));throw new Error(data?.detail?.message||'요청에 실패했습니다.');}
  return response.json();
}
export default function Goals(){
  const[goals,setGoals]=useState<Goal[]>([]),[error,setError]=useState(''),[loading,setLoading]=useState(true);
  const[editing,setEditing]=useState<Goal|null>(null),[title,setTitle]=useState(''),[description,setDescription]=useState('');
  const[start,setStart]=useState(new Date().toISOString().slice(0,10)),[target,setTarget]=useState(new Date().toISOString().slice(0,10));
  const[status,setStatus]=useState<Goal['status']>('active'),[drafts,setDrafts]=useState<Record<string,string>>({});
  async function reload(){setLoading(true);try{setGoals(await request<Goal[]>('/goals'));setError('');}catch(e){setError(String(e));}finally{setLoading(false);}}
  useEffect(()=>{void reload();},[]);
  async function change(path:string,method:string,body?:unknown){try{await request(path,method,body);await reload();return true;}catch(e){setError(String(e));return false;}}
  function edit(goal:Goal){setEditing(goal);setTitle(goal.title);setDescription(goal.description||'');setStart(goal.start_date);setTarget(goal.target_date);setStatus(goal.status);}
  function clear(){setEditing(null);setTitle('');setDescription('');setStart(new Date().toISOString().slice(0,10));setTarget(new Date().toISOString().slice(0,10));setStatus('active');}
  return <><section className="panel"><h2>{editing?'목표 수정':'목표 추가'}</h2><form onSubmit={async e=>{e.preventDefault();if(target<start){setError('목표 종료일은 시작일보다 빠를 수 없습니다.');return;}const ok=await change(editing?`/goals/${editing.id}`:'/goals',editing?'PATCH':'POST',{title,description,start_date:start,target_date:target,status});if(ok)clear();}}>
    <label>목표 이름<input required maxLength={160} value={title} onChange={e=>setTitle(e.target.value)}/></label>
    <label>설명<textarea value={description} onChange={e=>setDescription(e.target.value)}/></label>
    <div className="two"><label>시작일<input required type="date" value={start} onChange={e=>setStart(e.target.value)}/></label><label>목표일<input required type="date" min={start} value={target} onChange={e=>setTarget(e.target.value)}/></label></div>
    <label>상태<select value={status} onChange={e=>setStatus(e.target.value as Goal['status'])}><option value="active">진행 중</option><option value="paused">일시 중지</option><option value="completed">완료</option></select></label>
    <div className="actions"><button className="primary">{editing?'수정':'추가'}</button>{editing&&<button type="button" onClick={clear}>취소</button>}</div>
  </form></section>
  {error&&<div className="error" role="alert">{error}<button onClick={()=>void reload()}>다시 시도</button></div>}
  {loading&&<p className="muted">목표를 불러오는 중...</p>}
  {!loading&&!goals.length&&<div className="empty">등록된 목표가 없습니다.</div>}
  {goals.map(goal=><section className="panel" key={goal.id}><div className="section-head"><div><h2>{goal.title}</h2><p className="muted">{goal.start_date} ~ {goal.target_date} · {goal.status==='active'?'진행 중':goal.status==='paused'?'일시 중지':'완료'} · 마일스톤 {goal.milestones.filter(m=>m.is_completed).length}/{goal.milestones.length}</p></div><div className="actions"><button onClick={()=>edit(goal)}>편집</button><button onClick={()=>{if(confirm('목표와 마일스톤을 삭제할까요?'))void change(`/goals/${goal.id}`,'DELETE');}}>삭제</button></div></div>
    {goal.description&&<p>{goal.description}</p>}
    {goal.milestones.map(m=><div className="task-row" key={m.id}><input type="checkbox" aria-label={`${m.title} 완료`} checked={m.is_completed} onChange={()=>void change(`/goals/${goal.id}/milestones/${m.id}`,'PATCH',{is_completed:!m.is_completed})}/><div className="task-title"><b className={m.is_completed?'done':''}>{m.title}</b></div><button aria-label={`${m.title} 삭제`} onClick={()=>void change(`/goals/${goal.id}/milestones/${m.id}`,'DELETE')}>삭제</button></div>)}
    <form className="actions" onSubmit={async e=>{e.preventDefault();const value=drafts[goal.id]?.trim();if(!value)return;const ok=await change(`/goals/${goal.id}/milestones`,'POST',{title:value,sort_order:goal.milestones.length});if(ok)setDrafts({...drafts,[goal.id]:''});}}><input aria-label={`${goal.title} 마일스톤 추가`} placeholder="마일스톤 이름" maxLength={160} value={drafts[goal.id]||''} onChange={e=>setDrafts({...drafts,[goal.id]:e.target.value})}/><button>추가</button></form>
  </section>)}</>;
}
