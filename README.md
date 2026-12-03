
# Searchly

**Morgan State University**  
**Department of Computer Science**  
**COSC 490 – Senior Project**  
**Fall 2026**


## Live Application

**Website:** https://searchly-production-d2a5c4d0.up.railway.app

Searchly is deployed on Railway and can be accessed
through a web browser without installing any software.

Users can create an account using a valid email address
and receive a verification code through Brevo.

The hosted application uses a React frontend, a Caddy
reverse proxy and a FastAPI backend. API credentials
are configured securely on the backend server.

Users accessing the hosted application do not need
their own API keys or GitHub Codespaces.

The installation instructions below are intended
for developers running Searchly locally.

The hosted application is currently running on a
Railway trial and is subject to hosting and API
usage limits.

## 1. Abstract

Searchly is a web application designed mainly for college students and recent graduates entering the workforce. The application can also be used by other job seekers looking for opportunities that match their education, skills and experience.

Our goal is to simplify the job search process by combining live job listings, artificial intelligence, resume analysis, career recommendations and application tracking into one platform. Rather than requiring users to search through multiple websites individually, Searchly provides a centralized platform where users can discover opportunities, understand their qualifications and prepare for job applications.

## 2. Introduction

Finding a job after graduation can be difficult, especially for students who are unsure what positions they qualify for with their degree. Many job search platforms require users to already know the job titles they are interested in.

Searchly addresses this problem by analyzing a user's resume, identifying relevant skills and recommending career paths based on their background. Users can explore opportunities across different industries rather than being limited to one specific job title.

The application also provides tools for improving resumes, preparing for interviews and tracking applications.

## 3. Features

### 3.1 Job Search

- Live job listings from multiple providers.
- Entry-level, internship and graduate job discovery.
- Remote, hybrid and on-site job search.
- Location, salary, experience and employment type filters.
- Job requirement and skill extraction.
- Saved jobs and saved searches.
- Direct links to employer application websites.

Searchly integrates with the following job providers:

- Adzuna [1]
- Jooble [2]
- USAJOBS [3]
- Remotive [4]
- Himalayas [5]
- SerpApi [6]

Job availability depends on the selected filters, provider availability and API usage limits.

### 3.2 AI Career Recommendations

Searchly uses artificial intelligence to analyze a user's education, skills and employment experience.

The career recommendation system can:

- Identify technical and transferable skills.
- Recommend up to eight relevant career paths.
- Retrieve personalized job recommendations.
- Explain why a career path may match a user's background.
- Compare user qualifications with job requirements.
- Identify missing or recommended skills.
- Retrieve up to 100 matching jobs, depending on availability.
- Display additional results through a Load More option.

Successful personalized recommendations are cached within the user's account to reduce unnecessary API requests and improve reliability.

### 3.3 Resume Analysis and Builder

Users can upload resumes in PDF or Word format for analysis.

The application identifies relevant experience, education and skills from the resume. This information can then be used for personalized job recommendations.

Resume tools include:

- Resume upload and analysis.
- Identification of technical and transferable skills.
- Resume comparison with job descriptions.
- Suggestions for improving resumes.
- AI-assisted resume generation.
- Editable resume content.
- Word document downloads.
- Cover letter assistance.

Users should review AI-generated content before submitting it to employers.

### 3.4 Application Assistant

The application assistant helps users prepare for specific job opportunities.

Available tools include:

- Job qualification analysis.
- Identification of relevant skills and missing requirements.
- Resume tailoring assistance.
- Cover letter generation.
- Interview preparation questions.
- AI-assisted interview feedback.

Searchly directs users to the original application website to complete and submit their applications. The application does not automatically submit applications to employers.

### 3.5 User Authentication

Searchly supports individual user accounts.

Authentication features include:

- User registration.
- User login and logout.
- Email verification using six-digit verification codes.
- Password recovery through email.
- Password hashing.
- Session-based authentication.
- Account-specific data storage.

Brevo is used to deliver verification and password recovery emails [7].

Each user has separate saved resumes, career preferences, saved jobs and application records.

### 3.6 Application Tracking

Users can keep track of their job applications through the My Applications page.

The application tracking system allows users to:

- Save job opportunities.
- Record job applications.
- Update application statuses.
- Organize application records.
- View application statistics and progress through a dashboard.

Application information is stored in SQLite and associated with the user's account.

### 3.7 User Interface

The Searchly interface is designed to provide an accessible and responsive experience across different screen sizes.

Interface features include:

- Light mode.
- Dark mode.
- System appearance mode.
- Account settings.
- Saved career preferences.
- Responsive job cards.
- Loading indicators.
- Personalized homepage recommendations.
- Mobile-friendly navigation.

Appearance preferences are saved on the user's device.

### 3.8 Progressive Web Application

Searchly includes Progressive Web App (PWA) support, allowing users to install the application on supported computers and mobile devices [8].

PWA features include:

- Searchly application icon.
- Install application option.
- Standalone application window.
- Offline connection screen.
- Support for compatible desktop and mobile browsers.

An internet connection is still required for authentication, live job searches and artificial intelligence features.

## 4. System Architecture

Searchly uses a frontend and backend architecture.

The frontend provides the user interface and communicates with the backend through HTTP API requests.

The backend handles authentication, database operations, resume processing, job retrieval and artificial intelligence requests.

External job providers supply job listings, while Groq provides access to pretrained language models used for AI-assisted features [9].

### Architecture Overview

    User
      |
      v
    React Frontend
      |
      v
    FastAPI Backend
      |
      +-- Authentication and Email Verification
      +-- Job Search Providers
      +-- AI Career Recommendations
      +-- Resume Analysis
      +-- Application Assistant
      +-- SQLite Database

## 5. Technologies Used

| Technology | Purpose |
|------------|---------|
| Python | Backend development |
| FastAPI | REST API and backend services |
| Uvicorn | Backend application server |
| React | Frontend development |
| JavaScript | Frontend functionality |
| Vite | Frontend development and build tools |
| Tailwind CSS | User interface styling |
| SQLite | Account and application data storage |
| Scikit-learn | Text similarity and job matching |
| Groq | AI-powered analysis and recommendations |
| Brevo | Email verification and password recovery |
| GitHub | Source code management |
| GitHub Codespaces | Development environment |
| Service Workers | PWA offline connection handling |

The frontend was developed using React, Vite and Tailwind CSS [10–12]. The backend was developed using FastAPI and SQLite [13, 14].

## 6. Job Matching Methodology

Searchly uses a combination of traditional text matching and artificial intelligence.

TF-IDF and cosine similarity are used in the job matching system to compare relevant text, including user skills and job information [15].

The AI career recommendation system uses a pretrained language model through Groq to identify suitable career paths, evaluate qualifications and explain recommendations.

Searchly does not train its own large language model. Instead, it integrates existing AI services with job search and resume processing tools.

AI recommendations are intended to assist users in making career decisions. They do not guarantee that a user qualifies for a position or will receive an interview.

## 7. Installation and Setup

### 7.1 Prerequisites

Before running Searchly, install the following:

- Git
- Python 3.12 or another version compatible with requirements.txt
- Node.js 22 or a compatible version
- npm
- A modern web browser
- Internet connection

Searchly can also be opened and run using GitHub Codespaces.

### 7.2 Clone the Repository

Open a terminal and run:

    git clone https://github.com/Fortunatecoder01/Searchly.git
    cd Searchly

### 7.3 Backend Setup

Open the backend directory:

    cd searchly-backend

Create a Python virtual environment:

    python3 -m venv .venv

Activate the virtual environment on Linux or macOS:

    source .venv/bin/activate

For Windows PowerShell:

    .venv\Scripts\Activate.ps1

Install the required Python dependencies:

    python -m pip install --upgrade pip
    python -m pip install -r requirements.txt

### 7.4 Environment Variables

Searchly uses external services that require API credentials.

API credentials must be configured as environment variables or GitHub Codespaces secrets.

| Service | Configuration |
|---------|---------------|
| Groq | GROQ_API_KEY |
| Brevo | BREVO_API_KEY |
| Brevo verified sender | BREVO_SENDER_EMAIL |
| Email verification security | SEARCHLY_EMAIL_CODE_SECRET |
| Adzuna | Application ID and application key |
| Jooble | API key |
| USAJOBS | API key and registered email |
| SerpApi | SERPAPI_API_KEY |

Remotive and Himalayas provide public job API access, subject to their respective usage policies and limitations.

To check the exact environment variable names used by the installed backend, run the following from the searchly-backend directory:

    grep -RInE 'getenv\(|environ\[' auth ai jobs

On Linux or macOS, environment variables can be configured using the export command. For example:

    export GROQ_API_KEY="your-groq-api-key"
    export BREVO_API_KEY="your-brevo-api-key"
    export BREVO_SENDER_EMAIL="your-verified-sender-email"

Generate a unique email verification secret:

    export SEARCHLY_EMAIL_CODE_SECRET="$(python -c 'import secrets; print(secrets.token_hex(32))')"

Keep this secret consistent between server restarts.

When using GitHub Codespaces, these values should be added through Codespaces secrets.

The Brevo sender email must be verified and authorized to send transactional emails.

API credentials are not included in the public repository for security reasons. Developers running Searchly locally must supply their own credentials or obtain authorized test credentials from the project team.

Authentication requires a configured email verification service. AI features require Groq credentials. Some job providers also require their own API credentials.

### 7.5 Start the Backend

From the searchly-backend directory, run:

    python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000

The backend runs on port 8000.

The FastAPI API documentation is available locally at:

    http://localhost:8000/docs

Some API routes and documentation may require an authenticated session.

For local HTTP development only, if secure session cookies prevent login, set SEARCHLY_INSECURE_COOKIE=1 before starting the backend. This setting should not be used for public production deployment.

### 7.6 Frontend Setup

Open a second terminal from the project root:

    cd frontend

Install the frontend dependencies:

    npm ci

Start the frontend development server:

    npm run dev -- --host 0.0.0.0 --port 5173

Open the following address in a browser:

    http://localhost:5173

When using GitHub Codespaces, open the forwarded port 5173 from the Ports tab.

Both the frontend and backend must be running.

### 7.7 Production Build

To build the frontend:

    cd frontend
    npm run build

To preview the production build:

    npm run preview -- --host 0.0.0.0 --port 5173 --strictPort

The backend must remain running on port 8000.

The production preview can also be used to test PWA installation through localhost or a secure HTTPS Codespaces URL.

## 8. Using Searchly

After starting the application:

1. Register for an account using a valid email address.
2. Request and enter the email verification code.
3. Sign in to the application.
4. Upload a resume through the resume management section.
5. Analyze the resume to generate a career profile.
6. Explore personalized career paths and job recommendations.
7. Search for additional jobs using the available filters.
8. Save jobs that are relevant to your interests.
9. Use the application assistant to prepare for applications.
10. Visit the employer's website to complete an application.
11. Track application progress through My Applications.

Users can also change their appearance and career preferences through Account Settings.

## 9. Installing Searchly as an Application

Searchly can be installed through a compatible browser using its PWA functionality.

### Desktop

Open the production preview in Chrome or another supported browser and select the Install App option when available.

### Android

Open Searchly in Chrome and select Install App or Add to Home Screen from the browser menu.

### iPhone

Open Searchly in Safari, select Share and choose Add to Home Screen.

The installed application requires access to a running Searchly backend.

PWA installation does not replace the need for server hosting.

## 10. Project Structure

    Searchly/
    |
    |-- frontend/
    |   |-- public/
    |   |-- src/
    |   |   |-- assets/
    |   |   |-- components/
    |   |   |-- pages/
    |   |   |-- services/
    |   |   |-- router/
    |   |   |-- styles/
    |   |-- package.json
    |   |-- package-lock.json
    |   |-- vite.config.js
    |
    |-- searchly-backend/
    |   |-- ai/
    |   |-- auth/
    |   |-- data/
    |   |-- jobs/
    |   |-- resume/
    |   |-- tests/
    |   |-- main.py
    |   |-- requirements.txt
    |
    |-- README.md
    |-- .gitignore

## 11. Database and Security

Searchly uses SQLite to store application and account information.

User passwords are hashed rather than stored as plain text. Authentication sessions are managed through the backend.

Account-specific storage is used to separate saved resumes, application records, career preferences and saved jobs.

The backend creates the necessary database files during application initialization and account creation.

API keys, private databases, uploaded resumes and other sensitive account information should not be committed to GitHub.

Resume information may be sent to Groq when users request AI-assisted analysis. Users should avoid uploading unnecessary sensitive personal information.

Additional security testing and production configuration are recommended before making Searchly publicly available.

## 12. Testing

The project uses several testing approaches:

- Backend import and API validation.
- Frontend production build validation.
- Individual job provider testing.
- Job search and filtering tests.
- Resume upload and analysis tests.
- User registration and authentication tests.
- Email verification tests.
- Account data persistence tests.
- Personalized recommendation tests.
- User interface testing.

Available backend tests are located in the tests directory.

Frontend build validation can be performed using:

    cd frontend
    npm run build

The project should also be tested manually with valid API credentials because live results depend on external services.

## 13. Limitations

Searchly relies on third-party APIs to retrieve job listings and generate AI recommendations. Job availability, response times and recommendation quality may vary.

Some employers do not provide complete information about salaries, experience requirements or work arrangements.

Artificial intelligence may generate inaccurate recommendations or suggestions. Users are encouraged to review all generated content.

Searchly does not automatically submit job applications to external employers.

Public deployment also requires additional hosting, security configuration and compliance with job provider usage policies.

## 14. Future Work

Potential future improvements include:

- Long-term hosting and persistent database storage.
- Additional job providers.
- Improved job recommendation accuracy.
- Browser-based application autofill.
- Expanded interview preparation tools.
- Additional application tracking features.
- Improved accessibility.
- Further security and performance testing.

## 15. Conclusion

Searchly was developed to make the job search process easier for students, graduates and other individuals entering the workforce.

The application combines live job searches, personalized career recommendations, resume analysis, application assistance and application tracking into one platform.

By using information from a user's resume, Searchly helps users discover career opportunities that they may not have previously considered.

The project demonstrates the integration of frontend development, backend development, database management, external APIs and artificial intelligence within a single web application.

## 16. References

[1] Adzuna. n.d. Adzuna API Overview. Retrieved December 2, 2026 from https://developer.adzuna.com/overview

[2] Jooble. n.d. REST API Documentation. Retrieved December 2, 2026 from https://help.jooble.org/en/support/solutions/articles/60001448238-rest-api-documentation

[3] United States Office of Personnel Management. n.d. USAJOBS API Documentation. Retrieved December 2, 2026 from https://developer.usajobs.gov/

[4] Remotive. n.d. Remote Jobs Public API. Retrieved December 2, 2026 from https://github.com/remotive-com/remote-jobs-api

[5] Himalayas. n.d. Remote Jobs API. Retrieved December 2, 2026 from https://himalayas.app/api

[6] SerpApi. n.d. Google Jobs API. Retrieved December 2, 2026 from https://serpapi.com/google-jobs-api

[7] Brevo. n.d. Send a Transactional Email. Retrieved December 2, 2026 from https://developers.brevo.com/docs/send-a-transactional-email

[8] Mozilla. n.d. Progressive Web Apps. MDN Web Docs. Retrieved December 2, 2026 from https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps

[9] Groq. n.d. Groq API Documentation. Retrieved December 2, 2026 from https://console.groq.com/docs/overview

[10] React. n.d. React Documentation. Retrieved December 2, 2026 from https://react.dev/

[11] Vite. n.d. Vite Documentation. Retrieved December 2, 2026 from https://vite.dev/guide/

[12] Tailwind Labs. n.d. Tailwind CSS Documentation. Retrieved December 2, 2026 from https://tailwindcss.com/docs

[13] Sebastián Ramírez. n.d. FastAPI Documentation. Retrieved December 2, 2026 from https://fastapi.tiangolo.com/

[14] SQLite. n.d. SQLite Documentation. Retrieved December 2, 2026 from https://www.sqlite.org/docs.html

[15] Scikit-learn Developers. n.d. Feature Extraction and Cosine Similarity. Retrieved December 2, 2026 from https://scikit-learn.org/stable/modules/feature_extraction.html and https://scikit-learn.org/stable/modules/generated/sklearn.metrics.pairwise.cosine_similarity.html

[16] Python Software Foundation. n.d. Python Documentation. Retrieved December 2, 2026 from https://docs.python.org/3/

[17] GitHub. n.d. GitHub Codespaces Documentation. Retrieved December 2, 2026 from https://docs.github.com/en/codespaces
