import csv
import hashlib
import io
from datetime import date

HEADERS=('subject','title','scheduled_date','estimated_minutes','priority','status','description')
PRIORITIES={'low','medium','high'}
STATUSES={'todo','in_progress','done'}

def safe_cell(value):
    return "'"+value if value and value[0] in ('=','+','-','@','\t','\r') else value

def original_cell(value):
    return value[1:] if value and value[0]=="'" and len(value)>1 and value[1] in ('=','+','-','@','\t','\r') else value


def write_tasks_csv(tasks,subjects):
    names={subject.id:subject.name for subject in subjects}
    output=io.StringIO(newline='')
    writer=csv.DictWriter(output,fieldnames=HEADERS)
    writer.writeheader()
    for task in sorted(tasks,key=lambda item:(item.scheduled_date,item.title,item.id)):
        writer.writerow({'subject':safe_cell(names[task.subject_id]),'title':safe_cell(task.title),
            'scheduled_date':task.scheduled_date.isoformat(),'estimated_minutes':task.estimated_minutes,
            'priority':task.priority,'status':task.status,'description':safe_cell(task.description or '')})
    return '\ufeff'+output.getvalue()


def parse_tasks_csv(csv_text,subjects,tasks):
    if len(csv_text.encode('utf-8'))>2*1024*1024:raise ValueError('CSV 파일은 2MB 이하여야 합니다.')
    reader=csv.DictReader(io.StringIO(csv_text.lstrip('\ufeff'),newline=''))
    if not reader.fieldnames or tuple(reader.fieldnames)!=HEADERS:raise ValueError('CSV 열 이름 또는 순서가 올바르지 않습니다.')
    subject_ids={subject.name:subject.id for subject in subjects}
    seen={(task.subject_id,task.title,task.scheduled_date) for task in tasks}
    rows=[];skipped=[]
    for number,row in enumerate(reader,start=2):
        if number>5001:raise ValueError('CSV는 최대 5000개 할 일만 가져올 수 있습니다.')
        if None in row or any(value is None for value in row.values()):raise ValueError(f'{number}행의 열 개수가 올바르지 않습니다.')
        subject_id=subject_ids.get(original_cell(row['subject']))
        title=original_cell((row['title'] or '').strip())
        if not subject_id:raise ValueError(f'{number}행의 과목이 없습니다: {row["subject"]}')
        if not title or len(title)>160:raise ValueError(f'{number}행의 제목 길이가 올바르지 않습니다.')
        try:scheduled=date.fromisoformat(row['scheduled_date'])
        except (TypeError,ValueError):raise ValueError(f'{number}행의 날짜 형식이 올바르지 않습니다.') from None
        try:minutes=int(row['estimated_minutes'])
        except (TypeError,ValueError):raise ValueError(f'{number}행의 예상 시간이 올바르지 않습니다.') from None
        if not 1<=minutes<=1440:raise ValueError(f'{number}행의 예상 시간은 1~1440분이어야 합니다.')
        if row['priority'] not in PRIORITIES or row['status'] not in STATUSES:raise ValueError(f'{number}행의 우선순위 또는 상태가 올바르지 않습니다.')
        key=(subject_id,title,scheduled)
        if key in seen:
            skipped.append({'row':number,'reason':'같은 과목·제목·날짜의 할 일이 이미 있습니다.'})
            continue
        seen.add(key)
        rows.append({'row':number,'subject_id':subject_id,'title':title,'scheduled_date':scheduled,
            'estimated_minutes':minutes,'priority':row['priority'],'status':row['status'],
            'description':original_cell(row['description']) or None})
    return rows,skipped


def csv_digest(csv_text):
    return hashlib.sha256(csv_text.encode('utf-8')).hexdigest()
