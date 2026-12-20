import {useState} from 'react';

type Preview={policy:string;backup_counts:Record<string,number>;current_counts:Record<string,number>;backup_digest:string;current_digest:string;exported_at:string};
const base=import.meta.env.VITE_API_BASE_URL||'/api/v1';
async function request<T>(path:string,body:unknown):Promise<T>{
  const response=await fetch(base+path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  if(!response.ok){const data=await response.json().catch(()=>({}));throw new Error(data?.detail?.message||'요청에 실패했습니다.');}
  return response.json();
}
export default function RestoreBackup({onRestored}:{onRestored:()=>Promise<void>}){
  const[file,setFile]=useState<File|null>(null),[backup,setBackup]=useState<unknown>(null),[preview,setPreview]=useState<Preview|null>(null);
  const[confirmation,setConfirmation]=useState(''),[error,setError]=useState(''),[notice,setNotice]=useState(''),[busy,setBusy]=useState(false);
  async function inspect(){if(!file||busy)return;setBusy(true);setPreview(null);setConfirmation('');try{
    if(file.size>10*1024*1024)throw new Error('10MB 이하의 백업 파일을 선택하세요.');
    const parsed=JSON.parse(await file.text());const result=await request<Preview>('/import/preview',{backup:parsed});
    setBackup(parsed);setPreview(result);setError('');
  }catch(e){setBackup(null);setError(String(e));}finally{setBusy(false);}}
  async function apply(){if(!backup||!preview||confirmation!=='복원'||busy)return;setBusy(true);try{
    await request('/import/apply',{backup,expected_current_digest:preview.current_digest,expected_backup_digest:preview.backup_digest,confirmation:'REPLACE'});
    setFile(null);setBackup(null);setPreview(null);setConfirmation('');setError('');setNotice('백업 복원이 완료되었습니다.');await onRestored();
  }catch(e){setPreview(null);setError(String(e));}finally{setBusy(false);}}
  return <section className="panel settings"><h2>JSON 백업 복원</h2><p className="muted">복원하면 현재 과목, 할 일, 공부 기록, 목표, 회고와 알림을 백업 내용으로 모두 교체합니다. 현재 데이터를 먼저 내보내 보관하세요. 진행 중인 타이머는 종료해야 합니다.</p>
    <label>백업 파일<input type="file" accept=".json,application/json" onChange={e=>{setFile(e.target.files?.[0]||null);setPreview(null);setBackup(null);setConfirmation('');}}/></label>
    <button disabled={!file||busy} onClick={()=>void inspect()}>{busy?'처리 중...':'복원 미리보기'}</button>
    {error&&<div className="error" role="alert">{error}</div>}{notice&&<p role="status">{notice}</p>}
    {preview&&<div className="reschedule-preview"><h3>복원 미리보기</h3><p>백업 시각: {new Date(preview.exported_at).toLocaleString('ko-KR',{timeZone:'Asia/Seoul'})}</p><table className="backup-table"><thead><tr><th>데이터</th><th>현재</th><th>복원 후</th></tr></thead><tbody>{Object.keys(preview.backup_counts).map(name=><tr key={name}><td>{name}</td><td>{preview.current_counts[name]||0}</td><td>{preview.backup_counts[name]}</td></tr>)}</tbody></table>
      <p className="muted">충돌 정책: 전체 교체. 복원 중 현재 데이터가 바뀌면 적용을 거부합니다.</p><label>적용하려면 “복원” 입력<input value={confirmation} onChange={e=>setConfirmation(e.target.value)}/></label><button className="primary" disabled={confirmation!=='복원'||busy} onClick={()=>void apply()}>현재 데이터 교체</button>
    </div>}
  </section>;
}
