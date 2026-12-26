import duckdb, numpy as np, pandas as pd
from scipy import stats
c=duckdb.connect(); c.execute(open('sql/01_clean.sql').read())
q=lambda s:c.execute(s).df()
# answer table
out=["# Answer table"]
for block in open('sql/02_questions.sql').read().split('-- Q')[1:]:
    n,sql=block.split('\n',1); r=q(sql); print('Q'+n); print(r.to_string(index=False))
    out.append(f"\n## Q{n}\n\n```\n{r.to_string(index=False)}\n```\n```sql\n{sql.strip()}\n```")
open('docs/ANSWERS.md','w').write('\n'.join(out))
assert q('select count(*) n from typed where city is null').n[0]==0, 'unmapped city'
o=q('select * from orders'); sn=q('select * from store_nights')
o['store_cost']=0.0; m=o.since_launch&o.is_night
o.loc[m,'store_cost']=2300.0/o[m].groupby(['store_id','d']).order_id.transform('size')
assert abs(o.store_cost.sum()-sn.cost.sum())<1
o.to_parquet('data/orders.parquet',compression='zstd'); sn.to_parquet('data/store_nights.parquet')
print('--- QUALITY')
print(q("""select (select count(*) from raw) raw,(select count(*) from dedup) dedup,(select count(*) from notest) notest,
(select count(*) from notest where status='CANCELLED') cancelled,(select count(*) from notest where status='REFUNDED') refunds,
(select count(*) from orders) delivered,(select count(*) from dedup where is_test) tests,
(select count(*) from raw where city not in ('Mumbai','Bengaluru','Gurugram','Hyderabad')) city_fixed,
(select count(*) from refunds r anti join orders o using(order_id)) orphan_refunds""").T)
print(q("""select count(*) mismatched from (select order_id from typed group by 1 having count(*)>1 and
(count(distinct ts_ist)>1 or count(distinct gmv)>1 or count(distinct status)>1 or count(distinct city)>1))"""))
print(q("select min(ts_ist),max(ts_ist) from orders"))
s=o[o.since_launch].copy()
night_n=s[s.is_night].groupby(['store_id','d']).size()
print('empty store nights',len(sn)-sum((r.store_id,r.d) in night_n.index for r in sn.itertuples()),'of',len(sn),'night orders at non-night stores',(~s[s.is_night].store_id.isin(sn.store_id)).sum())
s['cm']=s.net_rev-s.rider-s.packaging
band=lambda h:np.select([h<4,h<6,h<22],['00-04 night','04-06','06-22'],'22-24'); s['band']=band(s.hr)
t=s.groupby(['city','band']).agg(orders=('cm','size'),cm=('cm','sum'),refund=('refund','sum'))
store=sn.groupby('city').cost.sum()
for city,v in store.items(): t.loc[(city,'00-04 night'),'cm']-=v
t['cm_per_order']=t.cm/t.orders; t['after_refunds']=(t.cm-t.refund)/t.orders
t[['orders','cm_per_order','after_refunds']].round(2).to_csv('docs/unit_economics.csv'); print(t.round(2))
g=t.groupby(level=1)[['orders','cm','refund']].sum(); g['per']=g.cm/g.orders; g['after_ref']=(g.cm-g.refund)/g.orders; print(g.round(2))
x=s[s.is_night]; print('night before store cost',x.cm.mean(),'fee',x.delivery_fee.mean(),'store/order',sn.cost.sum()/len(x))
print(x.groupby('grp')[['delivery_fee','discount','gmv','cm']].mean()); print(x.promo_code.fillna('none').groupby(x.grp).value_counts())
print('pre night orders',(o[~o.since_launch].is_night).sum())
# ---- experiment
u=pd.read_csv('raw/experiment_assignment.csv').merge(pd.read_csv('raw/customers.csv'),on='customer_id').set_index('customer_id')
pre=o[~o.since_launch].groupby('customer_id'); u['pre_orders']=pre.size(); u['pre_gmv']=pre.gmv.sum()
ng=x.groupby('customer_id'); u['night_orders']=ng.size(); u['night_cm']=ng.cm.sum()
a=s.groupby('customer_id'); u['all_orders']=a.size(); u['all_cm']=a.cm.sum()
u=u.fillna({k:0 for k in ['pre_orders','pre_gmv','night_orders','night_cm','all_orders','all_cm']})
u['converted']=(u.night_orders>0).astype(float)
T=u[u.experiment_group=='free_delivery'];C=u[u.experiment_group=='control']
rows=[]
def test(name,a,b,kind):
    d=a.mean()-b.mean(); se=np.sqrt(a.var()/len(a)+b.var()/len(b))
    rows.append(dict(check=kind,metric=name,free=a.mean(),control=b.mean(),diff=d,ci_low=d-1.96*se,ci_high=d+1.96*se,lift_pct=100*d/b.mean(),p=stats.ttest_ind(a,b,equal_var=False).pvalue))
for m in ['pre_orders','pre_gmv']: test(m,T[m],C[m],'balance')
for m,l in [('converted','night conversion'),('night_orders','night orders per user'),('night_cm','night CM per user, before store cost'),('all_orders','all orders per user'),('all_cm','all CM per user, before store cost')]: test(l,T[m],C[m],'effect')
for m,l in [('gmv','night AOV'),('cm','night CM per order, before store cost')]: test(l,x[x.grp=='free_delivery'][m],x[x.grp=='control'][m],'effect (order level)')
pd.DataFrame(rows).to_csv('docs/experiment.csv',index=False); print(pd.DataFrame(rows).round(4).to_string())
print('SRM p',stats.chisquare([len(T),len(C)]).pvalue,'city p',stats.chi2_contingency(pd.crosstab(u.city,u.experiment_group)).pvalue)
w=[]
for wk in range(9,17):
    k=x[x.week==wk].groupby('customer_id').size(); a_=k.reindex(T.index,fill_value=0); b_=k.reindex(C.index,fill_value=0)
    d=a_.mean()-b_.mean();se=np.sqrt(a_.var()/len(a_)+b_.var()/len(b_))
    w.append(dict(week=wk,free=a_.mean(),control=b_.mean(),lift_pct=100*d/b_.mean(),ci_low_pct=100*(d-1.96*se)/b_.mean(),ci_high_pct=100*(d+1.96*se)/b_.mean()))
w=pd.DataFrame(w);w.to_csv('docs/novelty_weekly.csv',index=False);print(w.round(3).to_string())
