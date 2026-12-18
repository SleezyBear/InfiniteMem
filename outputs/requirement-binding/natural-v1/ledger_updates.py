from e8_recover import D
from datetime import datetime
import os
def update(title,desc,state=None,step=None,extra=""):
    p=D/'HANDBACK.md'
    lines=p.read_text(encoding="utf8").splitlines()
    stamp=datetime.now().astimezone().isoformat(timespec="seconds")
    changes={'- Updated:': f'- Updated: {stamp} by Codex. All times Dubai UTC+04. D = outputs/requirement-binding/natural-v1.'}
    if state: changes['- Running jobs:']='- Running jobs: '+state
    if step: changes['- Step in progress:']='- Step in progress: '+step
    for key,value in changes.items():
        i=next(i for i,l in enumerate(lines) if l.startswith(key))
        lines[i]=value
    lines=[l for l in lines if not l.startswith('- Queue session 86486 started')]
    if extra: lines.insert(next(i for i,l in enumerate(lines) if l.startswith('- Updated:')),extra)
    msg=f"\n### {stamp} - {title}\n{desc}\n"
    q=p.with_suffix('.md.update')
    q.write_text('\n'.join(lines)+'\n'+msg,encoding='utf8')
    os.replace(q,p)
    with (D/'execution.md').open('a',encoding='utf8') as f: f.write(msg)
