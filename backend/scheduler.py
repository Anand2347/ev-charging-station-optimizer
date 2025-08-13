import schedule
import time
import sqlite3
import os
import logging
from ml_model import train_model

# Setup logging
logging.basicConfig(level=logging.INFO, filename='scheduler.log', 
                    format='%(asctime)s - %(levelname)s - %(message)s')

# Check if enough new data exists (simplified: check row count increase)
def check_new_data():
    conn = sqlite3.connect('ev_stations.db')
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM locations")
    current_count = cursor.fetchone()[0]
    conn.close()
    # Store last count in a file (or use a DB table for persistence)
    last_count_file = 'last_count.txt'
    last_count = 0
    if os.path.exists(last_count_file):
        with open(last_count_file, 'r') as f:
            last_count = int(f.read())
    with open(last_count_file, 'w') as f:
        f.write(str(current_count))
    return current_count - last_count >= 10  # Retrain if 10+ new rows

# Job to retrain model
def retrain_job():
    if check_new_data():
        logging.info("New data detected, retraining model...")
        model, mse = train_model()
        if model:
            logging.info(f"Retraining completed with MSE: {mse}")
        else:
            logging.error("Retraining failed: insufficient data")
    else:
        logging.info("Not enough new data for retraining")

# Schedule retraining daily at 2 AM
schedule.every().day.at("02:00").do(retrain_job)

if __name__ == '__main__':
    logging.info("Starting scheduler for continuous learning")
    while True:
        schedule.run_pending()
        time.sleep(60)  # Check every minute