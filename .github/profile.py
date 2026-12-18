"""Generate a public GitHub profile snapshot using the runner's gh CLI."""
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path
import subprocess

def gh(*args):
    return json.loads(subprocess.check_output(['gh','api',*args]))

def render(days, commits):
    run = best = 0
    for n in days if days[-1] else days[:-1]:
        run = run + 1 if n else 0
        best = max(best, run)
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 864 324" width="864" height="324" font-family="Arial,sans-serif">',
           '<rect width="864" height="324" rx="18" fill="#0d1729"/>']
    def label(x,y,s,color='#e2edff',size=16):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{s}</text>')
    def rect(x,y,w,h,c):
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="3" fill="{c}"/>')
    label(28,36,'DAILY CONTRIBUTIONS', '#63e6cb')
    label(28,69,f'{sum(days):,} in 364 days',size=23)
    label(28,101,'Less',size=13)
    colors=['#23334b','#165566','#138678','#27bda0','#83f5d6']
    for i,c in enumerate(colors):
        rect(67+i*17,90,13,13,c)
    label(157,101,'More',size=13)
    for i,n in enumerate(days):
        rect(239+i//7*11.5,27+i%7*11.5,9,9,colors[min(4,n.bit_length())])
    rect(28,132,808,1,'#32445e')
    label(28,173,'WEEKLY COMMITS','#b9a6ff')
    label(28,206,f'{sum(commits):,} in 12 weeks',size=22)
    label(28,244,'GitHub commit',size=15)
    label(28,264,'contributions',size=15)
    for i,n in enumerate(commits):
        h=99*n/max(1,max(commits))
        x=240+i*50
        rect(x,274-h,42,max(2,h),'#ae95ff' if n else '#33435d')
        label(x+4,265-h,n,size=14)
    label(240,304,'12 weeks ago','#adc0df',14)
    label(785,304,'Today','#adc0df',14)
    return run,best,'\n'.join(svg+['</svg>'])

def main():
    user='Vinit-tala-777'
    pages=gh('--paginate','--slurp',f'users/{user}/repos?type=owner&per_page=100')
    repos=[r for p in pages for r in p if not r['private']]
    today=datetime.now(timezone.utc).date()
    def date(i):
        return str(today-timedelta(days=i))
    def window(a,b):
        return f'contributionsCollection(from:"{date(a)}T00:00:00Z",to:"{date(b)}T23:59:59Z")'
    query='query { user(login:"'+user+'") { year: '+window(363,0)+' { contributionCalendar { weeks { contributionDays { date contributionCount } } } } '
    query+=' '.join(f'w{i}: '+window(i*7+6,i*7)+' { totalCommitContributions }' for i in range(12))+' } }'
    data=gh('graphql','-f','query='+query)['data']['user']
    counts={d['date']:d['contributionCount'] for w in data['year']['contributionCalendar']['weeks'] for d in w['contributionDays']}
    days=[counts[date(i)] for i in reversed(range(364))]
    commits=[data[f'w{i}']['totalCommitContributions'] for i in reversed(range(12))]
    current,best,svg=render(days,commits)
    stars=sum(r['stargazers_count'] for r in repos)
    block=f"""
| Public repos | Stars received | Current streak | Best in 52 weeks |
| :---: | :---: | :---: | :---: |
| **{len(repos)}** | **{stars}** | **{current} days** | **{best} days** |

![{sum(days)} contributions in 52 weeks and {sum(commits)} commit contributions in 12 weeks](./activity.svg)

<sub>Updated {today} UTC · Public repos include forks. Streaks count consecutive active days in the last 52 weeks, allowing today to finish.</sub>
"""
    path=Path('README.md')
    start,end='<!-- stats:start -->','<!-- stats:end -->'
    before,rest=path.read_text().split(start)
    _,after=rest.split(end)
    Path('activity.svg').write_text(svg)
    path.write_text(before+start+block+end+after)

if __name__=='__main__':
    main()
