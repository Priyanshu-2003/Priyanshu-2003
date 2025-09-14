import sys
from pathlib import Path
import pandas as pd
import numpy as np
import logging
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix
import joblib

# Add the project root to the Python path
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

log = logging.getLogger(__name__)

def train_spike_model(labeled_data_path: str, model_output_path: str):
    """
    Trains a model to predict spikes from labeled historical data.
    """
    log.info(f"Loading labeled data from {labeled_data_path}...")
    try:
        df = pd.read_csv(labeled_data_path)
    except FileNotFoundError:
        log.error(f"Data file not found at {labeled_data_path}. Please run label_spikes.py first.")
        return

    # --- Feature Engineering ---
    log.info("Performing feature engineering...")
    # Using lagged returns and rolling volatility as features
    for i in range(1, 6): # Using 5 lags
        df[f'returns_lag_{i}'] = df['returns'].shift(i)

    df['rolling_volatility'] = df['returns'].rolling(window=12).std().shift(1) # Use past volatility

    # Drop rows with NaN values created by lagging/rolling
    df.dropna(inplace=True)

    if df.empty:
        log.error("Not enough data to train the model after feature engineering.")
        return

    # --- Data Preparation ---
    log.info("Preparing data for training...")
    features = [f'returns_lag_{i}' for i in range(1, 6)] + ['rolling_volatility']
    X = df[features]
    y = df['is_spike']

    # We should not shuffle time-series data
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, shuffle=False)

    log.info(f"Training data shape: {X_train.shape}")
    log.info(f"Testing data shape: {X_test.shape}")

    if y_train.sum() == 0:
        log.error("No spike samples found in the training set. Cannot train model.")
        log.error("Try adjusting spike labeling parameters or using a larger dataset.")
        return

    # --- Model Training ---
    log.info("Training RandomForestClassifier model...")
    # class_weight='balanced' is important for imbalanced datasets like this
    model = RandomForestClassifier(n_estimators=100, random_state=42, class_weight='balanced', n_jobs=-1)
    model.fit(X_train, y_train)

    # --- Model Evaluation ---
    log.info("Evaluating model performance...")
    y_pred = model.predict(X_test)

    log.info("Classification Report:")
    # Use target_names to make the report more readable
    print(classification_report(y_test, y_pred, target_names=['not_spike', 'spike']))

    log.info("Confusion Matrix:")
    print(confusion_matrix(y_test, y_pred))

    # --- Save Model ---
    log.info(f"Saving trained model to {model_output_path}...")
    output_path = Path(model_output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, output_path)
    log.info("Model saved successfully.")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

    # --- Configuration ---
    # This assumes the label_spikes.py script has been run with its defaults
    SYMBOL = "NIFTY 50"
    INTERVAL = "5minute"
    LABELED_DATA_FILENAME = f"{SYMBOL}_{INTERVAL}_spikes_labeled.csv"

    input_path = project_root / 'data' / LABELED_DATA_FILENAME

    # The output path should match the one in the config file
    MODEL_FILENAME = "spike_prediction_model.pkl"
    output_path = project_root / 'models' / MODEL_FILENAME

    train_spike_model(
        labeled_data_path=str(input_path),
        model_output_path=str(output_path)
    )
