import React from 'react';
import MapComponent from './components/MapComponent';

function App() {
  return (
    <div className="App">
      <h1>EV Charging Station Optimizer</h1>
      <p>Click on the map to select a center point and find optimal locations within 10km. Scores are on a 0-10 scale.</p>
      <MapComponent />
    </div>
  );
}

export default App;