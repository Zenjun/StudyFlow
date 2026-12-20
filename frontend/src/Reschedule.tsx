import {useState} from 'react';

type Move={task_id:string;title:string;from_date:string;to_date:string;estimated_minutes:number};
type Unplaced={task_id:string;title:string;from_date:string;estimated_minutes:number;reason:string};
type Preview={snapshot:string;moves:Move[];unplaced:Unplaced[];unplaced_minutes:number;daily_load:{date:string;planned_minutes:number;capacity_minutes:number}[]};
const base=import.meta.env.VITE_API_BASE_URL||'/api/v1';
const days=['월','화','수','목','금','토','일'];
const today=()=>new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Seoul',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
function addDays(day:string,offset:number){const d=new Date(day+'T00:00:00Z');d.setUTCDate(d.getUTCDate()+offset);return d.toISOString().slice(0,10);}
async function request<T>(path:string,body:unknown):Promise<T>{
  const response=await fetch(base+path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  if(!response.ok){const data=await response.json().catch(()=>({}));throw new Error(data?.detail?.message||'요청에 실패했습니다.');}
  return response.json();
}
export default function Reschedule({onApplied}:{onApplied:()=>Promise<void>}){
  const[baseDate,setBase]=useState(today()),[endDate,setEnd]=useState(addDays(today(),7)),[capacity,setCapacity]=useState(180),[mask,setMask]=useState(127);
  const[preview,setPreview]=useState<Preview|null>(null),[error,setError]=useState(''),[busy,setBusy]=useState(false);
  const params={base_date:baseDate,end_date:endDate,daily_capacity_minutes:capacity,weekdays_mask:mask};
  async function showPreview(){if(busy)return;setBusy(true);try{setPreview(await request<Preview>('/schedule/reschedule-preview',params));setError('');}catch(e){setError(String(e));setPreview(null);}finally{setBusy(false);}}
  async function apply(){if(!preview||busy||!confirm(`${preview.moves.length}개 할 일의 날짜를 변경할까요?`))return;setBusy(true);try{
    await request('/schedule/reschedule-apply',{...params,expected_snapshot:preview.snapshot});setPreview(null);setError('');await onApplied();
  }catch(e){setError(String(e));setPreview(null);}finally{setBusy(false);}}
  function change<T>(setter:(v:T)=>void,value:T){setter(value);setPreview(null);}
  return <section className="panel"><h2>밀린 계획 재배치</h2><p className="muted">기준일 이전·당일의 미완료 할 일을 다음 날부터 빈 시간에 배치합니다. 미리보기는 저장하지 않으며, 적용을 누를 때만 날짜가 바뀝니다. 할 일은 분할하지 않습니다.</p>
    <div className="two"><label>기준일<input type="date" value={baseDate} onChange={e=>change(setBase,e.target.value)}/></label><label>배치 종료일<input type="date" min={addDays(baseDate,1)} value={endDate} onChange={e=>change(setEnd,e.target.value)}/></label></div>
    <label>하루 공부 가능 시간 (분)<input type="number" min={1} max={1440} value={capacity} onChange={e=>change(setCapacity,Number(e.target.value))}/></label>
    <fieldset className="weekday-picker"><legend>공부 가능한 요일</legend>{days.map((day,i)=><label key={day}><input type="checkbox" checked={Boolean(mask&(1<<i))} onChange={()=>change(setMask,mask^(1<<i))}/>{day}</label>)}</fieldset>
    <button disabled={!mask||busy||endDate<=baseDate} onClick={()=>void showPreview()}>{busy?'계산 중...':'재배치 미리보기'}</button>
    {error&&<div className="error" role="alert">{error}</div>}
    {preview&&<div className="reschedule-preview"><h3>이동 제안 {preview.moves.length}개</h3>{preview.moves.length?preview.moves.map(m=><div className="task-row" key={m.task_id}><div className="task-title"><b>{m.title}</b><small>{m.from_date} → {m.to_date} · {m.estimated_minutes}분</small></div></div>):<p className="muted">이동할 수 있는 밀린 할 일이 없습니다.</p>}
      <h3>미배치 {preview.unplaced.length}개 · {preview.unplaced_minutes}분</h3>{preview.unplaced.map(item=><div className="task-row" key={item.task_id}><div className="task-title"><b>{item.title}</b><small>{item.estimated_minutes}분 · {item.reason}</small></div></div>)}
      <details><summary>날짜별 계획 시간</summary>{preview.daily_load.map(day=><p key={day.date}>{day.date}: {day.planned_minutes}/{day.capacity_minutes}분</p>)}</details>
      {preview.moves.length>0&&<button className="primary" disabled={busy} onClick={()=>void apply()}>이 제안 적용</button>}
    </div>}
  </section>;
}
