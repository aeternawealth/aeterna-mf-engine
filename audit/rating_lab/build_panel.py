"""Monthly panel, 2011-01 to 2026-11, active equity funds, Regular plans, closed funds included. Every feature uses data up to that month-end only."""
import numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
nav=pd.read_csv("nav_me.csv.gz",index_col=0,parse_dates=True); tri=pd.read_csv("tri_me.csv.gz",index_col=0,parse_dates=True)
for d in (nav,tri): d.index=d.index.to_period("M")
nav=nav[~nav.index.duplicated(keep="last")]; tri=tri[~tri.index.duplicated(keep="last")]
F=pd.read_csv("funds.csv"); F=F[F.plan_type=="Regular"].set_index("code")
idx=tri.index; nav=nav.reindex(idx)
N5=tri["NIFTY 500"]; r=lambda s:s.pct_change(fill_method=None)
fac=pd.DataFrame({"small":r(tri["NIFTY SMALLCAP 250"])-r(N5),"mid":r(tri["NIFTY MIDCAP 150"])-r(N5),"val":r(tri["NIFTY500 VALUE 50"])-r(N5),
  "mom":r(tri["NIFTY500 MOMENTUM 50"])-r(N5),"qual":r(tri["NIFTY500 QUALITY 50"])-r(N5),"lowvol":r(tri["NIFTY500 LOW VOLATILITY 50"])-r(N5)})
rows=[]
for code,f in F.iterrows():
    c=str(code)
    if c not in nav or f.benchmark not in tri: continue
    p=nav[c]; b=tri[f.benchmark]; fr,br=r(p),r(b); ex=fr-br
    ok=p.first_valid_index(); last=p.last_valid_index()
    if ok is None: continue
    age0=idx.get_loc(ok)
    R=p/b
    for i in range(max(36,age0+12),idx.get_loc(last)+1):
        if idx[i]<pd.Period("2011-01"): continue
        d={"month":str(idx[i]),"code":code,"age_m":i-age0}
        for k in (1,3,6,12):
            if i-k>=age0: d[f"mom_{k}m"]=R.iloc[i]/R.iloc[i-k]-1
        if i-12>=age0: d["mom_12_1"]=R.iloc[i-1]/R.iloc[i-12]-1
        n=min(36,i-age0); w=slice(i-n+1,i+1); a,q=fr.iloc[w].values,br.iloc[w].values; e=a-q
        if np.isnan(e).any() or n<12: continue
        d["n_used"]=n
        up,dn=q>0,q<0
        if up.sum()>3: d["up_cap"]=a[up].mean()/q[up].mean()
        if dn.sum()>3: d["down_cap"]=a[dn].mean()/q[dn].mean()
        d["cap_ratio"]=d.get("up_cap",np.nan)/d.get("down_cap",np.nan) if d.get("down_cap") else np.nan
        d["vol"]=a.std()*12**.5; d["te"]=e.std()*12**.5; d["ir"]=e.mean()/e.std()*12**.5 if e.std()>0 else np.nan
        d["sharpe"]=(a.mean()-.005)/a.std()*12**.5; ds=np.minimum(a-.005,0); d["sortino"]=(a.mean()-.005)/np.sqrt((ds**2).mean())*12**.5 if (ds<0).any() else np.nan
        d["hit_m"]=(e>0).mean(); x=np.cumprod(1+a); d["mdd"]=(x/np.maximum.accumulate(np.r_[1,x])[1:]-1).min()
        z=np.cumprod(1+e); d["rel_dd"]=(z/np.maximum.accumulate(np.r_[1,z])[1:]-1).min(); d["worst_ex"]=e.min(); d["best_ex"]=e.max()
        cov=np.cov(a,q); d["beta"]=cov[0,1]/cov[1,1]; d["alpha"]=(a.mean()-.005-d["beta"]*(q.mean()-.005))*12
        if n>=36:
            d["ex3"]=(R.iloc[i]/R.iloc[i-36])**(1/3)-1
            m5=r(N5).iloc[w].values; X=np.c_[np.ones(n),m5,fac.iloc[w].values]; y=a-.005; X2=X.copy(); X2[:,1]-=.005
            lam=np.diag([0,0]+[.0004*n*.05]*6); B=np.linalg.solve(X2.T@X2+lam,X2.T@y); res=y-X2@B
            for k,v in zip(("b_small","b_mid","b_val","b_mom","b_qual","b_lowvol"),B[2:]): d[k]=v
            d["alpha_style"]=B[0]*12; s=res.std(ddof=8); d["t_alpha_style"]=B[0]/(s/n**.5) if s>0 else np.nan; d["resid_vol"]=s*12**.5
            d["resid_last12"]=res[-12:].sum(); d["worst_resid"]=res.min()/s if s>0 else np.nan
        if i-60>=age0: d["ex5"]=(R.iloc[i]/R.iloc[i-60])**.2-1; d["ex_5to1"]=(R.iloc[i-12]/R.iloc[i-60])**.25-1
        if i-48>=age0:
            h=[(R.iloc[j]/R.iloc[j-12]-1) for j in range(i-36,i+1)]; d["roll1y_hit"]=np.mean(np.array(h)>0); d["roll1y_p10"]=np.percentile(h,10); d["roll1y_med"]=np.median(h)
        rows.append(d)
P=pd.DataFrame(rows).merge(F[["name","amc","category","peer_group","benchmark","status"]],left_on="code",right_index=True)
# what the market itself was doing, known at the time
T=pd.DataFrame({"month":[str(x) for x in idx],"val_12m":(tri["NIFTY500 VALUE 50"]/N5).pct_change(12).values,"mkt_12m":N5.pct_change(12).values,"mkt_below_10m":(N5<N5.rolling(10).mean()).values,"small_12m":(tri["NIFTY SMALLCAP 250"]/tri["NIFTY 100"]).pct_change(12).values})
P=P.merge(T,on="month",how="left")
# the live engine's own figures since 2015
V=pd.read_csv("rated_v8.csv.gz",low_memory=False); V=V[V.plan_type=="Regular"]
keep=["month","code","tier","score","ter","aum_cr","market_mode","style_small","style_mid","style_mom","style_val","style_lowvol","style_qual","style_n50","upside_capture_3y","downside_capture_3y","capture_ratio_3y","roll3y_hit_rate","roll3y_excess_median","roll3y_excess_p10","max_drawdown_3y"]
P=P.merge(V[keep].rename(columns={k:"v8_"+k for k in keep if k not in("month","code")}),on=["month","code"],how="left")
P["peer_group"]=P.peer_group.replace({"Value":"Value / Contra","Contra":"Value / Contra"})
# outcomes: relative to the index, and to the peer group's median; a closed fund earns its index after its last price
END=idx[-1]
for H in (12,36,60):
    O=[]
    for code,f in F.iterrows():
        c=str(code)
        if c not in nav or f.benchmark not in tri: continue
        R=(nav[c]/tri[f.benchmark]); l=R.last_valid_index()
        if l is None: continue
        R=R.copy(); R.loc[l:]=R.loc[l:].ffill(); y=(R.shift(-H)/R)**(12/H)-1
        O.append(pd.DataFrame({"month":[str(x) for x in idx],"code":code,f"y{H}":y.values}))
    P=P.merge(pd.concat(O),on=["month","code"],how="left")
P["n_peers"]=P.groupby(["month","peer_group"]).code.transform("size")
P=P[P.n_peers>=5].reset_index(drop=True)
for H in (12,36,60): P[f"p{H}"]=P[f"y{H}"]-P.groupby(["month","peer_group"])[f"y{H}"].transform("median")
P=P.sort_values(["month","code"]).reset_index(drop=True); P.to_pickle("panel.pkl")
print(P.shape,P.month.min(),P.month.max()); print(P.groupby(P.month.str[:4]).agg(n=("code","nunique"),closed=("status",lambda s:(s!="open").mean()),v8=("v8_score",lambda s:s.notna().mean()),y12=("y12",lambda s:s.notna().mean()),y60=("y60",lambda s:s.notna().mean())).round(2))
