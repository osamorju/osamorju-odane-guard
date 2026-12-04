"""Step 1: train the four models on dataset/features_47.csv with the back-end trainer (seed 42, 80/15/5 stratified split)."""
from pathlib import Path as _P
ROOT = _P(__file__).resolve().parents[2]   # repository root
HERE = _P(__file__).resolve().parent
import os; os.chdir(HERE); os.makedirs('figs', exist_ok=True)
import sys, time, json, hashlib, numpy as np, pandas as pd, logging
sys.path.insert(0, str(ROOT/'backend'))
import config
from pathlib import Path
config.REPORT_DIR = HERE/'reports'; config.REPORT_DIR.mkdir(exist_ok=True)
config.MODEL_DIR = HERE/'models'; config.MODEL_DIR.mkdir(exist_ok=True)
import models.trainer as T
for k in ['REPORT_DIR','MODEL_DIR']: setattr(T, k, getattr(config, k))
for k in ['XGBOOST_PATH','CALIBRATOR_PATH','RANDOM_FOREST_PATH','LOG_REG_PATH','DECISION_TREE_PATH','SCALER_PATH','VECTORISER_PATH','MODEL_META_PATH']:
    setattr(T, k, config.MODEL_DIR / Path(getattr(config, k)).name)
from sklearn.model_selection import train_test_split
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")

class FromFeatures(T.OdaneGuardTrainer):
    def load_dataset(self, csv_path):
        df = pd.read_csv(csv_path)
        names = [c for c in df.columns if c not in ('label', 'year', 'source')]
        X47 = df[names].to_numpy(float); y = df['label'].to_numpy(int)
        self.feature_names = names; self.dataset_sha256 = hashlib.sha256(Path(csv_path).read_bytes()).hexdigest()
        self.feature_extraction_ms = float('nan'); self.source = df['source'].to_numpy(); self.year = df['year'].to_numpy()
        idx = np.arange(len(y))
        i_trval, i_test = train_test_split(idx, test_size=T.TEST_SPLIT, stratify=y, random_state=T.RANDOM_STATE)
        val_ratio = T.VALIDATION_SPLIT / (T.TRAIN_SPLIT + T.VALIDATION_SPLIT)
        i_train, i_val = train_test_split(i_trval, test_size=val_ratio, stratify=y[i_trval], random_state=T.RANDOM_STATE)
        self.idx = {'train': i_train, 'val': i_val, 'test': i_test}
        self.X47, self.y, self.raws = X47, y, None
        self.scaler.fit(X47[i_train]); Xs = self.scaler.transform(X47)
        self.X_train, self.y_train = Xs[i_train], y[i_train]
        self.X_val, self.y_val = Xs[i_val], y[i_val]
        self.X_test, self.y_test = Xs[i_test], y[i_test]
        comp = {p: {'legitimate': int((y[ii]==0).sum()), 'phishing': int((y[ii]==1).sum()), 'total': int(len(ii))} for p, ii in self.idx.items()}
        self.report['dataset'] = {'path': csv_path, 'sha256': self.dataset_sha256, 'n_emails': int(len(y)), 'composition': comp, 'use_tfidf': False, 'n_model_inputs': 47}

tr = FromFeatures(tune=False)
tr.load_dataset(str(ROOT/'dataset'/'features_47.csv'))
t0 = time.time(); tr.train_all(); print('train_all s', time.time() - t0)
tr.save_models()
import pickle; pickle.dump(tr, open(HERE/'trainer.pkl', 'wb'))
r = tr.report
for n in T.MODEL_ORDER:
    m = r['models'][n]
    print(n, round(m['train_accuracy'],4), round(m['validation_accuracy'],4), m['test']['overall'], m['error_rates'], m['auc_delong'], m['timing'], m.get('model_size_mb'), m['cv'])
print(json.dumps(r['dataset']['composition']))
