import sqlite3,json,sys,datetime
from grocy_api import api

def db():
    c=sqlite3.connect('private/meals.db')
    c.execute('CREATE TABLE IF NOT EXISTS meals(id TEXT PRIMARY KEY,title TEXT,rating REAL,items TEXT)')
    return c

def recent():
    return [(i,t,r,json.loads(x)) for i,t,r,x in db().execute('SELECT * FROM meals ORDER BY id DESC LIMIT 14')]

def log(key,title,rating,items):
    datetime.date.fromisoformat(key[:10])
    if rating is not None and not 0<=rating<=10: raise ValueError('rating')
    c=db()
    stock={int(s['product']['id']):s for s in api('stock')}
    rows=[]
    for pid,label,packs in items:
        s=stock.get(pid)
        if type(packs)!=int or packs<0: raise ValueError('whole packs only')
        ok=packs and s and int(s['product']['qu_id_stock'])==3 and float(s['amount'])>=packs
        rows.append(dict(pid=pid,label=label,packs=packs,status='verify' if ok else 'unreconciled'))
    with c:
        c.execute('INSERT INTO meals VALUES (?,?,?,?)',(key,title,rating,json.dumps(rows)))
    for row in rows:
        if row['status']=='verify':
            api(f"stock/products/{row['pid']}/consume",dict(amount=row['packs'],transaction_type='consume',spoiled=False))
            row['status']='deducted'
            with c:c.execute('UPDATE meals SET items=? WHERE id=?',(json.dumps(rows),key))

if __name__=='__main__':
    if len(sys.argv)==3:
        rating=float(sys.argv[2])
        if not 0<=rating<=10:raise ValueError()
        with db() as c:
            if not c.execute('UPDATE meals SET rating=? WHERE id=?',(rating,sys.argv[1])).rowcount:raise KeyError()
    else:log(**json.load(sys.stdin))
    print(recent()[:1])
