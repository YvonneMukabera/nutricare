"""Reproduce the supplied CFSVA 2006 notebook, including its partial labels."""
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent
if (PROJECT / ".packages").is_dir():
    sys.path.insert(0, str(PROJECT / ".packages"))

import joblib, sklearn
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import train_test_split, StratifiedKFold, GridSearchCV
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.svm import SVC
from sklearn.metrics import classification_report, roc_auc_score

DATA_PATH = PROJECT / "CFSVA2006_Section13_child_growth.csv"
if len(sys.argv) > 1:
    DATA_PATH = Path(sys.argv[1]).resolve()
print("Training dataset:", DATA_PATH, flush=True)
df = pd.read_csv(DATA_PATH)
df['weight_kg'] = np.where(df.s1327cor < 900, df.s1327cor, df.s1327)
z = df[['fldwhoha','fldwhowh']].apply(pd.to_numeric, errors='coerce')
for col in z:
    if z[col].abs().median() > 20:
        z[col] /= 100
z = z.where(z.abs()<6)
df['at_risk'] = z.lt(-2).any(axis=1).astype(int).where(z.notna().any(axis=1))
num = ['s135','weight_kg','s1324']
cat = ['s136','id04a']
for c,(lo,hi) in zip(num,[(0,59),(2,25),(40,130)]):
    df[c] = pd.to_numeric(df[c],errors='coerce')
    df[c] = df[c].where(df[c].between(lo,hi))
df = df.dropna(subset=num+cat+['at_risk'])
y = df.at_risk.astype(int)
print(len(df), y.mean(),df.s136.unique(),df.id04a.unique(), flush=True)
X,T,y,t = train_test_split(df[num+cat],y,test_size=.2,stratify=y,random_state=42)
pre = ColumnTransformer([('num',StandardScaler(),num),('cat',OneHotEncoder(handle_unknown='ignore'),cat)])
pipe = Pipeline([('prep',pre),('clf',SVC(kernel='rbf',class_weight='balanced',probability=True,random_state=42))])
search = GridSearchCV(pipe,{'clf__C':[.1,1,10,100],'clf__gamma':['scale',.01,.1,1]},
    scoring='f1',cv=StratifiedKFold(5,shuffle=True,random_state=42)).fit(X,y)
m = search.best_estimator_
p = m.predict_proba(T)[:,1]
print(search.best_params_,search.best_score_,roc_auc_score(t,p))
for pred in (m.predict(T),p>=.4):
    print(classification_report(t,pred,digits=4))
joblib.dump(dict(model=m,num_cols=num,cat_cols=cat,source="NISR CFSVA 2006",version=sklearn.__version__,
    metrics=classification_report(t,m.predict(T),output_dict=True)), 'nutricare_svm.joblib')
