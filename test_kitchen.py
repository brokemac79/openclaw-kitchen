from unittest import TestCase
from kitchen import starts, date, ZoneInfo

class TestDinner(TestCase):
    def test_start(self):
        for month in [6,12]:
            times=starts(date(2026,month,22),["17:45","18:00"],495,ZoneInfo("Europe/London"))
            self.assertEqual([t.strftime("%H:%M") for t in times],["09:30","09:45"])
