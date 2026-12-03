import numpy as np, pandas as pd
rng=np.random.default_rng(42)
N=250_000

# ---- dates 2024 avec saisonnalité
days=pd.date_range('2024-01-01','2024-12-31')
mf={1:.9,2:.9,3:1.1,4:1.1,5:1.0,6:1.05,7:1.2,8:1.15,9:1.25,10:1.0,11:1.4,12:1.2}
w=np.array([mf[d.month] for d in days])
w[(days>='2024-11-27')&(days<='2024-12-02')]*=1.8   # Black Friday
w[(days>='2024-03-11')&(days<='2024-04-09')]*=1.15  # Ramadan
w[(days.dayofweek>=5)]*=1.1
w/=w.sum()
dates=rng.choice(days,size=N,p=w)
dates=pd.to_datetime(dates)

# ---- catalogue
cat={
'Électronique':{'Smartphone':(1500,6000),'Écouteurs':(100,1200),'Chargeur':(50,300),'Smartwatch':(300,2500)},
'Informatique':{'Ordinateur portable':(4000,14000),'Souris':(60,400),'Clavier':(100,700),'Disque externe':(400,1200)},
'Mode':{'T-shirt':(80,300),'Jean':(200,600),'Baskets':(250,1200),'Djellaba':(300,1500)},
'Maison':{'Cafetière':(200,900),'Aspirateur':(600,2500),'Service de vaisselle':(150,800),'Lampe':(80,500)},
'Alimentation':{'Dattes':(30,150),"Huile d'olive":(60,200),'Thé':(20,120),'Miel':(80,300)},
'Sport':{'Ballon':(60,250),'Tapis de yoga':(80,300),'Haltères':(100,600),'Vélo':(1200,5000)},
'Beauté':{'Parfum':(200,1500),'Crème':(60,400),"Huile d'argan":(80,350),'Shampoing':(30,150)},
'Fournitures':{'Cahiers':(10,80),'Cartable':(100,500),'Stylos':(10,60),'Calculatrice':(50,300)}}
cats=list(cat)
base=np.array([14,9,17,11,13,8,10,5],float)
def probs(mult):
    p=base.copy()
    for k,v in mult.items(): p[cats.index(k)]*=v
    return p/p.sum()
m=dates.month.values; d=dates
ram=((d>='2024-03-11')&(d<='2024-04-09')); rent=(m==9); fete=(m>=11)
grp=np.where(ram,1,np.where(rent,2,np.where(fete,3,0)))
P={0:probs({}),1:probs({'Alimentation':2.2,'Maison':1.3}),2:probs({'Fournitures':3,'Informatique':1.5}),3:probs({'Électronique':1.7,'Informatique':1.3,'Mode':1.3})}
category=np.empty(N,object)
for g,p in P.items():
    idx=np.where(grp==g)[0]; category[idx]=rng.choice(cats,size=len(idx),p=p)
product=np.empty(N,object); price=np.zeros(N)
baseprice={}
for c,prods in cat.items():
    for pr,(lo,hi) in prods.items(): baseprice[pr]=np.sqrt(lo*hi)
for c in cats:
    idx=np.where(category==c)[0]; names=list(cat[c])
    chosen=rng.choice(names,size=len(idx)); product[idx]=chosen
    for nme in names:
        j=idx[chosen==nme]
        price[j]=baseprice[nme]*rng.lognormal(0,.12,len(j))
price=np.round(price,2)

# ---- villes
villes={'Casablanca':('Casablanca-Settat',22),'Rabat':('Rabat-Salé-Kénitra',12),'Salé':('Rabat-Salé-Kénitra',6),
'Kénitra':('Rabat-Salé-Kénitra',6),'Témara':('Rabat-Salé-Kénitra',3),'Marrakech':('Marrakech-Safi',10),
'Tanger':('Tanger-Tétouan-Al Hoceïma',9),'Tétouan':('Tanger-Tétouan-Al Hoceïma',4),'Fès':('Fès-Meknès',8),
'Meknès':('Fès-Meknès',5),'Agadir':('Souss-Massa',7),'Oujda':('Oriental',4),'Laâyoune':('Laâyoune-Sakia El Hamra',2),'Béni Mellal':('Béni Mellal-Khénifra',3)}
vn=list(villes); vp=np.array([villes[v][1] for v in vn],float); vp/=vp.sum()
city=rng.choice(vn,size=N,p=vp)
region=np.array([villes[c][0] for c in city])
grandes={'Casablanca','Rabat','Salé','Témara','Kénitra'}
lam=np.where(np.isin(city,list(grandes)),1.6,3.2)
delivery=np.clip(1+rng.poisson(lam),1,12)

# ---- autres colonnes
qty=np.clip(rng.geometric(.65,N),1,6)
disc=rng.choice([0,5,10,15,20,30],size=N,p=[.55,.12,.15,.08,.07,.03])
disc=np.where((d>='2024-11-27')&(d<='2024-12-02'),np.maximum(disc,rng.choice([15,20,30],N)),disc)
pay=rng.choice(['Paiement à la livraison','Carte bancaire','Virement','Portefeuille mobile'],size=N,p=[.55,.35,.06,.04])
status=rng.choice(['Livrée','Retournée','Annulée'],size=N,p=[.90,.04,.06])
r=rng.normal(4.2-0.18*(delivery-2),.8)
rating=np.clip(np.round(r),1,5).astype(float)
cust=np.minimum(rng.zipf(1.6,N),40000)
cust=(rng.integers(1,40001,N)*0+np.where(cust<40000,rng.integers(1,40001,N),cust))
df=pd.DataFrame({'order_id':[f'CMD{i:07d}' for i in range(1,N+1)],'order_date':d.strftime('%Y-%m-%d'),
'customer_id':[f'C{c:05d}' for c in cust],'city':city,'region':region,'category':category,'product':product,
'quantity':qty,'unit_price_mad':price,'discount_pct':disc,'payment_method':pay,'delivery_days':delivery,
'rating':rating,'status':status})
df.loc[df.status=='Annulée',['rating','delivery_days']]=np.nan
df=df.sort_values(['order_date','order_id']).reset_index(drop=True)

# ---- données sales volontaires (pour l'étape de nettoyage)
n=len(df)
df.loc[rng.choice(n,int(.008*n),replace=False),'city']=np.nan
df.loc[rng.choice(n,int(.010*n),replace=False),'rating']=np.nan
df.loc[rng.choice(n,25,replace=False),'quantity']=rng.choice([0,-1],25)
df.loc[rng.choice(n,15,replace=False),'unit_price_mad']*=50
dup=df.sample(int(.004*n),random_state=1)
df=pd.concat([df,dup]).sort_values(['order_date','order_id']).reset_index(drop=True)
df.to_csv('ventes_maroc_2024.csv',index=False,encoding='utf-8-sig')
df.head(1000).to_csv('ventes_echantillon_1000.csv',index=False,encoding='utf-8-sig')
print(len(df))
