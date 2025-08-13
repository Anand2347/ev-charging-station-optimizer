from flask import Flask, request, jsonify
from ml_model import train_model, update_model, load_model, get_optimal_locations, add_new_data
import pandas as pd
import logging

app = Flask(__name__)

# Setup logging
logging.basicConfig(level=logging.INFO, filename='app.log', 
                    format='%(asctime)s - %(levelname)s - %(message)s')

# Train model on startup
train_model()

@app.route('/optimal-locations', methods=['GET'])
def optimal_locations():
    try:
        lat = float(request.args.get('lat'))
        lon = float(request.args.get('lon'))
        locations = get_optimal_locations(lat, lon)
        return jsonify(locations)
    except Exception as e:
        logging.error(f"Error in optimal-locations: {str(e)}")
        return jsonify({'error': str(e)}), 400

@app.route('/retrain', methods=['POST'])
def retrain():
    try:
        model, mse = train_model()
        if model is None:
            return jsonify({'error': 'Insufficient data for retraining'}), 400
        return jsonify({'message': 'Model retrained successfully', 'mse': mse})
    except Exception as e:
        logging.error(f"Error in retrain: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/add-data', methods=['POST'])
def add_data():
    try:
        data = request.json
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        required_fields = ['lat', 'lon', 'population_density', 'traffic_volume', 'grid_capacity', 'suitability_score']
        if not all(all(field in item for field in required_fields) for item in data):
            return jsonify({'error': 'Missing required fields'}), 400
        count = add_new_data(data)
        # Incremental update if enough new data
        model = load_model()
        new_data_df = pd.DataFrame(data)
        model, mse = update_model(model, new_data_df)
        return jsonify({'message': f'Added {count} new data points and updated model', 'mse': mse})
    except Exception as e:
        logging.error(f"Error in add-data: {str(e)}")
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)