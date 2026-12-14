# Personal Self Care Planner

A beginner-friendly Flask and SQLite website for creating routines, checking off activities, recording daily moods, and viewing weather-based self-care ideas.

## What is included

- Home dashboard
- Routine builder (create routines and activities, check them off, and delete them)
- Daily mood and energy check-in
- Progress history
- Weather-based activity suggestions using the Open-Meteo API
- SQLite database with five related tables

## Requirements

- Python 3
- Internet connection for the weather feature and Bootstrap CDN

## How to run the project in VS Code

1. Download and unzip the project folder.
2. Open the folder named `personal_self_care_planner` in VS Code.
3. Open the VS Code terminal: Terminal > New Terminal.
4. Create a virtual environment:

   Windows:
   `py -m venv venv`

5. Activate it:

   PowerShell:
   `.\venv\Scripts\Activate.ps1`

   If PowerShell blocks activation, use Command Prompt:
   `venv\Scripts\activate.bat`

6. Install Flask:

   `py -m pip install -r requirements.txt`

7. Start the website:

   `py app.py`

8. Open the address shown in the terminal, usually `http://127.0.0.1:5000`.

The SQLite database file `self_care.db` is created automatically the first time the application runs.

## Database tables

- `users`: the local demo profile
- `routines`: each routine belongs to a user
- `activities`: each activity belongs to a routine
- `checkins`: a user's mood, energy, and note for a date
- `completions`: whether an activity was completed on a particular date

Primary keys identify each record. Foreign keys connect routines to users, activities to routines, check-ins to users, and completions to activities.

## External API

The Weather Ideas page uses two Open-Meteo endpoints:
- Geocoding API: finds a place and returns its latitude and longitude.
- Forecast API: uses those coordinates to retrieve current temperature, precipitation, and weather code.

The JavaScript file `static/weather.js` calls the API with `fetch()` and updates the page using DOM methods. No API key is required for this project.

## Notes

This is a single-user class-project version. It uses one local demo profile rather than a full registration and login system. The database is stored locally in `self_care.db`.
