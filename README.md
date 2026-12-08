# Smart Agriculture MLOps

An AI-powered agriculture application with a FastAPI backend, React frontend, and machine-learning models for crop, fertilizer, irrigation, price, and yield predictions.

## Project structure

```text
backend/
  app/
    main.py                 FastAPI application
    model_service.py        Shared model loading and prediction logic
    api/routes/             Prediction and weather endpoints
    models/                 Trained Joblib model artifacts
  requirements.txt
ml/
  crop_recommendation/
  fertilizer/
  irrigation/
  price_prediction/
  yield_prediction/
data/                       Training datasets
frontend/                   React/Vite application
```

## Requirements

- Python 3.11+
- Node.js and npm
- An internet connection for live weather data (provided by Open-Meteo)

## Backend setup

From the project root:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
```

Optionally set the default farm city in `backend\.env`:

```env
WEATHER_CITY=Hyderabad
```

Weather uses Open-Meteo's geocoding and forecast APIs and does not require an API key. The weather station also supports searching for a city or using the browser's current location.

Start the API from the project root:

```powershell
uvicorn backend.app.main:app --reload
```

The API runs at <http://127.0.0.1:8000>. Interactive documentation is available at <http://127.0.0.1:8000/docs>.

### Backend verification

```powershell
curl http://127.0.0.1:8000/health
curl "http://127.0.0.1:8000/api/weather?city=Hyderabad"
```

If weather returns `503`, ensure `backend\.env` exists and restart Uvicorn. If it returns a provider key error, verify that the OpenWeatherMap key is active.

## Frontend setup

```powershell
cd frontend
npm install
npm run dev
```

The frontend runs at <http://localhost:5173> and calls the backend at `http://localhost:8000` by default. To use another API URL, create `frontend\.env`:

```env
VITE_API_URL=http://localhost:8000
```

Create a production build with:

```powershell
npm run build
```

## API endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/health` | API health check |
| POST | `/api/auth/register` | Create an account and sign in |
| POST | `/api/auth/login` | Sign in with an existing account |
| GET | `/api/auth/me` | Read the current signed-in account |
| POST | `/api/auth/logout` | Revoke the current session |
| GET | `/api/fields` | List fields belonging to the current account |
| POST | `/api/fields` | Save a field and generate its crop-yield estimate |
| DELETE | `/api/fields/{field_id}` | Remove one of the current account's fields |
| POST | `/api/crop/recommend` | Recommend a crop |
| POST | `/api/fertilizer/predict` | Predict fertilizer recommendation |
| POST | `/api/irrigation/predict` | Predict irrigation need |
| POST | `/api/price/predict` | Predict commodity price |
| POST | `/api/yield/predict` | Predict crop yield |
| GET | `/api/weather` | Current weather and five-day forecast |

Open `/docs` to view the required request schemas and test endpoints.

## Accounts and field data

TerraVera stores accounts, hashed passwords, revocable seven-day sessions, and each account's fields in a local SQLite database at `backend\data\terraverde.sqlite3`. Set `TERRAVERA_DB_PATH` to choose another database location. Passwords are hashed with PBKDF2-HMAC-SHA256; browser sessions use an HttpOnly, SameSite=Lax cookie. Set `COOKIE_SECURE=true` when serving the API over HTTPS.

Creating a field requires its crop, area in hectares, planting date, soil type, fertilizer, and irrigation method. The backend runs the existing yield model with those inputs, then stores both the field and the model's tonnes-per-hectare prediction. Fields and estimates are scoped to the signed-in account.

## Training models

Each training script reads its dataset from `data/` and saves a Joblib artifact to `backend/app/models/`.

The source-only publication excludes the local datasets and trained model artifacts because redistribution rights could not be verified for all of them. The files are ignored by Git but are not removed from an existing checkout. To train a model, obtain its input dataset from a source whose terms permit your use, place it at the path used by the corresponding training script, and generate the model artifact locally.

```powershell
python ml\crop_recommendation\train.py
python ml\fertilizer\train.py
python ml\irrigation\train.py
python ml\price_prediction\train.py
python ml\yield_prediction\train.py
```

Run training again whenever the source datasets or preprocessing logic changes. Regenerate the model artifacts after changing scikit-learn versions; serialized estimators may not be compatible across versions.

## Security notes

- Weather data is provided by Open-Meteo. The backend proxies weather requests and the frontend links to the provider's attribution page.
- Local account authentication is intended for this development application. It does not include email verification, password recovery, or login rate limiting; deploy behind an appropriately secured identity and application stack before exposing it publicly.