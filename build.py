"""Deterministic fictional UAT histories. Run with Python 3 and numpy."""
import json
import numpy as np

N=500_000
SEED=421
SCENARIOS=['Initial QA','Retest & review','Regression found']
POLICIES=['Strict','Documented waivers']
COHORTS=['All','Payments','Settlements','Reporting']
TESTS=['Balance parity','Repeat submission','Export contract','Reviewer access']
STATES=['Passed','Failed','Waived','Reopened']

def mix(x,k):
    return ((x*2654435761+(k+SEED)*2246822519) ^ (x*1597334677+(k+SEED)*3266489917)) % 1000

def history(ids, t):
    x=ids*4+t
    fail=mix(x,2)<145+t*35+(ids%3)*25
    fixes=mix(x,3)<660
    waives=mix(x,4)<500
    doc=mix(x,5)<740
    reopens=mix(x,6)<65+t*10
    s0=fail.astype('int8')
    s1=np.where(~fail|fixes,0,np.where(waives,2,1))
    s2=np.where((s1==0)&reopens,3,s1)
    return [s0,s1,s2],doc

def build(n=N):
    ids=np.arange(n,dtype='int64')
    histories=[history(ids,t) for t in range(4)]
    results=[]; examples=[]; event_counts={}
    for s,name in enumerate(SCENARIOS):
        states=np.vstack([v[s] for v,_ in histories])
        docs=np.vstack([doc for _,doc in histories])
        fail=((states==1)|(states==3)).any(axis=0)
        waived=(states==2).any(axis=0)
        bad=((states==2)&~docs).any(axis=0)
        event_counts[name]={STATES[k]:int(np.count_nonzero(states==k)) for k in range(4)}
        for p,policy in enumerate(POLICIES):
            blocked=fail|(waived if p==0 else bad)
            for c,cohort in enumerate(COHORTS):
                mask=np.ones(n,dtype=bool) if c==0 else ids%3==c-1
                total=int(mask.sum());held=int((mask&blocked).sum())
                results.append(dict(scenario=name,policy=policy,cohort=cohort,releases=total,eligible=total-held,held=held,open_failures=int((mask&fail).sum()),unapproved_waivers=int((mask&(waived if p==0 else bad)).sum())))
        for rid in np.unique(np.r_[np.flatnonzero(waived)[:2],np.flatnonzero(fail)[:2],np.flatnonzero(~fail&~waived)[:2]]):
            examples.append(dict(scenario=name,release=f'R-{rid+1:06d}',cohort=COHORTS[1+int(rid)%3],tests=[dict(id=f'T-{t+1:02d}',test=TESTS[t],state=STATES[states[t,rid]],waiver_documented=bool(states[t,rid]==2 and docs[t,rid])) for t in range(4)]))
    return dict(event_count=sum(sum(v.values()) for v in event_counts.values()),release_count=n,seed=SEED,scenarios=SCENARIOS,policies=POLICIES,cohorts=COHORTS,results=results,examples=examples,event_counts=event_counts)

def records(start,stop):
    """Yield event_id, release_id, cohort, snapshot, test_id, state, waiver_documented."""
    for ids in np.array_split(np.arange(start,stop,dtype='int64'),max(1,(stop-start+24_999)//25_000)):
        hs=[history(ids,t) for t in range(4)]
        for i,r in enumerate(ids):
            for s in range(3):
                for t,(st,doc) in enumerate(hs):
                    state=int(st[s][i])
                    yield int(r)*12+s*4+t+1,int(r)+1,COHORTS[int(r)%3+1],SCENARIOS[s],t+1,STATES[state],bool(state==2 and doc[i])

if __name__=='__main__':
    import argparse,csv
    from pathlib import Path
    p=argparse.ArgumentParser();p.add_argument('--csv',type=Path);a=p.parse_args()
    Path('decisions.json').write_text(json.dumps(build(),separators=(',',':'))+'\n')
    if a.csv:
        with a.csv.open('w',newline='') as f:
            w=csv.writer(f);w.writerow(['event_id','release_id','cohort','snapshot','test_id','state','waiver_documented']);w.writerows(records(0,N))
