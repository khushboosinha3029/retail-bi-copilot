"""Transparent multi-horizon forecast with chronological validation and holdout."""
import numpy as np
import pandas as pd

MODELS = ("Last week", "Four-week moving average", "12-week linear trend")
HORIZON = 4

def predict(model, history, horizon=HORIZON):
    x = np.asarray(history, dtype=float)
    if model == "Last week":
        return np.repeat(x[-1],horizon)
    if model == "Four-week moving average":
        vals = list(x)
        for _ in range(horizon):
            vals.append(float(np.mean(vals[-4:])))
        return np.asarray(vals[-horizon:])
    if model == "12-week linear trend":
        window = x[-12:]
        slope, intercept = np.polyfit(np.arange(len(window)),window,1)
        return intercept+slope*np.arange(len(window),len(window)+horizon)
    raise ValueError("Unknown model")

def mae(actual,pred):
    return float(np.mean(np.abs(np.asarray(actual)-np.asarray(pred))))

def evaluate(weekly: pd.Series):
    """3 four-week validation folds + an untouched final four-week test."""
    if len(weekly) < 28:
        raise ValueError("Select at least 28 complete weeks to validate the forecast.")
    if not np.isfinite(weekly.to_numpy()).all():
        raise ValueError("Weekly data must be finite.")
    y = weekly.to_numpy(dtype=float)
    if np.all(y == 0):
        raise ValueError("No weekly net sales activity in the selected scope.")
    scores = {}
    # Last 16 weeks = 12 validation + 4 holdout. First training window >=12.
    for model in MODELS:
        errors=[]
        for start in range(len(y)-16,len(y)-4,4):
            errors.append(mae(y[start:start+4],predict(model,y[:start])))
        scores[model]=float(np.mean(errors))
    best=min(MODELS,key=lambda m:scores[m])
    test=predict(best,y[:-4])
    holdout=mae(y[-4:],test)
    dates=pd.date_range(weekly.index[-1]+pd.Timedelta(days=7),periods=4,freq="W-SUN")
    future=pd.Series(predict(best,y),index=dates,name="forecast")
    return {"model":best,"validation_mae":scores,"holdout_mae":holdout,
            "baseline_holdout_mae":mae(y[-4:],predict("Last week",y[:-4])),
            "holdout_actual":weekly.iloc[-4:].rename("actual"),
            "holdout_predicted":pd.Series(test,index=weekly.index[-4:],name="predicted"),
            "future":future,"training_weeks":len(y)}
