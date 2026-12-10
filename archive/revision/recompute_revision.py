"""Two-phase ratio inference, conditional on existing adjudication rules/labels.
No model calls, relabelling or application execution. Python standard library + numpy.
"""
from pathlib import Path
from collections import defaultdict,Counter
from itertools import combinations
import csv,json,hashlib,math,statistics
import numpy as np
BASE=Path(__file__).resolve().parent
DATA=BASE.parent/'data'; OUT=BASE.parent
POS='가능성 높음';NEG='아님';WRITE='반복 쓰기'
TOOLS=['analyzer','analyzer_s1','depth0','ext_n1detect','ext_goone','ext_goperf','ext_qcontroller']

def variance_components(a,b,selected,N,n,L,m):
    # a: known component of each of n phase-1 loops; b: sampled low-stratum component.
    # Missing b entries are NOT treated as known zeros: HT expansion uses selected only.
    w=L/m if L else 1
    tb=w*sum(b[i] for i in selected)
    total=sum(a)+tb
    v2=L*L*(1-m/L)*statistics.variance([b[i] for i in selected])/m if L and m>1 else 0.0
    sumsq=sum(x*x for x in a)+w*sum(2*a[i]*b[i]+b[i]*b[i] for i in selected)
    s1sq=(sumsq-(total*total-v2)/n)/(n-1)
    v1=n*(1-n/N)*s1sq
    return total,v1,v2

def logit_interval(p,se,allow_boundary_point=False):
    if not 0<p<1:return [p,p] if allow_boundary_point and se==0 else [None,None]
    l=math.log(p/(1-p));d=1.959963984540054*se/(p*(1-p))
    inv=lambda x:1/(1+math.exp(-x)) if x>=0 else math.exp(x)/(1+math.exp(x))
    if allow_boundary_point:inv=lambda x:1/(1+math.exp(-x))
    return [inv(l-d),inv(l+d)]

def toy_test():
    # Enumerate ALL first- and second-phase samples. Fixed totals, not fitted ratios.
    N=8;n=6;m=2
    aa=np.array([1.,-2.,3.,0.,2.,-1.,4.,1.]);bb=np.array([2.,1.,-3.,4.,0.,0.,0.,0.]);low={0,1,2,3}
    truth=sum(aa+bb);mom1=mom2=ev=0.;count=0
    for first in combinations(range(N),n):
        lowidx=[j for j,i in enumerate(first) if i in low];L=len(lowidx)
        for second in combinations(lowidx,m):
            prob=1/math.comb(N,n)/math.comb(L,m)
            a=aa[list(first)];b=bb[list(first)]
            t,v1,v2=variance_components(a,b,second,N,n,L,m);est=N/n*t
            mom1+=prob*est;mom2+=prob*(est-truth)**2;ev+=prob*(N/n)**2*(v1+v2);count+=1
    assert abs(mom1-truth)<1e-10
    assert abs(mom2-ev)<1e-10,(mom2,ev)
    # Census at both phases has zero variance.
    t,v1,v2=variance_components(aa,bb,list(low),N,N,len(low),len(low));assert abs(t-truth)<1e-10 and v1==0 and v2==0
    return {'enumerated_sample_paths':count,'truth_total':float(truth),'mean_estimate':mom1,'actual_variance':mom2,'mean_estimated_variance':ev,'census_variance_zero':True}

def main(validate_original=True):
    rows=list(csv.DictReader((DATA/'final_truth.csv').open(encoding='utf-8-sig')))
    cases=list(csv.DictReader((DATA/'cases.csv').open(encoding='utf-8-sig')))
    meta=json.loads((DATA/'sample_meta.json').read_text(encoding='utf-8'))
    p2=json.loads((DATA/'disputed_sample.json').read_text(encoding='utf-8'))
    dev=list(csv.DictReader((DATA/'reviewed_v3.csv').open(encoding='utf-8-sig')))
    scores=json.loads((DATA/'scores_original.json').read_text(encoding='utf-8'))
    N=meta['B']['population'];n=meta['B']['n'];L=p2['population_size'];m=p2['expanded']['n']
    ids=[r['case_id'] for r in cases if r['in_B']=='1'];idx={c:i for i,c in enumerate(ids)}
    assert len(ids)==n==300 and len(set(ids))==n and (N,L,m)==(4394,101,30)
    lowcases=set(p2['population']);selectedids=set(p2['expanded']['chosen']);selected=[idx[c] for c in sorted(selectedids)]
    ai=['ai_gem3-8flash','ai_gpt5-6luna','ai_opus5-5medium']
    def islow(r):
        agreed=len({r[k] for k in ai})==1 and r[ai[0]] not in ('','보류')
        return r['auto_x']!='1' and not agreed and not r['a_stratum'] and r['in_B']=='1' and not any(r[k]==POS for k in ai)
    br=[r for r in rows if r['in_B']=='1'];lows=[r for r in br if islow(r)]
    assert len(lows)==242 and {r['case_id'] for r in lows}==lowcases
    assert sum(r['case_id'] in selectedids for r in lows)==64
    for r in br:
        expected=(L/m if r['case_id'] in selectedids else 0) if islow(r) else 1
        assert abs(float(r['weight'])-expected)<1e-10
    # Domain exclusions retain original sampling frame/fpc and zero contributions.
    def key(r,d=False):return (r['repo'].lower(),r['file'],int(r['loop_line']),int(r['line' if d else 'call_line']))
    dk={key(r,True) for r in dev};dl={k[:3] for k in dk}
    def allowed(r,domain):return domain=='all' or (key(r) not in dk if domain=='exclude_same_call' else key(r)[:3] not in dl)
    observed=[r for r in br if not islow(r) or r['case_id'] in selectedids]
    # Independent matrix calculation using phase-1 and conditional phase-2 joint inclusion probabilities.
    ii=np.array([idx[r['case_id']] for r in observed]);low=np.array([islow(r) for r in observed]);same=ii[:,None]==ii[None,:]
    p=m/L;pi=np.where(low,p,1.);joint=np.ones((len(observed),len(observed)))
    both=low[:,None]&low[None,:];one=low[:,None]^low[None,:]
    joint[one]=p;joint[both]=m*(m-1)/(L*(L-1));joint[both&same]=p
    c1=np.where(same,1-n/N,-(1-n/N)/(n-1))/joint
    c2=(1-pi[:,None]*pi[None,:]/joint)/(pi[:,None]*pi[None,:])
    assert np.allclose(c1,c1.T) and np.allclose(c2,c2.T)
    results=[];maxerr=0.
    for domain in ['all','exclude_same_call','exclude_same_loop']:
      for scenario in ['main','pending_negative','pending_positive','write_negative']:
       def label(r):
        if r['how'].startswith(('동적 미확정','재심 미확정')):
         return POS if scenario=='pending_positive' else NEG if scenario=='pending_negative' else ''
        if r['final']==WRITE and scenario=='write_negative':return NEG
        return r['final']
       for metric in ['recall','precision','recall_difference']:
        for tool in TOOLS:
         if metric=='recall_difference' and not tool.startswith('ext_'):continue
         def terms(r):
          if not allowed(r,domain):return 0.,0.
          lab=label(r);pos=lab==POS
          if metric=='recall':return float(pos and r[tool]=='1'),float(pos)
          if metric=='precision':return float(pos and r[tool]=='1'),float(lab in (POS,NEG) and r[tool]=='1')
          return float(pos)*(int(r['analyzer'])-int(r[tool])),float(pos)
         ax=np.zeros(n);ay=np.zeros(n);bx=np.zeros(n);by=np.zeros(n)
         for r in observed:
          x,y=terms(r);j=idx[r['case_id']]
          if islow(r):bx[j]+=x;by[j]+=y
          else:ax[j]+=x;ay[j]+=y
         X=sum(ax)+(L/m)*sum(bx[j] for j in selected);Y=sum(ay)+(L/m)*sum(by[j] for j in selected)
         if not Y:
          results.append({'domain':domain,'scenario':scenario,'metric':metric,'tool':tool,'numerator_B_scale':X,'denominator_B_scale':Y,'estimate':None,'se':None,'ci95_low':None,'ci95_high':None,'variance_phase1':None,'variance_phase2':None,'interval':'undefined_zero_denominator'})
          continue
         ratio=X/Y;za=ax-ratio*ay;zb=bx-ratio*by
         tz,v1,v2=variance_components(za,zb,selected,N,n,L,m)
         assert abs(tz)<1e-9
         vec=np.array([terms(r)[0]-ratio*terms(r)[1] for r in observed]);mv1=float(vec@c1@vec);mv2=float(vec@c2@vec)
         err=max(abs(v1-mv1),abs(v2-mv2));maxerr=max(maxerr,err);assert err<1e-8,(metric,tool,domain,scenario,err)
         assert v1+v2>=-1e-10
         se=math.sqrt(max(0.,v1+v2))/Y
         ci=[ratio-1.959963984540054*se,ratio+1.959963984540054*se] if metric=='recall_difference' else logit_interval(ratio,se,allow_boundary_point=validate_original)
         if validate_original and domain=='all' and scenario=='main' and metric in ('recall','precision'):
          old=scores['recall']['tools'][tool]['recall_weighted'] if metric=='recall' else scores['tool_precision_on_B'][tool]['weighted']
          assert round(ratio,4)==old
         results.append({'domain':domain,'scenario':scenario,'metric':metric,'tool':tool,'numerator_B_scale':X,'denominator_B_scale':Y,'estimate':ratio,'se':se,'ci95_low':ci[0],'ci95_high':ci[1],'variance_phase1':v1/Y**2,'variance_phase2':v2/Y**2,'interval':'linearized_normal' if metric=='recall_difference' else 'linearized_logit'})
    # A: stratified ratio, conditional on realized round-robin allocation.
    ar=[r for r in rows if r['a_stratum']=='likely'];sizes=meta['A']['strata_sizes']['likely'];allocation=Counter(r['repo'] for r in ar)
    aresults=[]
    for scenario in ['main','pending_negative','pending_positive','write_negative']:
      def av(r):
       lab=r['final']
       if r['how'].startswith(('동적 미확정','재심 미확정')):lab=POS if scenario=='pending_positive' else NEG if scenario=='pending_negative' else ''
       if lab==WRITE and scenario=='write_negative':lab=NEG
       return float(lab==POS),float(lab in (POS,NEG))
      X=sum(sizes[r['repo']]/allocation[r['repo']]*av(r)[0] for r in ar);Y=sum(sizes[r['repo']]/allocation[r['repo']]*av(r)[1] for r in ar)
      if not Y:
       aresults.append({'scenario':scenario,'estimate':None,'se':None,'ci95_low':None,'ci95_high':None,'numerator':X,'denominator':Y,'strata':[]})
       continue
      ratio=X/Y
      var=0.;strata=[]
      for repo,nh in allocation.items():
       Nh=sizes[repo];vals=[av(r)[0]-ratio*av(r)[1] for r in ar if r['repo']==repo]
       assert nh>1
       v=Nh*Nh*(1-nh/Nh)*statistics.variance(vals)/nh;var+=v
       strata.append({'repo':repo,'N':Nh,'n':nh,'variance_contribution_total_scale':v})
      se=math.sqrt(var)/Y;ci=logit_interval(ratio,se,allow_boundary_point=validate_original)
      if validate_original and scenario=='main':assert round(ratio,4)==scores['precision']['weighted']
      aresults.append({'scenario':scenario,'estimate':ratio,'se':se,'ci95_low':ci[0],'ci95_high':ci[1],'numerator':X,'denominator':Y,'strata':strata})
    with (OUT/'S7_B_표집반영_지표.csv').open('w',encoding='utf-8-sig',newline='') as f:
      w=csv.DictWriter(f,fieldnames=list(results[0]));w.writeheader();w.writerows(results)
    with (OUT/'S7_A_층화_정밀도.csv').open('w',encoding='utf-8-sig',newline='') as f:
      rs=[{k:v for k,v in r.items() if k!='strata'} for r in aresults];w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
    checks={'enumeration_test':toy_test(),'matrix_formula_max_error':maxerr,'B_population_loops':N,'B_sample_loops':n,'phase2_population_loops':L,'phase2_sample_loops':m,'B_low_units':len(lows),'A_stratum_details':aresults[0]['strata'],'original_weighted_points_reproduced':validate_original,'source_hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(DATA.iterdir()) if p.is_file()}}
    checks['output_hashes']={name:hashlib.sha256((OUT/name).read_bytes()).hexdigest() for name in ['S7_A_층화_정밀도.csv','S7_B_표집반영_지표.csv']}
    (OUT/'S7_통계검증.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'main_B':[r for r in results if r['domain']=='all' and r['scenario']=='main'],'main_A':{k:v for k,v in aresults[0].items() if k!='strata'},'verification':{k:v for k,v in checks.items() if k not in ('source_hashes','A_stratum_details')}},ensure_ascii=False,indent=2))
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description='Same preserved two-phase estimator, explicit input/output directories.')
    parser.add_argument('--data',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--revised-data',action='store_true',help='Do not assert equality to original paper point estimates; all design/matrix checks remain.')
    args=parser.parse_args();DATA=args.data.resolve();OUT=args.out.resolve()
    OUT.mkdir(parents=True,exist_ok=True)
    main(validate_original=not args.revised_data)
