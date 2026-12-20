import {useEffect,useState} from 'react';

type Review={id:string;review_date:string;content:string};
type Summary={daily_seconds:Record<string,number>;total_seconds:number;planned_minutes:number;completed_tasks:number;total_tasks:number};
const base=import.meta.env.VITE_API_BASE_URL||'/api/v1';
const today=()=>new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Seoul',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
function addDays(day:string,offset:number){const d=new Date(day+'T00:00:00Z');d.setUTCDate(d.getUTCDate()+offset);return d.toISOString().slice(0,10);}
function monday(day:string){const n=new Date(day+'T00:00:00Z').getUTCDay();return addDays(day,-((n+6)%7));}
async function request<T>(path:string,method='GET',body?:unknown):Promise<T>{
  const response=await fetch(base+path,{method,headers:{'Content-Type':'application/json'},body:body===undefined?undefined:JSON.stringify(body)});
  if(!response.ok){const data=await response.json().catch(()=>({}));throw new Error(data?.detail?.message||'요청에 실패했습니다.');}
  return response.json();
}
export default function Reviews(){
  const[week,setWeek]=useState(monday(today())),[reviews,setReviews]=useState<Review[]>([]),[summary,setSummary]=useState<Summary|null>(null),[heat,setHeat]=useState<Summary|null>(null);
  const[content,setContent]=useState(''),[error,setError]=useState(''),[loading,setLoading]=useState(true),[saving,setSaving]=useState(false);
  const heatStart=addDays(monday(today()),-77);
  const heatDays=Array.from({length:84},(_,i)=>addDays(heatStart,i));
  async function load(){setLoading(true);try{
    const [r,s,h]=await Promise.all([request<Review[]>('/reviews'),request<Summary>(`/analytics?from=${week}&to=${addDays(week,6)}`),request<Summary>(`/analytics?from=${heatStart}&to=${addDays(heatStart,83)}`)]);
    setReviews(r);setSummary(s);setHeat(h);setContent(r.find(x=>x.review_date===week)?.content||'');setError('');
  }catch(e){setError(String(e));}finally{setLoading(false);}}
  useEffect(()=>{void load();},[week]);
  const selected=reviews.find(r=>r.review_date===week);
  async function save(){if(!content.trim()||saving)return;setSaving(true);try{
    await request(selected?`/reviews/${selected.id}`:'/reviews',selected?'PATCH':'POST',selected?{content}:{review_date:week,content});await load();
  }catch(e){setError(String(e));}finally{setSaving(false);}}
  async function remove(){if(!selected||!confirm('이 주의 회고를 삭제할까요?'))return;try{await request(`/reviews/${selected.id}`,'DELETE');await load();}catch(e){setError(String(e));}}
  return <><section className="panel"><div className="section-head"><div><h2>주간 회고</h2><p className="muted">주 시작일은 월요일입니다. 실제 공부 시간은 한국 시간 기준입니다.</p></div><label>살펴볼 주<input type="date" value={week} onChange={e=>setWeek(monday(e.target.value))}/></label></div>
    {loading?<p className="muted">기록을 불러오는 중...</p>:<><div className="kpis"><div className="card"><small>공부 시간</small><strong>{Math.floor((summary?.total_seconds||0)/60)}분</strong></div><div className="card"><small>계획 시간</small><strong>{summary?.planned_minutes||0}분</strong></div><div className="card"><small>완료한 할 일</small><strong>{summary?.completed_tasks||0}/{summary?.total_tasks||0}</strong></div></div><label>이번 주에 잘한 점과 다음 주 계획<textarea maxLength={5000} value={content} onChange={e=>setContent(e.target.value)}/></label><div className="actions"><button className="primary" disabled={!content.trim()||saving} onClick={()=>void save()}>{saving?'저장 중...':selected?'회고 수정':'회고 저장'}</button>{selected&&<button onClick={()=>void remove()}>삭제</button>}</div></>}
    {error&&<div className="error" role="alert">{error}<button onClick={()=>void load()}>다시 시도</button></div>}
  </section><section className="panel"><h2>최근 12주 집중 히트맵</h2><div className="heatmap" role="img" aria-label="최근 12주 날짜별 공부 시간">{heatDays.map(day=>{const minutes=Math.floor((heat?.daily_seconds[day]||0)/60);const level=minutes===0?0:minutes<30?1:minutes<60?2:minutes<120?3:4;return <span key={day} className={`heat-cell heat-${level}`} title={`${day}: ${minutes}분`}/>;})}</div><p className="muted">진한 색일수록 실제 집중 시간이 많습니다. 0분, 30분 미만, 60분 미만, 120분 미만, 120분 이상.</p></section></>;
}
