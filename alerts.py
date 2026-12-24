from kitchen import *
from html import escape
import sys

def events(p):
    z=ZoneInfo(p['zone'])
    for i,(name,m) in enumerate(p['days']):
        d=date.fromisoformat(p['week'])+timedelta(days=i)
        if not name or 'unplanned' in name.lower(): continue
        a,b=starts(d,p['window'],m or 60,z)
        target='–'.join(p['window'])
        if m:
            yield a,f'{name}: estimated start {a:%H:%M}–{b:%H:%M} for dinner at {target}.'
        else:
            yield a,f'{name}: check pack or recipe timings now for dinner at {target}.'
        for item,lead in p.get('thaw',{}).get(name,[]):
            if not m: raise ValueError('Need prep time before scheduling thaw')
            yield starts(d,p['window'],m+lead,z)[0],f'Move {item} to the fridge for {name}. Follow the pack and check fully thawed before cooking.'
    yield datetime.combine(date.fromisoformat(p['week'])+timedelta(days=6),time(11),z),'Time to plan next week’s dinners and check what needs ordering.'

def due(p,now):
    return '\n'.join(s for t,s in events(p) if 0 <= now.timestamp()-t.timestamp()<300)

if __name__=='__main__':
    _,p,_=week_plan(Path(__file__).parent/'private/week.json')
    if '--html' in sys.argv:
        print("""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>"""+escape(kitchen_name)+"""</title>
<style>body{background:#fff7e5;color:#193d30;max-width:620px;margin:auto;padding:6vw;font:19px Georgia}h1{font-size:clamp(36px,9vw,68px);letter-spacing:-2px;margin:12px 0}article{border-top:1px solid #9ba698;padding:16px 0;line-height:1.4}b{display:block;font:bold 13px monospace;color:#a43b19;text-transform:uppercase;margin-bottom:5px}header{border-bottom:5px solid;padding-bottom:22px}</style><header><b>THE WEEKLY MENU · UK</b><h1>"""+escape(kitchen_name)+"""</h1>""", ' – '.join(p['window']),'</header>')
        for line in preview(p):
            print('<article><b>'+escape(line[:6])+'</b>'+escape(line[6:].split('  ')[0].strip() or line[6:].strip().split('  ')[0])+'</article>')
        print('<h2>Reminder schedule</h2>')
        for t,s in sorted(events(p)): print(f'<article><b>{t:%a %d %b · %H:%M}</b>{escape(s)}</article>')
    else: print(due(p,datetime.now(timezone.utc)))
