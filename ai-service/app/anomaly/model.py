from sklearn.ensemble import IsolationForest
import joblib


FEATURES = [
    "amount",
    "amount_ratio_to_avg",
    "hour",
    "description_frequency",
    "duplicate_count"
]


def train_model(df):

    X = df[FEATURES]


    model = IsolationForest(
        n_estimators=100,
        contamination=0.05,
        random_state=42
    )


    model.fit(X)


    return model



def save_model(
    model,
    path
):

    joblib.dump(
        model,
        path
    )



def load_model(path):

    return joblib.load(path)