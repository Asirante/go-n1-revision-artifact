"""Finite-population audit summaries with unresolved sampled units retained.

The sampling design is a census of 69 original positives and SRSWOR 60/355
original negatives. Exact intervals apply to the finite read-consensus frame,
not all Go projects or all 480 agreement labels. No independence of AI models
is assumed. No real-data summary is produced without a complete adjudication
ledger; executor suggestions are not such a ledger.
"""
import math,json,csv,argparse
from pathlib import Path
from fractions import Fraction

def pmf(N,K,n,x):
    if x<max(0,n-(N-K)) or x>min(K,n):return 0.0
    return math.comb(K,x)*math.comb(N-K,n-x)/math.comb(N,n)

def exact_count_interval(N,n,k,alpha=.05):
    assert 0<=k<=n<=N and 0<alpha<1
    accepted=[]
    for K in range(N+1):
        lo=max(0,n-(N-K));hi=min(K,n)
        left=sum(pmf(N,K,n,x) for x in range(lo,min(k,hi)+1))
        right=sum(pmf(N,K,n,x) for x in range(max(k,lo),hi+1))
        if left>=alpha/2-1e-14 and right>=alpha/2-1e-14:accepted.append(K)
    assert accepted
    return min(accepted),max(accepted)

def audit_interval(pos_error,pos_unresolved,neg_error,neg_unresolved):
    assert 0<=pos_error<=69 and 0<=pos_unresolved<=69-pos_error
    assert 0<=neg_error<=60 and 0<=neg_unresolved<=60-neg_error
    low_count=exact_count_interval(355,60,neg_error)[0]
    high_count=exact_count_interval(355,60,neg_error+neg_unresolved)[1]
    # Bounds on the sample HT point estimate, not deterministic population bounds.
    point_lower=(pos_error+355/60*neg_error)/424
    point_upper=(pos_error+pos_unresolved+355/60*(neg_error+neg_unresolved))/424
    return dict(original_positive_frame=69,original_negative_frame=355,negative_sample=60,
        unresolved_positive=pos_unresolved,unresolved_negative=neg_unresolved,
        weighted_point=point_lower if pos_unresolved+neg_unresolved==0 else None,
        weighted_sample_point_envelope=[point_lower,point_upper],
        finite_population_ci95_envelope=[(pos_error+low_count)/424,(pos_error+pos_unresolved+high_count)/424],
        negative_error_population_count_ci95_envelope=[low_count,high_count],
        interval_method='Union of exact equal-tailed hypergeometric intervals over all unresolved sample outcomes; census-positive unresolved count bounded, no missing-at-random assumption')

def selftest():
    for N in range(1,10):
        for k in range(N+1):assert exact_count_interval(N,N,k)==(k,k)
    N=8;n=4;coverages=[]
    for K in range(N+1):
        coverage=0
        for k in range(n+1):
            lo,hi=exact_count_interval(N,n,k)
            if lo<=K<=hi:coverage+=pmf(N,K,n,k)
        assert coverage>=.95-1e-12
        coverages.append(coverage)
    zero=audit_interval(0,0,0,0)
    assert zero['weighted_point']==0 and zero['finite_population_ci95_envelope'][1]>0
    all_unknown=audit_interval(0,69,0,60)
    assert all_unknown['weighted_point'] is None
    assert all_unknown['weighted_sample_point_envelope']==[0,1]
    assert all_unknown['finite_population_ci95_envelope']==[0,1]
    for k in range(5):
        for u in range(4):
            env=audit_interval(2,1,k,u)['finite_population_ci95_envelope']
            for uneg in range(u+1):
                for upos in range(2):
                    complete=audit_interval(2+upos,0,k+uneg,0)['finite_population_ci95_envelope']
                    assert env[0]<=complete[0]+1e-12 and env[1]>=complete[1]-1e-12
    return dict(census_intervals_exact=True,small_population_exact_coverage_min=min(coverages),
        zero_observed_error_has_nonzero_upper_limit=True,all_unresolved_interval=[0,1],
        unresolved_envelopes_contain_all_complete_outcomes=True,real_data_estimates_generated=False)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--self-test',action='store_true');args=parser.parse_args()
    if not args.self_test:raise SystemExit('Only self-test is enabled until final adjudications are explicitly integrated. No executor proposals are accepted as final labels.')
    result=selftest();p=Path(__file__).resolve().parent/'오류율_집계방법_자가검사.json'
    p.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))
