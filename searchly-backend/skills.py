
import re

from html import unescape


SKILL_GROUPS = {

    "Technology": {
        "Python": r"python",
        "SQL": r"sql",
        "Java": r"java",
        "JavaScript": r"javascript",
        "TypeScript": r"typescript",
        "C++": r"c\+\+",
        "C#": r"c#",
        "React": r"react(?:\.js)?",
        "Node.js": r"node(?:\.js|js)",
        "HTML": r"html",
        "CSS": r"css",
        "Git": r"git",
        "Docker": r"docker",
        "Kubernetes": r"kubernetes",
        "AWS": r"aws|amazon web services",
        "Azure": r"azure",
        "Linux": r"linux",
        "FastAPI": r"fastapi",
        "Django": r"django",
        "Flask": r"flask",
        "PostgreSQL": r"postgres(?:ql)?",
        "MongoDB": r"mongodb",
        "TensorFlow": r"tensorflow",
        "PyTorch": r"pytorch",
        "Pandas": r"pandas",
        "NumPy": r"numpy",
        "Machine Learning": r"machine learning",
        "REST APIs": r"rest(?:ful)?\s+apis?",
        "Cybersecurity": r"cybersecurity|cyber security",
        "Network Administration": r"network administration",
        "Technical Support": r"technical support|it support",
        "Software Testing": r"software testing|automated testing",
        "Database Management": r"database management"
    },

    "Data and Research": {
        "Excel": r"(?:microsoft\s+|ms\s+)?excel",
        "Tableau": r"tableau",
        "Power BI": r"power\s*bi",
        "SPSS": r"spss",
        "SAS": r"sas",
        "MATLAB": r"matlab",
        "Data Analysis": r"data analysis|data analytics|analy[sz]ed data",
        "Data Visualization": r"data visualization|data visualisation",
        "Statistical Analysis": r"statistical analysis|statistical modeling",
        "Research": r"research assistant|research methods|conducted research|research project|research experience",
        "Literature Review": r"literature reviews?",
        "Survey Design": r"survey design|designed surveys",
        "Qualitative Research": r"qualitative research",
        "Quantitative Research": r"quantitative research",
        "Data Collection": r"data collection|collected data",
        "Data Entry": r"data entry|entered (?:customer|financial|student) data",
        "Report Writing": r"report writing|prepared reports|wrote reports"
    },

    "Finance and Accounting": {
        "Accounting": r"accounting",
        "Bookkeeping": r"bookkeeping|bookkeeper",
        "QuickBooks": r"quickbooks",
        "Financial Reporting": r"financial reporting|financial statements",
        "Financial Analysis": r"financial analysis",
        "Budgeting": r"budgeting|budget management",
        "Account Reconciliation": r"account reconciliation|reconciled accounts|bank reconciliation",
        "Accounts Payable": r"accounts payable",
        "Accounts Receivable": r"accounts receivable",
        "Auditing": r"auditing|audit procedures",
        "Tax Preparation": r"tax preparation|prepared tax returns",
        "Payroll": r"payroll",
        "Financial Modeling": r"financial modeling",
        "Risk Management": r"risk management",
        "Cash Handling": r"cash handling|cashier|cash register",
        "GAAP": r"gaap|generally accepted accounting principles",
        "SAP": r"sap",
        "Financial Forecasting": r"financial forecasting"
    },

    "Healthcare and Science": {
        "Laboratory Techniques": r"laboratory techniques|lab techniques",
        "Laboratory Safety": r"laboratory safety|lab safety",
        "Microscopy": r"microscopy|microscope",
        "Pipetting": r"pipetting|micropipettes?",
        "PCR": r"pcr|polymerase chain reaction",
        "Gel Electrophoresis": r"gel electrophoresis",
        "Cell Culture": r"cell culture",
        "Chromatography": r"chromatography",
        "Specimen Collection": r"specimen collection",
        "Clinical Research": r"clinical research",
        "Patient Care": r"patient care|assisted patients",
        "Medical Terminology": r"medical terminology",
        "Electronic Health Records": r"electronic health records?|ehr|emr",
        "HIPAA": r"hipaa",
        "Infection Control": r"infection control",
        "Public Health": r"public health program\w*|public health research",
        "Health Education": r"health education",
        "Epidemiology": r"epidemiological analysis|epidemiological research",
        "Vital Signs": r"vital signs",
        "Medical Coding": r"medical coding|icd-10"
    },

    "Education": {
        "Tutoring": r"tutor(?:ed|ing|s)?|peer tutor",
        "Teaching Assistance": r"teacher'?s?\s+aide|teaching assistant|classroom assistant|assisted (?:the )?teacher",
        "Lesson Planning": r"lesson planning|lesson plans",
        "Classroom Management": r"classroom management",
        "Curriculum Development": r"curriculum development",
        "Student Assessment": r"student assessment|assessed students",
        "Instructional Design": r"instructional design",
        "Special Education Support": r"special education support|special education assistant",
        "Learning Management Systems": r"learning management systems?|canvas lms",
        "Differentiated Instruction": r"differentiated instruction"
    },

    "Engineering": {
        "AutoCAD": r"autocad",
        "SolidWorks": r"solidworks",
        "Revit": r"revit",
        "CAD": r"computer aided design|computer-aided design|cad",
        "Circuit Design": r"circuit design",
        "Technical Drawing": r"technical drawing",
        "Mechanical Design": r"mechanical design",
        "Prototyping": r"prototyping|built prototypes",
        "Quality Control": r"quality control",
        "Quality Assurance": r"quality assurance",
        "Lean Manufacturing": r"lean manufacturing",
        "Six Sigma": r"six sigma",
        "GIS": r"gis|geographic information systems?",
        "Environmental Sampling": r"environmental sampling"
    },

    "Business and Operations": {
        "Project Management": r"project management|managed projects|project coordinator",
        "Operations Management": r"operations management",
        "Supply Chain Management": r"supply chain management",
        "Inventory Management": r"inventory management|inventory tracking|stock(?:ed|ing) (?:shelves|products|merchandise)",
        "Logistics": r"logistics",
        "Procurement": r"procurement|purchasing",
        "Scheduling": r"scheduling|managed schedules|scheduled appointments",
        "Process Improvement": r"process improvement",
        "Business Analysis": r"business analysis",
        "Microsoft Office": r"microsoft office|ms office",
        "Google Workspace": r"google workspace|google docs|google sheets",
        "Salesforce": r"salesforce",
        "CRM": r"crm|customer relationship management",
        "Record Keeping": r"record keeping|recordkeeping|maintained records",
        "Food Preparation": r"food preparation|prepared (?:food|meals)|food safety"
    },

    "Human Resources and Legal": {
        "Recruiting": r"recruiting|recruitment",
        "Onboarding": r"onboarding",
        "Employee Relations": r"employee relations",
        "HRIS": r"hris|human resource information systems?",
        "Benefits Administration": r"benefits administration",
        "Legal Research": r"legal research",
        "Legal Writing": r"legal writing",
        "Contract Review": r"contract review",
        "Regulatory Compliance": r"regulatory compliance",
        "Policy Analysis": r"policy analysis",
        "Case Management": r"case management"
    },

    "Marketing and Communications": {
        "Digital Marketing": r"digital marketing",
        "Social Media Management": r"social media management|managed social media",
        "Content Creation": r"content creation|created content",
        "Copywriting": r"copywriting",
        "Editing": r"proofreading|copy editing|edited articles",
        "SEO": r"seo|search engine optimization",
        "Google Analytics": r"google analytics",
        "Market Research": r"market research",
        "Public Relations": r"public relations",
        "Graphic Design": r"graphic design",
        "Adobe Photoshop": r"photoshop",
        "Adobe Illustrator": r"adobe illustrator",
        "Canva": r"canva",
        "Video Editing": r"video editing",
        "Email Marketing": r"email marketing",
        "Grant Writing": r"grant writing"
    },

    "Transferable": {
        "Communication": r"communication skills?|written communication|verbal communication|communicated with|client communication",
        "Leadership": r"leadership|team leader|led a team|supervised (?:staff|employees|volunteers)",
        "Teamwork": r"teamwork|collaborat(?:ed|ion|ing)|worked with (?:a |the )?team",
        "Team Coordination": r"team coordinator|coordinated (?:a |the )?team",
        "Problem Solving": r"problem[ -]solving|troubleshooting|resolved (?:technical|customer|operational) issues",
        "Customer Service": r"customer service|customer support|assisted customers|handled customer (?:questions|complaints|inquiries)",
        "Sales": r"sales associate|sales representative|sales experience|sold products",
        "Time Management": r"time management",
        "Conflict Resolution": r"conflict resolution",
        "Critical Thinking": r"critical thinking",
        "Attention to Detail": r"attention to detail",
        "Public Speaking": r"public speaking|delivered presentations|presented to (?:an )?audience",
        "Mentoring": r"mentor(?:ed|ing)?|peer mentoring",
        "Negotiation": r"negotiation|negotiated",
        "Event Planning": r"event planning|organized events|planned events",
        "Community Outreach": r"community outreach",
        "Volunteering": r"volunteer(?:ed|ing|s)?|community service",
        "Organization": r"organizational skills",
        "Training": r"trained (?:staff|employees|new hires|students)"
    }
}


# Use the same skill names for resumes and jobs
SKILL_PATTERNS = {
    name: re.compile(
        r"(?<!\w)(?:" + pattern + r")(?!\w)",
        re.I
    )
    for group in SKILL_GROUPS.values()
    for name, pattern in group.items()
}


def clean_text(text):

    text = re.sub(
        r"<[^>]+>",
        " ",
        text or ""
    )

    return unescape(text)


def extract_skills(description):

    text = clean_text(description)

    return [
        name
        for name, pattern in SKILL_PATTERNS.items()
        if pattern.search(text)
    ]


def skill_group(name):

    for group, items in SKILL_GROUPS.items():

        if name in items:
            return group

    return "Other"


def skill_evidence(text):

    lines = [
        re.sub(r"\s+", " ", line).strip()
        for line in clean_text(text).splitlines()
        if line.strip()
    ]

    evidence = {}

    for name, pattern in SKILL_PATTERNS.items():

        for line in lines:

            match = pattern.search(line)

            if match:

                if len(line) <= 240:
                    evidence[name] = line
                else:
                    start = max(0, match.start() - 80)
                    end = min(len(line), match.end() + 80)
                    evidence[name] = line[start:end]

                break

    return evidence
