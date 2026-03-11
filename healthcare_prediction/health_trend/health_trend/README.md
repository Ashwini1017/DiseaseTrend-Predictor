# Disease Trend Analytics and Prediction System

A comprehensive Django-based healthcare analytics platform for tracking disease trends, analyzing patterns, and predicting future outbreaks using machine learning.

## Features

- **User Management**: Multi-role authentication (Admin, Doctor, Analyst)
- **Patient Records**: Complete CRUD operations for patient data management
- **Disease Tracking**: Record and track disease cases with severity and visit types
- **Data Import**: CSV/Excel file upload for batch data entry
- **Analytics Dashboard**: Real-time disease trend visualization with multiple chart types
- **Machine Learning**: ARIMA-based disease prediction with confidence intervals
- **Risk Assessment**: Threshold-based alert system for disease outbreaks
- **Statistical Analysis**: Age, location, and seasonal pattern analysis
- **Responsive Design**: Mobile-friendly interface with Bootstrap 4

## Project Structure

```
health_trend/
├── disease_trend/          # Project settings
├── accounts/               # User authentication & roles
├── patients/               # Patient & disease management
├── analytics/              # Analytics & dashboards
├── ml/                     # Machine learning predictions
├── templates/              # HTML templates
├── static/                 # CSS & JavaScript
├── manage.py
└── requirements.txt
```

## Installation & Setup

### 1. Create Virtual Environment
```bash
python -m venv .venv
.\.venv\Scripts\Activate.ps1  # Windows PowerShell
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Database Migrations
```bash
python manage.py makemigrations
python manage.py migrate
```

### 4. Create Superuser
```bash
python manage.py createsuperuser
```

### 5. Run Development Server
```bash
python manage.py runserver
```

Access the application at `http://127.0.0.1:8000/`

## Usage

### 1. Login
- Navigate to `/accounts/login/`
- Use superuser credentials or sign up with a role

### 2. Add Patient (Admin/Doctor only)
- Go to `/patients/add/`
- Fill in patient details
- Submit to save

### 3. View Patients
- Navigate to `/patients/list/`
- Search by name or location
- Click "View Details" for full patient profile

### 4. Upload Data
- Go to `/patients/upload/`
- Prepare CSV/Excel with required columns
- Upload to bulk import data

### 5. Dashboard
- Access `/analytics/dashboard/` for real-time analytics
- View disease trends, distributions, and risk alerts

### 6. Predictions
- Go to `/ml/predict/` to generate ARIMA forecasts
- Select disease and forecast period
- View predicted cases with confidence intervals

## CSV/Excel Format

For bulk data import, use the following format:

```
name,age,gender,location,smoking_status,bmi,disease_name,diagnosis_date,severity,visit_type
John Doe,45,M,New York,yes,28.5,Diabetes,2024-01-15,moderate,OPD
Jane Smith,38,F,Los Angeles,no,23.2,Hypertension,2024-02-20,mild,OPD
```

## API Endpoints

- `GET /patients/list/` - Patient list with pagination
- `GET /patients/<id>/details/` - Patient details
- `GET /analytics/dashboard/` - Main analytics dashboard
- `GET /ml/predict/` - Disease predictions

## Admin Panel

Access Django admin at `/admin/` with superuser credentials to:
- Manage users and roles
- View/edit patients and disease records
- Monitor system data

## Technologies Used

- **Backend**: Django 4.2, Python 3.x
- **Frontend**: HTML5, CSS3, Bootstrap 4, JavaScript
- **Database**: SQLite3 (development)
- **Analytics**: Pandas, Scikit-learn
- **ML**: Statsmodels (ARIMA)
- **Visualization**: Chart.js

## Role-Based Permissions

- **Admin**: Full system access
- **Doctor**: Patient management, data viewing
- **Analyst**: Analytics and predictions only

## Future Enhancements

- PostgreSQL database integration
- Email notifications for alerts
- Advanced ML models (Prophet, LSTM)
- Mobile app integration
- API documentation (Swagger)
- Automated report generation
- Department-wise analytics

## License

MIT License - Feel free to use and modify

## Extended Setup & Deployment

The following sections provide a complete development and production workflow.

### Environment Configuration
Copy `.env.example` to `.env` and edit values for:

- `SECRET_KEY` - strong random string
- `DEBUG` - set to `False` in production
- `DATABASE_URL` - use `sqlite:///db.sqlite3` locally or a PostgreSQL URL
- `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` for SMTP
- `CELERY_BROKER_URL` and `CELERY_RESULT_BACKEND` (e.g. `redis://redis:6379/0`)

### Local Development
Follow the earlier installation steps, then optionally seed sample data:
```bash
python manage.py seed_demo
```
Use the Django development server to explore all features.

### Using Docker (recommended for production)
Create a `Dockerfile` and `docker-compose.yml` like below:

```dockerfile
# Dockerfile
FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["gunicorn", "disease_trend.wsgi:application", "--bind", "0.0.0.0:8000"]
```

```yaml
# docker-compose.yml
version: '3.8'
services:
  web:
    build: .
    command: gunicorn disease_trend.wsgi:application --bind 0.0.0.0:8000
    volumes:
      - .:/app
    env_file:
      - .env
    ports:
      - "8000:8000"
    depends_on:
      - db
      - redis
  db:
    image: postgres:15
    environment:
      POSTGRES_DB: health
      POSTGRES_USER: user
      POSTGRES_PASSWORD: password
    volumes:
      - pgdata:/var/lib/postgresql/data
  redis:
    image: redis:7
volumes:
  pgdata:
```

Run:
```bash
docker-compose build
docker-compose up -d
```

Run management commands inside container:
```bash
docker-compose exec web python manage.py migrate
```

### Celery & Background Tasks
Start workers and scheduler:
```bash
celery -A disease_trend worker -l info
celery -A disease_trend beat -l info
```
 or via docker-compose with separate service definitions.

### Testing
View tests by running:
```bash
python manage.py test
``` 
Currently only view-level smoke tests exist; add more unit and integration tests as your codebase grows.

### API Documentation
Swagger and ReDoc are available at:
- `/api/docs/swagger/`
- `/api/docs/redoc/`

### Notes
- **Database**: SQLite used for development; switch to PostgreSQL or MySQL in production with proper `DATABASE_URL`.
- **Security**: enable HTTPS, set `SECURE_HSTS_SECONDS`, `SESSION_COOKIE_SECURE`, etc. in production settings.
- **Logs**: ensure `logs/` directory is writable; configure log rotation.

## Support

For issues or questions, please contact the development team.
