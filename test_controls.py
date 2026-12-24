import unittest,tempfile,json
from unittest.mock import patch
from pathlib import Path
import app,inventory as inv

class Controls(unittest.TestCase):
    def test_flow(self):
        with tempfile.TemporaryDirectory() as d, patch.object(inv,'path',Path(d)/'state'), patch.object(app,'file',Path(d)/'week'), patch.object(inv,'api') as api:
            api.return_value=[{'product':{'id':4},'amount':1}]
            inv.save(dict(rev=1,offset={'4':-1},sizes={'4':[6,'rolls']},leftovers={}))
            app.file.write_text(json.dumps(dict(zone='Europe/London',week='2026-12-21',window=['17:45','18:00'],days=[[str(i),20] for i in range(7)])))
            client=app.app.test_client()
            url='http://'+app.host
            def post(op,status=303,**kw):
                r=client.post('/',base_url=url,headers={'Origin':url},data=dict(op=op,rev=str(app.file.stat().st_mtime_ns),**kw))
                self.assertEqual(r.status_code,status)
            post('swap',day=1,other=0)
            self.assertEqual(json.loads(app.file.read_text())['days'][0][0],'1')
            post('swap',400,day=0,other=-1)
            post('cooked',version=1,use_4=2,left=1,dish='Lunch')
            self.assertEqual(inv.read()['offset']['4'],-3)
            post('cooked',409,version=1,use_4=2,left=1,dish='Lunch')
            post('left',version=2,batch=1,delta=-1)
            self.assertEqual(inv.read()['leftovers']['1']['q'],0)
            post('adjust',400,version=3,id=4,delta=-1,units=4)
            post('adjust',version=3,id=4,delta=-1,units=3)
            api.assert_called_with('stock/products/4/consume',dict(amount=1,transaction_type='consume',spoiled=False))
