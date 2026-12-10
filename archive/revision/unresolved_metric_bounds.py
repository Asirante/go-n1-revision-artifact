"""Conditional point-estimate bounds for unresolved labels.

This is a computation utility, not an additional validation outcome. Fixed
labels, predictions and sampling weights remain fixed. For the listed unresolved
units, each admissible category is enumerated implicitly by fractional
optimization. These bounds are not sampling confidence intervals.
"""
from itertools import product
from pathlib import Path
import argparse, json, random, math

def ratio_bounds(base_x, base_y, options):
    """options: list of lists of (category, numerator, denominator)."""
    if not (math.isfinite(base_x) and math.isfinite(base_y) and base_y > 0):
        raise ValueError("A strictly positive fixed denominator is required.")
    points=[base_x/base_y]
    for choices in options:
        if not choices:
            raise ValueError("Each unresolved unit needs admissible categories.")
        for name,a,b in choices:
            if not(math.isfinite(a) and math.isfinite(b)) or b<0 or (b==0 and a!=0):
                raise ValueError("Invalid contribution.")
            if b>0: points.append(a/b)
    lo0,hi0=min(points),max(points)
    answer={}
    for extremum in ['minimum','maximum']:
        select=min if extremum=='minimum' else max
        lo,hi=lo0,hi0
        for _ in range(80):
            t=(lo+hi)/2
            val=base_x-t*base_y+sum(select(a-t*b for _,a,b in choices) for choices in options)
            if val>=0:lo=t
            else:hi=t
        t=(lo+hi)/2
        selected=[select(choices,key=lambda z:z[1]-t*z[2]) for choices in options]
        X=base_x+sum(z[1] for z in selected);Y=base_y+sum(z[2] for z in selected)
        estimate=X/Y
        if abs(estimate-t)>1e-9:
            raise ArithmeticError("Bound witness disagrees with optimized ratio.")
        answer[extremum]=dict(estimate=estimate,numerator=X,denominator=Y,
            witness_categories=[z[0] for z in selected])
    return answer

def contributions(metric,prediction,weight,comparator=0):
    if prediction not in (0,1) or comparator not in (0,1) or weight<0:
        raise ValueError("Invalid prediction/weight.")
    if metric=='precision':
        return [('POS',weight*prediction,weight*prediction),
                ('NEG',0,weight*prediction),('WRITE',0,0)]
    if metric=='recall':
        return [('POS',weight*prediction,weight),('NEG',0,0),('WRITE',0,0)]
    if metric=='recall_difference':
        return [('POS',weight*(prediction-comparator),weight),
                ('NEG',0,0),('WRITE',0,0)]
    raise ValueError(metric)

def self_test():
    rng=random.Random(20261210);checked=0;max_error=0
    for metric in ['precision','recall','recall_difference']:
        for _ in range(20):
            base_y=rng.uniform(.1,10)
            base_x=base_y*rng.uniform(-1 if metric=='recall_difference' else 0,1)
            options=[contributions(metric,rng.randrange(2),rng.choice([1,101/30,2.5]),
                      rng.randrange(2)) for _ in range(rng.randrange(1,7))]
            actual=ratio_bounds(base_x,base_y,options)
            exact=[(base_x+sum(z[1] for z in comb))/(base_y+sum(z[2] for z in comb))
                   for comb in product(*options)]
            err=max(abs(actual['minimum']['estimate']-min(exact)),
                    abs(actual['maximum']['estimate']-max(exact)))
            max_error=max(max_error,err);assert err<1e-10
            checked+=1
    assert ratio_bounds(2,5,[])['minimum']['estimate']==.4
    try:ratio_bounds(0,0,[])
    except ValueError:pass
    else:raise AssertionError("Zero fixed denominator should be rejected.")
    return dict(synthetic_cases=checked,maximum_error_against_exhaustive_search=max_error,
       original_labels_read=False,real_study_estimates_computed=False,
       scope="Conditional weighted point-estimate bounds, not confidence intervals or universal error bounds.")

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--self-test',action='store_true')
    args=parser.parse_args()
    if not args.self_test:parser.error("Use --self-test; real data integration requires final adjudication.")
    result=self_test()
    Path(__file__).with_name('미확정_지표범위_자가검사.json').write_text(
        json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False))
