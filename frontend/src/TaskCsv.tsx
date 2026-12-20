import {useState} from 'react';

type Importable={row:number;title:string;scheduled_date:string;estimated_minutes:number};
type Preview={importable:Importable[];skipped:{row:number;reason:string}[];current_digest:string;csv_digest:string};
const base=import.meta.env.VITE_API_BASE_URL||'/api/v1';
async function request<T>(path:string,body:unknown):Promise<T>{
  const response=await fetch(base+path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  if(!response.ok){const data=await response.json().catch(()=>({}));throw new Error(data?.detail?.message||'요청에 실패했습니다.');}
  return response.json();
}
export default function TaskCsv({onImported}:{onImported:()=>Promise<void>}){
  const[file,setFile]=useState<File|null>(null),[csvText,setCsvText]=useState(''),[preview,setPreview]=useState<Preview|null>(null);
  const[confirmation,setConfirmation]=useState(''),[error,setError]=useState(''),[notice,setNotice]=useState(''),[busy,setBusy]=useState(false);
  async function download(){try{const response=await fetch(base+'/export/tasks.csv');if(!response.ok)throw new Error('CSV 다운로드에 실패했습니다.');const blob=await response.blob();const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download='studyflow-tasks.csv';a.click();URL.revokeObjectURL(url);}catch(e){setError(String(e));}}
  async function inspect(){if(!file||busy)return;setBusy(true);setPreview(null);setConfirmation('');try{
    if(file.size>2*1024*1024)throw new Error('2MB 이하의 CSV 파일을 선택하세요.');
    const content=await file.text();const result=await request<Preview>('/import/tasks-csv/preview',{csv_text:content});
    setCsvText(content);setPreview(result);setError('');
  }catch(e){setCsvText('');setError(String(e));}finally{setBusy(false);}}
  async function apply(){if(!preview||confirmation!=='가져오기'||busy)return;setBusy(true);try{
    const result=await request<{created_count:number}>('/import/tasks-csv/apply',{csv_text:csvText,expected_current_digest:preview.current_digest,expected_csv_digest:preview.csv_digest,confirmation:'APPEND'});
    setFile(null);setCsvText('');setPreview(null);setConfirmation('');setError('');setNotice(`${result.created_count}개 할 일을 가져왔습니다.`);await onImported();
  }catch(e){setPreview(null);setError(String(e));}finally{setBusy(false);}}
  return <section className="panel settings"><h2>공부 계획 CSV</h2><p className="muted">CSV는 할 일만 포함합니다. 가져올 때 과목 이름이 현재 과목과 일치해야 합니다. 같은 과목·제목·날짜의 할 일은 건너뛰고 나머지를 추가합니다.</p>
    <button onClick={()=>void download()}>CSV 내보내기</button><label>CSV 파일<input type="file" accept=".csv,text/csv" onChange={e=>{setFile(e.target.files?.[0]||null);setPreview(null);setCsvText('');setConfirmation('');}}/></label><button disabled={!file||busy} onClick={()=>void inspect()}>{busy?'처리 중...':'CSV 미리보기'}</button>
    {error&&<div className="error" role="alert">{error}</div>}{notice&&<p role="status">{notice}</p>}
    {preview&&<div className="reschedule-preview"><h3>추가할 할 일 {preview.importable.length}개 · 건너뛸 행 {preview.skipped.length}개</h3>{preview.importable.slice(0,20).map(row=><p key={row.row}>{row.row}행 · {row.scheduled_date} · {row.title} · {row.estimated_minutes}분</p>)}{preview.skipped.slice(0,20).map(row=><p key={`skip-${row.row}`}>{row.row}행 건너뜀 · {row.reason}</p>)}<p className="muted">현재 계획이 미리보기 이후 바뀌면 적용을 거부합니다.</p><label>적용하려면 “가져오기” 입력<input value={confirmation} onChange={e=>setConfirmation(e.target.value)}/></label><button className="primary" disabled={!preview.importable.length||confirmation!=='가져오기'||busy} onClick={()=>void apply()}>할 일 추가</button></div>}
  </section>;
}
