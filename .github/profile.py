"""Blue GitHub dashboard. Uses only Python's standard library and GitHub CLI."""
from datetime import datetime, timezone, timedelta, date
from collections import Counter
from html import escape
from pathlib import Path
import subprocess, json

def gh(*args):
    return json.loads(subprocess.check_output(['gh','api',*args]))

def collect(today):
    user='Vinit-tala-777'
    pages=gh('--paginate','--slurp',f'users/{user}/repos?type=owner&per_page=100')
    repos=[r for page in pages for r in page if not r['private']]
    langs=Counter()
    for r in repos:
        if not r['fork'] and r['size']:
            langs.update(gh('repos/'+r['full_name']+'/languages'))
    def window(a,b):
        start=today-timedelta(days=a)
        end=today-timedelta(days=b)
        return f'contributionsCollection(from:"{start}T00:00:00Z",to:"{end}T23:59:59Z")'
    query='query { user(login:"'+user+'") { '
    for i in range(12):
        query+=f'w{i}: '+window(7*i+6,7*i)+' { totalCommitContributions } '
    year=today.year
    while year>=2024:
        a=(today-date(year,1,1)).days
        b=max(0,(today-date(year,12,31)).days)
        if a-b>=365:
            query+=f'y{year}a: '+window(a,a-180)+' { totalCommitContributions totalPullRequestContributions totalIssueContributions contributionCalendar { weeks { contributionDays { date contributionCount } } } } '
            a-=181
        query+=f'y{year}: '+window(a,b)+' { totalCommitContributions totalPullRequestContributions totalIssueContributions contributionCalendar { weeks { contributionDays { date contributionCount } } } } '
        year-=1
    data=gh('graphql','-f','query='+query+'} }')['data']['user']
    years=[v for k,v in data.items() if k.startswith('y')]
    counts={d['date']:d['contributionCount'] for y in years for w in y['contributionCalendar']['weeks'] for d in w['contributionDays']}
    days=[counts[str(date(2024,1,1)+timedelta(days=i))] for i in range((today-date(2024,1,1)).days+1)]
    weeks=[data[f'w{i}']['totalCommitContributions'] for i in reversed(range(12))]
    totals=[len(repos),sum(r['stargazers_count'] for r in repos)]
    totals.extend(sum(y['total'+key+'Contributions'] for y in years) for key in ['Commit','PullRequest','Issue'])
    return totals,langs,days,weeks

def render(today,totals,langs,days,weeks):
    run=best=0
    finish=len(days)-1-int(not days[-1])
    peak=finish
    for i,n in enumerate(days[:finish+1]):
        run=run+1 if n else 0
        if run>best:
            best,peak=run,i
    def span(i,n):
        if not n: return 'No active days'
        end=today-timedelta(days=len(days)-1-i)
        start=end-timedelta(days=n-1)
        return end.strftime('%d %b %Y') if n==1 else f'{start:%d %b %y} – {end:%d %b %y}'
    sky='#79d7ff'
    pale='#e1f2ff'
    soft='#a1c6ef'
    line='#265080'
    colors=['#398bff','#83e0ff','#5363e9','#10b8f4','#a6bfff','#2360b6']
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="856" viewBox="0 0 1000 856" font-family="DejaVu Sans,Arial,sans-serif">',
       '<defs><linearGradient id="panel" x2="1" y2="1"><stop stop-color="#102947"/><stop offset="1" stop-color="#071327"/></linearGradient><linearGradient id="ice" x2="0" y2="1"><stop stop-color="#84ebff"/><stop offset="1" stop-color="#336aff"/></linearGradient></defs>']
    def box(x,y,w,h,c,r=0,stroke='none'):
        s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}" stroke="{stroke}"/>')
    def txt(x,y,t,size=17,c=pale,anchor='start',weight=400):
        s.append(f'<text x="{x}" y="{y}" fill="{c}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(t))}</text>')
    def center(x,y,t,size,c=pale):
        txt(x,y,t,size,c,'middle',700)
    for panel in [(1,1,491,250),(508,1,491,250),(1,267,998,248),(1,531,998,324)]:
        box(*panel,'url(#panel)',18,line)
    txt(26,43,'Vinit Tala’s GitHub Stats',24,sky,'start',700)
    for i,(key,n) in enumerate(zip(['Public repositories','Stars earned','Commits','Pull requests','Issues opened'],totals)):
        txt(26,85+i*33,key,17,soft)
        txt(288,85+i*33,f'{n:,}',18,pale,'end',700)
    active=sum(bool(n) for n in days[-364:])
    s.append(f'<circle cx="391" cy="142" r="61" fill="none" stroke="{line}" stroke-width="9"/><circle cx="391" cy="142" r="61" fill="none" stroke="url(#ice)" stroke-width="9" stroke-dasharray="{383.27*active/364} 384" transform="rotate(-90 391 142)"/>')
    center(391,142,active,32)
    center(391,163,'days / 52w',13,sky)
    txt(532,43,'Most Used Languages',24,sky,'start',700)
    items=langs.most_common()
    if len(items)>6: items=items[:5]+[('Other',sum(n for _,n in items[5:]))]
    x=532
    if not items: txt(532,131,'No public language data yet',17,soft)
    for i,(name,n) in enumerate(items):
        f=n/sum(langs.values())
        box(x,68,442*f,14,colors[i])
        x+=442*f
        left=532+i%2*230
        y=128+i//2*42
        box(left,y-12,12,12,colors[i],6)
        txt(left+20,y,name if len(name)<=13 else name[:12]+'…',15)
        txt(left+212,y,f'{100*f:.2f}%',15,soft,'end')
    for x in [330,670]: box(x,303,1,174,line)
    for x,num,key,detail in [(166,sum(days),'Total Contributions','Since Jan 2024'),(834,best,'Longest Streak',span(peak,best))]:
        center(x,370,f'{num:,}',48,sky)
        center(x,414,key,21)
        txt(x,457,detail,16,soft,'middle')
    s.append('<path d="M481 301 a56 56 0 1 0 38 0" fill="none" stroke="url(#ice)" stroke-width="7" stroke-linecap="round"/><path fill="#77dfff" d="M500 280 C504 294 486 296 492 307 Q500 317 509 306 Q516 297 506 290 Q508 297 503 298 Q507 289 500 280"/>')
    center(500,369,run,43)
    center(500,442,'Current Streak',21,sky)
    txt(500,476,span(finish,run),16,soft,'middle')
    txt(26,573,'Contribution Activity',19,sky,'start',700)
    txt(26,610,f'{sum(days[-364:]):,} contributions',18)
    txt(26,641,'Last 52 weeks',16,soft)
    for i,n in enumerate(days[-364:]):
        box(273+i//7*13.5,557+i%7*13.5,11,11,['#1b3556','#2054a0','#287ef0','#32b8ff','#9cecff'][min(4,n.bit_length())],2)
    box(26,677,946,1,line)
    txt(26,723,'Weekly Commits',21,sky,'start',700)
    txt(26,759,f'{sum(weeks):,} commits',18)
    txt(26,790,'Last 12 weeks',16,soft)
    for i,n in enumerate(weeks):
        h=84*n/max(1,max(weeks))
        x=274+59*i
        box(x,809-h,46,max(2,h),'url(#ice)' if n else line,3)
        center(x+23,800-h,n,14)
    txt(274,837,'12 weeks ago',14,soft)
    txt(970,837,'Today',14,soft,'end')
    return '\n'.join(s+['</svg>']),run,best

def main():
    today=datetime.now(timezone.utc).date()
    totals,langs,days,weeks=collect(today)
    svg,run,best=render(today,totals,langs,days,weeks)
    path=Path('README.md')
    start,end='<!-- stats:start -->','<!-- stats:end -->'
    before,rest=path.read_text().split(start)
    _,after=rest.split(end)
    block=f"""
![Vinit Tala’s GitHub stats · {totals[0]} public repos · {totals[1]} stars · {sum(days)} contributions · {run} day current streak · {best} day longest streak](./activity.svg)

<sub>Updated {today} UTC · Activity since January 2024 · Languages by code bytes in my public, non-fork repositories.</sub>
"""
    Path('activity.svg').write_text(svg)
    path.write_text(before.replace('📊 GitHub Analytics','📊 GitHub Stats')+start+block+end+after)

if __name__=='__main__':
    main()
