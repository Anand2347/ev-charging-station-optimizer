import pandas as pd
import numpy as np
import xgboost as xgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error
import os
import sqlite3
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, filename='model_training.log', 
                    format='%(asctime)s - %(levelname)s - %(message)s')

# Paths
DATA_PATH = 'data/training_data.csv'
MODEL_PATH = 'xgboost_model.json'
DB_PATH = 'ev_stations.db'

# Ensure data directory exists
os.makedirs('data', exist_ok=True)

# Initialize database and table
def initialize_database():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    # Create locations table if it doesn't exist
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS locations (
            lat FLOAT,
            lon FLOAT,
            population_density FLOAT,
            traffic_volume FLOAT,
            grid_capacity FLOAT,
            suitability_score FLOAT
        )
    ''')
    conn.commit()
    conn.close()

# Generate synthetic data and store in CSV and database
def generate_synthetic_data():
    np.random.seed(42)
    num_samples = 100
    lats = np.random.uniform(37.6, 37.9, num_samples)
    lons = np.random.uniform(-122.5, -122.3, num_samples)
    pop_density = np.random.uniform(1000, 10000, num_samples)
    traffic_volume = np.random.uniform(5000, 20000, num_samples)
    grid_capacity = np.random.uniform(1000, 5000, num_samples)
    # Scaled to 0-10
    suitability = 10 * (0.4 * pop_density / 10000 + 0.3 * traffic_volume / 20000 + 0.3 * grid_capacity / 5000)
    df = pd.DataFrame({
        'lat': lats, 'lon': lons,
        'population_density': pop_density,
        'traffic_volume': traffic_volume,
        'grid_capacity': grid_capacity,
        'suitability_score': suitability
    })
    # Save to CSV
    df.to_csv(DATA_PATH, index=False)
    # Save to database
    conn = sqlite3.connect(DB_PATH)
    df.to_sql('locations', conn, if_exists='replace', index=False)
    conn.close()
    logging.info("Generated synthetic data and initialized database")

# Check if database and table exist, initialize if needed
def ensure_data_exists():
    # Check if database exists and has the locations table
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='locations'")
    table_exists = cursor.fetchone()
    conn.close()
    
    # If no table or no CSV, generate synthetic data
    if not table_exists or not os.path.exists(DATA_PATH):
        initialize_database()
        generate_synthetic_data()

# Load data from SQLite
def load_data():
    ensure_data_exists()  # Ensure data exists before loading
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql('SELECT * FROM locations', conn)
    conn.close()
    return df

# Add new data to SQLite
def add_new_data(new_data):
    conn = sqlite3.connect(DB_PATH)
    new_df = pd.DataFrame(new_data)
    new_df.to_sql('locations', conn, if_exists='append', index=False)
    conn.close()
    # Update CSV for consistency
    df = load_data()
    df.to_csv(DATA_PATH, index=False)
    logging.info(f"Added {len(new_data)} new data points to database")
    return len(new_data)

# Train XGBoost model from scratch
def train_model():
    df = load_data()
    if len(df) < 10:  # Minimum data requirement
        logging.error("Insufficient data for training")
        return None, None
    X = df[['population_density', 'traffic_volume', 'grid_capacity']]
    y = df['suitability_score']
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    model = xgb.XGBRegressor(objective='reg:squarederror', n_estimators=100, learning_rate=0.1)
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)
    mse = mean_squared_error(y_test, y_pred)
    logging.info(f'Model trained from scratch with MSE: {mse}')
    model.save_model(MODEL_PATH)
    return model, mse

# Incremental update of the model
def update_model(model, new_data_df):
    X_new = new_data_df[['population_density', 'traffic_volume', 'grid_capacity']]
    y_new = new_data_df['suitability_score']
    dtrain = xgb.DMatrix(X_new, label=y_new)
    model.update(dtrain, num_boost_round=10)
    # Evaluate on all data
    df = load_data()
    X = df[['population_density', 'traffic_volume', 'grid_capacity']]
    y = df['suitability_score']
    y_pred = model.predict(X)
    mse = mean_squared_error(y, y_pred)
    logging.info(f'Model updated incrementally with MSE: {mse}')
    model.save_model(MODEL_PATH)
    return model, mse

# Load model
def load_model():
    model = xgb.XGBRegressor()
    if os.path.exists(MODEL_PATH):
        model.load_model(MODEL_PATH)
    else:
        model, _ = train_model()
    return model

# Haversine distance
def haversine(lat1, lon1, lat2, lon2):
    R = 6371  # Earth radius in km
    dlat = np.radians(lat2 - lat1)
    dlon = np.radians(lon2 - lon1)
    a = np.sin(dlat/2)**2 + np.cos(np.radians(lat1)) * np.cos(np.radians(lat2)) * np.sin(dlon/2)**2
    c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1-a))
    return R * c

# Filter locations within radius and predict scores
def get_optimal_locations(center_lat, center_lon, radius_km=10):
    df = load_data()
    distances = haversine(center_lat, center_lon, df['lat'], df['lon'])
    filtered_df = df[distances <= radius_km].copy()
    if filtered_df.empty:
        return []
    model = load_model()
    X = filtered_df[['population_density', 'traffic_volume', 'grid_capacity']]
    filtered_df['predicted_score'] = model.predict(X)
    top_locations = filtered_df.sort_values('predicted_score', ascending=False).head(5)
    return top_locations[['lat', 'lon', 'predicted_score', 'population_density', 'traffic_volume', 'grid_capacity']].to_dict(orient='records')