import datetime as dt
import json, re
from pathlib import Path
from urllib.request import urlopen
from urllib.error import HTTPError

today = dt.date.today()
path = Path('holidays.ics')
old = path.read_text(encoding='utf8')
header = old.split('BEGIN:VEVENT')[0]
events = {}
for year in range(2027, today.year + 2):
    try:
        with urlopen(f'https://raw.githubusercontent.com/NateScarlet/holiday-cn/master/{year}.json', timeout=30) as response:
            data = json.load(response)
    except HTTPError as e:
        if e.code == 404 and year > today.year and f'UID:cn-holiday-{year}-' not in old:
            break
        raise
    days = data['days']
    assert data['year'] == year and data['papers'] and 20 <= len(days) <= 60
    for item in days:
        d = dt.date.fromisoformat(item['date'])
        name, off = item['name'], item['isOffDay']
        assert d.year == year and d not in events and type(off) is bool
        assert re.fullmatch('[一-鿿]{1,12}', name)
        events[d] = (name, off)
assert events
lines = [header.rstrip()]
one = dt.timedelta(days=1)
for d, (name, off) in sorted(events.items()):
    start = end = d
    while events.get(start-one) == (name, True) and off:
        start -= one
    while events.get(end+one) == (name, True) and off:
        end += one
    title = '【休】'+name if off else '【班】'+name+'补班'
    desc = f'放假共{(end-start).days+1}天，今天是第{(d-start).days+1}天。' if off else '因'+name+'调休，今天上班。'
    lines.extend(['BEGIN:VEVENT', f'UID:cn-holiday-{d}@calendar.invalid',
        dt.datetime.now(dt.timezone.utc).strftime('DTSTAMP:%Y%m%dT%H%M%SZ'),
        f'DTSTART;VALUE=DATE:{d:%Y%m%d}', f'DTEND;VALUE=DATE:{d+one:%Y%m%d}',
        'SUMMARY:'+title, 'DESCRIPTION:'+desc, 'TRANSP:TRANSPARENT', 'END:VEVENT'])
new = '\n'.join(lines + ['END:VCALENDAR',''])
def stable(s):
    return re.sub('DTSTAMP:.*', '', s)
if stable(old) != stable(new):
    path.write_bytes(new.replace('\n','\r\n').encode())
Path('checked.txt').write_text(today.strftime('%Y-%m')+'\n')
