"""Two simple rules and one pooled model, all predicting units per product per day."""
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OrdinalEncoder
from sklearn.compose import make_column_transformer

from . import features

SEED = 42


def fit(table):
    encode = make_column_transformer(
        (OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=np.nan), ["item"]),
        remainder="passthrough", verbose_feature_names_out=False)
    trees = HistGradientBoostingRegressor(loss="squared_error", max_iter=150, learning_rate=0.05, max_leaf_nodes=15,
                                          min_samples_leaf=40, categorical_features=[0], random_state=SEED)
    return make_pipeline(encode, trees).fit(table[features.COLUMNS], table["units"])


def predict(model, units, origin):
    """Daily predictions for the week after `origin`. `raw` keeps the unclipped model output."""
    t = features.build(units, origin)
    t["last week"] = t["lag_7"].fillna(0)
    t["four-week average"] = t["same_weekday_mean"].fillna(0)
    t["raw"] = model.predict(t[features.COLUMNS])
    t["boosted trees"] = t["raw"].clip(lower=0)
    return t


METHODS = ["last week", "four-week average", "boosted trees"]
