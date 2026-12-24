import unittest
from alerts import *
class Alerts(unittest.TestCase):
 def test_plan(self):
    p=dict(zone='Europe/London',window=['17:45','18:00'],week='2026-12-21',days=[['fish',None],['curry',495]],thaw={'curry':[['beef',1440]]})
    check=lambda day,h,m:due(p,datetime(2026,12,day,h,m,tzinfo=timezone.utc))
    assert 'fridge' in check(21,9,30)
    assert 'fish' in check(21,16,45)
    assert '09:45' in check(22,9,30)
    assert not check(22,9,35)
    p['days'].reverse()
    assert not check(22,9,30)
