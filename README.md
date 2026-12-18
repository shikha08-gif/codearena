# CodeArena

CodeArena is a full-stack coding practice platform built with Flask and MySQL. Users can register, solve coding problems, run code in the browser, submit solutions for automated test-case evaluation, and track their progress on a dashboard and leaderboard.

## Features

- User registration and login
- Password reset flow for local development
- Coding problem search and difficulty/category filters
- Problems for C, C++, Python, Java, and DSA
- Monaco code editor with starter code
- Customizable 30-minute practice timer
- Run code against custom input
- Submit code against database-defined test cases
- Submission history and execution status
- Progress statistics, scores, bookmarks, and leaderboard
- Light and dark themes
- Health check endpoint

## Tech Stack

- **Backend:** Python, Flask
- **Database:** MySQL
- **Database Connector:** mysql-connector-python
- **Code Evaluation:** Judge0 API
- **Frontend:** HTML, CSS, JavaScript
- **Code Editor:** Monaco Editor
- **Configuration:** python-dotenv

## Project Structure

```text
codearena/
├── app.py                  # Flask routes and application logic
├── db.py                   # MySQL connection configuration
├── schemal.sql             # Database schema and starter problems
├── requirements.txt        # Python dependencies
├── static/
│   ├── script.js           # Editor, timer, theme, and API logic
│   └── style.css
└── templates/
    ├── index.html
    ├── login.html
    ├── register.html
    ├── forgot_password.html
    ├── reset_password.html
    ├── dashboard.html
    ├── problems.html
    ├── problems_details.html
    ├── submission.html
    └── leaderboard.html
```

## Prerequisites

Install the following before running the project:

- Python 3.10 or newer
- MySQL 8.0 or MariaDB
- Internet access for the Judge0 API and Monaco Editor CDN

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/your-username/codearena.git
cd codearena
```

### 2. Create and activate a virtual environment

**Windows**

```powershell
python -m venv venv
venv\Scripts\activate
```

**Linux/macOS**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Create the database

Import the SQL schema using MySQL Workbench or the command line:

```bash
mysql -u root -p < schemal.sql
```

The schema creates the `codearena` database, required tables, and starter problems.

### 5. Configure environment variables

Create a `.env` file in the project root:

```dotenv
FLASK_SECRET_KEY=replace_with_a_long_random_secret
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=codearena
JUDGE0_URL=https://ce.judge0.com
```

> Never commit your real `.env` file or database credentials to GitHub.

To generate a strong Flask secret key:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

For a public Judge0 instance or self-hosted Judge0 installation, replace `JUDGE0_URL` with your service URL.

## Running the Application

Start the Flask development server:

```bash
python app.py
```

If `app.py` does not start the server at the bottom of the file, run:

```bash
python -m flask --app app run --debug
```

Open:

```text
http://127.0.0.1:5000
```

## Health Check

Check application and database status:

```text
GET /health
```

Example response:

```json
{
  "app": "CodeArena",
  "status": "ok",
  "database": "connected"
}
```

## Database Tables

The SQL schema includes:

- `users`
- `problems`
- `submissions`
- `test_cases`
- `password_resets`
- `bookmarks`

Use the `test_cases` table to add hidden and visible test inputs for a problem. Submissions are scored based on the percentage of test cases passed.

## Judge0 Setup

Code execution is sent to Judge0 using the following language IDs:

| Language | Judge0 ID |
|---|---:|
| C | 50 |
| C++ | 54 |
| Python | 71 |
| Java | 62 |

The public Judge0 community endpoint may have rate limits or availability restrictions. A self-hosted Judge0 instance is recommended for production use.

## Password Reset

Password reset links are available only while Flask is running in debug mode (`app.debug`). They are temporary, expire after 15 minutes, and are intended for local development. Use a real email service before deploying password reset functionality publicly.

## GitHub Upload

Before pushing the project:

1. Confirm `.env` is excluded from Git.
2. Add a strong, unique `FLASK_SECRET_KEY`.
3. Replace database credentials with environment variables.
4. Do not commit database dumps containing personal or user data.
5. Add an appropriate license if you plan to distribute the project publicly.

A `.env.example` file is useful for sharing the required configuration without exposing secrets.
