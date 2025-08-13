# EV Charging Station Optimizer

A web app to find optimal EV charging locations using ML and geospatial analysis. Suitability scores are on a 0-10 scale.

## Setup
1. Backend: cd backend; pip install -r requirements.txt; python app.py
2. Frontend: cd frontend; npm install; npm start
3. (Optional) Continuous Learning Scheduler: python scheduler.py

## Endpoints
- GET /optimal-locations?lat=<float>&lon=<float>: Get top 5 optimal locations within 10km.
- POST /retrain: Retrain the XGBoost model from scratch.
- POST /add-data: Add new data points and incrementally update the model.