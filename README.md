# Ride Connect - Backend API

This is the Python backend for the **Ride Connect** mobile application, built with FastAPI. It implements the backend services requested in the SRS document.

## Features Included (Based on SRS)
- **User Authentication (4.1):** Registration and login with JWT mock tokens.
- **Real-Time Navigation (4.2):** Endpoints to update and retrieve GPS coordinates.
- **Alert Reporting System (4.3):** Report hazards and broadcast them to users within a 10km radius.
- **Weather Monitoring (4.4):** OpenWeather integration mock endpoint.
- **Community Feed (4.5):** Post updates and share road conditions.
- **Admin Controls (4.6):** Moderate flagged posts and suspend user accounts.

## Getting Started

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the server locally:**
   ```bash
   uvicorn main:app --reload
   ```

3. **Test the API:**
   Once running, open your browser and navigate to `http://127.0.0.1:8000/docs` to use the interactive Swagger UI.
