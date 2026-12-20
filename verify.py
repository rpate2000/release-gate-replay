"""Scalar independent oracle; verifies aggregates, full-size unique fact grain."""
import json
from collections import Counter
from build import records
j=json.load(open('decisions.json'))
aggregates=Counter(); events=Counter()
def draw(x,k):
    offset=k+421
    a=x*2654435761+offset*2246822519
    b=x*1597334677+offset*3266489917
    return (a^b)%1000

for r in range(500000):
    cs=('All',j['cohorts'][1+r%3])
    snapshots=[[],[],[]]
    for t in range(4):
        x=4*r+t
        s='Failed' if draw(x,2)<145+35*t+25*(r%3) else 'Passed'
        snapshots[0].append((s,False))
        if s=='Failed':
            if draw(x,3)<660:s='Passed'
            elif draw(x,4)<500:s='Waived'
        doc=s=='Waived' and draw(x,5)<740
        snapshots[1].append((s,doc))
        if s=='Passed' and draw(x,6)<65+10*t:s='Reopened'
        snapshots[2].append((s,doc))
    for name,tests in zip(j['scenarios'],snapshots):
        events.update((name,s) for s,_ in tests)
        failed=any(s in ('Reopened','Failed') for s,_ in tests)
        for p in j['policies']:
            waiver=any(s=='Waived' and (p=='Strict' or not d) for s,d in tests)
            for c in cs:
                for k,v in [('releases',1),('eligible',not(failed or waiver)),('held',failed or waiver),('open_failures',failed),('unapproved_waivers',waiver)]:
                    aggregates[name,p,c,k]+=v
for row in j['results']:
    for key in ['releases','eligible','held','open_failures','unapproved_waivers']:
        assert row[key]==aggregates[row['scenario'],row['policy'],row['cohort'],key],(row,key)
for name,counts in j['event_counts'].items():
    for state,n in counts.items():assert events[name,state]==n
assert sum(events.values())==j['event_count']==6_000_000
for i,(eid,rid,_,snapshot,test,_,_) in enumerate(records(0,500000),start=1):
    assert eid==i
    assert eid==12*(rid-1)+4*j['scenarios'].index(snapshot)+test
assert i==6_000_000
print('PASS: 120 aggregate metrics; all state partitions and 6,000,000 ordered unique event IDs.')
