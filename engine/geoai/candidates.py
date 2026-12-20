"""Experimental numeric-only GeoAI. No acquisition, forecasts or production writes."""
import numpy as np

MODELS = ('unet', 'random_forest', 'xgboost', 'temporal_cnn')


def split_inputs(x, y, groups, test, task):
    x, y, groups, test = map(np.asarray, (x, y, groups, test))
    if x.ndim < 2 or len(x) < 4 or len(x) != len(y) or groups.shape != (len(x),) or test.shape != groups.shape:
        raise ValueError('Invalid sample dimensions')
    if test.dtype.kind != 'b' or not test.any() or test.all():
        raise ValueError('Explicit boolean held-out partition required')
    if groups.dtype.kind not in 'USiu' or any(not str(g).strip() for g in groups):
        raise ValueError('Missing spatial/event group identifiers')
    if set(groups[test]) & set(groups[~test]):
        raise ValueError('Spatial/event leakage between partitions')
    if x.dtype.kind not in 'iuf' or y.dtype.kind not in 'iufb' or not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError('Only finite numeric arrays, no imputation')
    if task == 'binary' and (set(np.unique(y[~test])) != {0, 1} or set(np.unique(y[test])) != {0, 1}):
        raise ValueError('Both observed classes required on both partitions')
    if task not in ('binary', 'regression'):
        raise ValueError('Unsupported task')
    return x, y, test


def score(y, pred, task, raster=False):
    y, pred = np.asarray(y), np.asarray(pred)
    if pred.shape != y.shape or not np.isfinite(pred).all():
        raise ValueError('Invalid prediction shape or values')
    if task == 'regression':
        return float(np.mean(np.abs(y - pred)))
    if not set(np.unique(pred)) <= {0, 1}:
        raise ValueError('Binary baseline must supply labels 0/1')
    if raster:
        return float(np.sum((y == 1) & (pred == 1)) / np.sum((y == 1) | (pred == 1)))
    return float((np.mean(pred[y == 0] == 0) + np.mean(pred[y == 1] == 1)) / 2)


def evaluate(model, x, y, groups, test, baseline, *, task='binary', epochs=8, seed=42):
    """Compare a candidate and existing baseline on identical untouched blocks.

    x: tabular [N,F], U-Net [N,C,H,W], CNN [N,C,T].
    y: [N] or U-Net [N,H,W]. baseline: predictions for held-out samples only.
    Returns metrics, NOT a production authorization or trained artifact.
    """
    if model not in MODELS:
        raise ValueError('Unknown model')
    x, y, test = split_inputs(x, y, groups, test, task)
    raster = model == 'unet'
    if model in ('unet', 'temporal_cnn') and task != 'binary':
        raise ValueError('Neural candidates currently binary only')
    if raster:
        if x.ndim != 4 or y.shape != (len(x), *x.shape[-2:]) or min(x.shape[-2:]) < 4 or any(d % 4 for d in x.shape[-2:]):
            raise ValueError('U-Net requires aligned numeric grids, dimensions multiples of four')
    elif y.shape != (len(x),) or x.ndim != (3 if model == 'temporal_cnn' else 2):
        raise ValueError('Unexpected tabular or temporal dimensions')
    if model == 'temporal_cnn' and x.shape[-1] < 3:
        raise ValueError('At least three time steps required')
    base = score(y[test], baseline, task, raster)
    a,b = x[~test],y[~test]
    if model == 'random_forest':
        from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
        cls = RandomForestClassifier if task == 'binary' else RandomForestRegressor
        estimator = cls(n_estimators=100, random_state=seed, n_jobs=1)
        pred = estimator.fit(a,b).predict(x[test])
    elif model == 'xgboost':
        from xgboost import XGBClassifier, XGBRegressor
        cls = XGBClassifier if task == 'binary' else XGBRegressor
        estimator = cls(n_estimators=60, max_depth=4, learning_rate=.1, random_state=seed, n_jobs=1, tree_method='hist')
        pred = estimator.fit(a,b).predict(x[test])
    else:
        from .neural import fit_predict
        pred = fit_predict(model,a,b,x[test],epochs=epochs,seed=seed)
    candidate = score(y[test], pred, task, raster)
    return {'model':model, 'metric':'mae' if task=='regression' else 'iou' if raster else 'balanced_accuracy',
            'baseline':base, 'candidate':candidate, 'gain':base-candidate if task=='regression' else candidate-base,
            'train_samples':int((~test).sum()),'test_samples':int(test.sum()),
            'train_groups':len(set(np.asarray(groups)[~test])), 'test_groups':len(set(np.asarray(groups)[test])),
            'production_approved':False, 'status':'experimental'}
