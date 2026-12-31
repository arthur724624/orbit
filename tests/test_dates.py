from test_roles import Case
from calendar_tool import parse_local

class DateTests(Case):
    def test_times(self):
        for prompt,expected in [
          ('后天下午四点一刻会谈，持续一小时','2027-01-02 16:15 / 2027-01-02 17:15'),
          ('今晚十一点四十分出发，持续75分钟','2026-12-31 23:40 / 2027-01-01 00:55'),
          ('esok pukul 6 petang latihan 20 minit','2027-01-01 18:00 / 2027-01-01 18:20'),
          ('tomorrow 12:15 am for 105 minutes','2027-01-01 00:15 / 2027-01-01 02:00'),
          ('明天下午两点半上课，时长一个半小时','2027-01-01 14:30 / 2027-01-01 16:00')]:
            start,end=parse_local(prompt,self.q.clock)
            self.assertEqual(f'{start:%Y-%m-%d %H:%M} / {end:%Y-%m-%d %H:%M}',expected)
    def test_ambiguous(self):
        with self.assertRaises(ValueError):parse_local('明天 07:00 和 16:00 两场会议',self.q.clock)