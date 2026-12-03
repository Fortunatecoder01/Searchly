
# Searchly

Searchly is a job search application designed mainly for college
graduates looking to enter the workforce. College students and
other job seekers can also use the application.

Our goal is to make it easier for people to find jobs based on
their education, skills and experience regardless of their major.

## Features

- Live job listings
- Entry-level job search
- Job filtering across different industries
- Skill-based job recommendations
- AI career search agent
- Resume upload and analysis
- Resume builder
- Saved jobs
- Application tracking
- Application dashboard

## Job Search

Searchly currently retrieves real job listings from Remotive
and Himalayas.

The default job feed focuses on entry-level positions instead
of internships or senior positions.

Jobs are grouped across different industries so users are not
limited to technology or computer science positions.

Searchly also checks job descriptions to identify required
and preferred experience. Jobs that require three or more
years of experience are generally excluded from the default
feed when that requirement can be identified.

Users can still search for internships, experienced positions
and other opportunities through the available filters.

The current job providers mainly offer remote positions.

## AI and Resume Tools

Users can enter their skills or upload a resume and use the
career agent to find relevant job opportunities.

The current matching system uses TF-IDF and cosine similarity.
We also use a language model through Groq to assist with job
recommendations, resume analysis and resume generation.

We are working on improving the AI so it understands different
majors, transferable skills and career paths.

## Technologies Used

Frontend:

- React
- Vite
- Tailwind CSS

Backend:

- Python
- FastAPI
- Uvicorn
- SQLite
- Scikit-learn
- Groq API

## Running Searchly

Open the backend folder:

    cd searchly-backend

Install the required packages:

    python -m pip install -r requirements.txt

Start the backend:

    uvicorn main:app --reload --host 0.0.0.0 --port 8000

Open another terminal and enter the frontend folder:

    cd frontend

Install the frontend dependencies:

    npm install

Start the frontend:

    npm run dev -- --host 0.0.0.0

The frontend normally runs on port 5173.

The AI features require a Groq API key stored as an
environment variable named GROQ_API_KEY.

Do not upload API keys to GitHub.

## Testing

From the searchly-backend folder, run:

    python -m unittest discover -s tests -v

The tests check entry-level classification, experience
requirements, industry categories and job diversity.

## Future Improvements

- More job sources across different industries
- Local and hybrid job opportunities
- Improved resume-based recommendations
- AI career discovery
- Better job matching
- User registration and login
- Individual user dashboards
- Mobile friendly application
- Online deployment

## Project Goal

Our goal is to create a platform where college graduates can
find opportunities, understand their qualifications, improve
their resumes and track their applications without needing
to use several different websites.