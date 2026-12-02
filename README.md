# Agri Guard API

A REST API for managing agricultural fields and generating satellite-based field insights. Farmers can register, add fields by dropping a center point and area, and receive a simple traffic-light report on irrigation, crop health, and soil salinity.

The satellite/ML side is served by a separate Python service — [Aly-Fayaad/model](https://github.com/Aly-Fayaad/model) — which this API calls for every new insight.

![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=flat&logo=javascript&logoColor=black)
![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white)
![Jupyter Notebook](https://img.shields.io/badge/Jupyter%20Notebook-F37626?style=flat&logo=jupyter&logoColor=white)
![Node.js](https://img.shields.io/badge/Node.js-339933?style=flat&logo=nodedotjs&logoColor=white)
![Express](https://img.shields.io/badge/Express%205-000000?style=flat&logo=express&logoColor=white)
![MongoDB](https://img.shields.io/badge/MongoDB-47A248?style=flat&logo=mongodb&logoColor=white)

## Languages & Tech Stack

| Language / Tool | Role in the project |
| --- | --- |
| JavaScript (Node.js) | The main backend: Express routes, controllers, Mongoose models, auth, email, and the ML-service client. |
| Python | The companion rice-monitoring model and FastAPI inference service ([Aly-Fayaad/model](https://github.com/Aly-Fayaad/model)). Hosted on Railway and called by `fieldController.getInsights`. |
| Jupyter Notebook | The included [`notebooks/agri_insights.ipynb`](notebooks/agri_insights.ipynb) — lists fields, fetches insights, and plots the traffic-light breakdown. |

Supporting libraries:

- **Express 5** — HTTP server and routing
- **MongoDB + Mongoose** — persistence
- **JSON Web Tokens (`jsonwebtoken`)** — stateless authentication
- **`bcryptjs`** — password hashing
- **`validator`** — email/input validation
- **Nodemailer** — Gmail SMTP for password-reset and confirmation emails
- **Axios** — calls the external ML inference service
- **`geotiff` / `utif`** — listed for satellite raster handling
- **`nanoid`** — OTP generation helper
- **dotenv** — environment configuration
- **nodemon** — development auto-reload
- **requests / pandas / matplotlib** — Python client and notebook analysis

## Features

- Signup and login with JWT authentication
- Email confirmation endpoint and password reset by email
- Get the current user, list users, delete a user
- Create, list, and delete agricultural fields
- Store a field's center coordinates and derive a bounding box from its area
- Fetch AI insights for a field from the external ML service
- Cache each field's insights for 4 days to avoid unnecessary satellite fetches
- Centralized error handling for validation, cast, and duplicate-key errors

## Project Structure

```text
.
├── app.js                     # Express app, middleware, route mounting
├── server.js                  # MongoDB connection + server bootstrap
├── config.env                 # Environment variables (see warning below)
├── API_DOCUMENTATION.txt      # Short API + frontend integration guide
├── test-email-connection.js   # Standalone SMTP connectivity check
├── controllers/
│   ├── authController.js      # signup, login, protect, password reset
│   ├── fieldController.js     # create/list/delete fields, get insights
│   └── userController.js      # getMe, getAllUsers, deleteUser
├── middlewares/
│   └── globalError.js         # Central error handler
├── models/
│   ├── userModel.js           # User schema, password hashing, reset tokens
│   ├── fieldModel.js          # Field schema (crop, planting date, area, cache)
│   ├── fieldLocation.js       # Center point + bounding box per field
│   └── fieldSnapshot.js       # Historical satellite snapshots (not wired in yet)
├── routes/
│   ├── authRoute.js
│   ├── fieldRoute.js
│   └── userRoute.js
├── utils/
│   ├── appError.js            # Custom operational error
│   ├── catchAsync.js          # Async error wrapper
│   └── sendEmail.js           # Nodemailer transporter
├── python/
│   ├── agri_client.py         # Minimal Python client for the API
│   └── requirements.txt       # Python client/notebook dependencies
└── notebooks/
    └── agri_insights.ipynb    # Fetch + visualise field insights
```

## Getting Started

### 1. Install dependencies

```bash
npm install
```

### 2. Configure environment variables

Create a `config.env` file in the project root:

```env
NODE_ENV=development
PORT=3000
DATABASE=mongodb+srv://<user>:<db_password>@<cluster>/?appName=<app>
DATABASE_PASSWORD=your_database_password
JWT_SECRET=your_jwt_secret
JWT_EXPIRES_IN=90d
EMAIL_USER=your_email@gmail.com
EMAIL_PASSWORD=your_gmail_app_password
```

`DATABASE_PASSWORD` is substituted into the `<db_password>` placeholder in `DATABASE` by `server.js`.

> **Security warning:** the repository currently ships a `config.env` containing live-looking credentials (database password, JWT secret, Gmail app password, Resend key). Rotate all of those values, remove the file from git tracking, and add `config.env` to `.gitignore` before making the repo public. Never commit real secrets.

### 3. Start the server

```bash
npm start        # nodemon server.js (development)
npm run start:prod
```

The API runs at `http://localhost:3000` by default. `GET /` returns a welcome message.

### 4. Optional: verify email credentials

```bash
node test-email-connection.js
```

This tests SMTP connections to Gmail on ports 587 and 465.

## Python Client & Notebook

The repo includes a small Python client and a Jupyter notebook for exploring the API without writing a frontend.

```bash
pip install -r python/requirements.txt
export AGRI_API_URL=http://localhost:3000
export AGRI_TOKEN=<jwt_from_login_or_signup>
```

**Client** — `python/agri_client.py`

```bash
python python/agri_client.py login --email me@example.com --password secret
python python/agri_client.py fields --token <jwt>
python python/agri_client.py create-field --name "Field A" --planting-date 2026-03-01 \
  --lat 31.2 --lng 30.5 --area-value 5 --area-unit faddan --crop-type rice --token <jwt>
python python/agri_client.py insights --field-id <field_id> --token <jwt>
```

It can also be imported:

```python
from agri_client import AgriClient

client = AgriClient(token="<jwt>")
print(client.list_fields())
```

**Notebook** — `notebooks/agri_insights.ipynb`

Open it with Jupyter, set `AGRI_API_URL`/`AGRI_TOKEN` (or log in from the notebook), then run the cells to list fields, fetch insights, plot the traffic-light breakdown, and show the category summary.

```bash
jupyter notebook notebooks/agri_insights.ipynb
```

## Main Endpoints

All endpoints are prefixed with `/api`. Protected endpoints require a bearer token:

```text
Authorization: Bearer <jwt_token>
```

### Authentication — `/api/auth`

| Method | Path | Body | Notes |
| --- | --- | --- | --- |
| `POST` | `/signup` | `{ email, password, name, ... }` | Creates a user and returns a JWT. |
| `POST` | `/confirm-email` | `{ email, confirmOTP }` | Verifies an OTP and activates the account. |
| `POST` | `/login` | `{ email, password }` | Returns a JWT. |
| `POST` | `/forgot-password` | `{ email }` | Emails a password-reset link. |
| `PATCH` | `/reset-password/:token` | `{ password }` | Resets the password and returns a new JWT. |

### Users — `/api/users` (protected)

| Method | Path | Notes |
| --- | --- | --- |
| `GET` | `/me` | Returns the authenticated user's profile. |
| `GET` | `/` | Returns all users. |
| `DELETE` | `/:id` | Deletes a user by ID. |

### Fields — `/api/fields` (protected)

| Method | Path | Notes |
| --- | --- | --- |
| `POST` | `/` | Creates a field and its location/bounding box. |
| `GET` | `/` | Lists the authenticated user's fields with their center coordinates. |
| `DELETE` | `/:id` | Permanently deletes the field and its location data (ownership checked). |
| `GET` | `/get-insights/:id` | Returns satellite-based insights for a field, cached for 4 days. |

#### Create a field

```http
POST /api/fields
Authorization: Bearer <jwt_token>
Content-Type: application/json

{
  "name": "Field A",
  "planting_date": "2026-03-01",
  "center_lat": 31.2,
  "center_lng": 30.5,
  "area_value": 5,
  "area_unit": "faddan",
  "crop_type": "rice"
}
```

- `area_unit`: `faddan` | `qirat` | `hectare` | `m2`
- `crop_type`: `rice` | `wheat` | `corn` | `cotton` | `vegetables` | `other`

The server converts the area to m², treats the field as a square around the center point, and stores the resulting `north`/`south`/`east`/`west` bounding box.

#### Get insights

```http
GET /api/fields/get-insights/<field_id>
Authorization: Bearer <jwt_token>
```

Response shape:

```json
{
  "success": true,
  "cached": false,
  "data": {
    "overall_alert": "green",
    "alert_counts": { "green": 88, "amber": 10, "red": 2 },
    "summary": {
      "water": { "label": "Well-irrigated", "pct": 88 },
      "crop_health": { "label": "Healthy", "pct": 90 },
      "salinity": { "label": "No salinity", "pct": 95 }
    }
  }
}
```

The exact payload is produced by the ML service; see `API_DOCUMENTATION.txt` for the frontend traffic-light integration guide. If the field was insighted within the last 4 days, the stored result is returned with `"cached": true`.

## How Insights Are Generated

1. `POST /api/fields` stores the field plus a `FieldLocation` document containing the center point and a derived bounding box.
2. `GET /api/fields/get-insights/:id` checks `last_insight` / `insighted_at` on the field.
3. On a cache miss, the API sends the bounding box to the Python model service:

   ```text
   POST https://model-production-06a6.up.railway.app/predict/field_bbox
   { "bbox": [west, south, east, north] }
   ```

4. The model fetches Sentinel-2 imagery, computes vegetation/water/salinity indices, classifies each pixel, and returns traffic-light results.
5. The response is saved back onto the field document and returned to the client.

## Error Handling

`utils/appError.js` defines operational errors, `utils/catchAsync.js` wraps async controllers, and `middlewares/globalError.js` normalizes:

- `CastError` → `400 Invalid <path>`
- Duplicate key (`11000`) → `400 Duplicate field ...`
- Mongoose `ValidationError` → `400 Invalid input format: ...`

Errors are returned as:

```json
{ "status": "fail", "message": "..." }
```

## Contributors

- **Demiana Alkess Antonious** ([@Demiana0-0Antonious](https://github.com/Demiana0-0Antonious)) — built and trained the machine-learning models behind the insights: water status (XGBoost), crop health (XGBoost), and salinity risk (LightGBM).

## Current State / Known Gaps

- **Signup OTP is disabled.** In `authController.signup` the OTP generation, hashing, and email sending are commented out, so users are created immediately and `isConfirmed` defaults to `true`. The `/confirm-email` endpoint is implemented but only works if an OTP was actually stored.
- **Deletes are hard deletes.** Soft-delete logic is commented out in `fieldController.deleteField`.
- **`FieldSnapshot` is defined but unused.** There is no history pipeline writing snapshots yet.
- **`RESEND_API_KEY` is present but unused.** Email currently goes through Nodemailer/Gmail.
- **Secrets are committed.** See the security warning above.
