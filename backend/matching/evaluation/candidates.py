"""Fictional candidate profiles used only for the offline matching evaluation.

None of these people exist. They are not saved to the database: the
evaluation builds unsaved CandidateProfile objects from them.

Fields
------
profile      -- the same fields a real candidate fills in on RoleRadius.
               Some profiles deliberately leave fields empty (no salary,
               no location, no job types) to test how the engine handles
               missing data.
primary      -- job categories this person is looking for (label input only).
related      -- categories that would be a partial fit (label input only).
relocate     -- whether they would move city for a non-remote job
               (label input only; RoleRadius itself never sees this).

The "label input only" fields are what a careers adviser would know about
the person. The engine never reads them; they are used to build the
relevance labels in labels.py.
"""

CANDIDATES = [
    # -- Software, data, DevOps ------------------------------------------------
    {
        'key': 'graduate-python',
        'profile': {
            'headline': 'Computer Science graduate | Python and web',
            'bio': 'First-class BSc Computer Science. Final-year project in Django. Looking for a first developer role.',
            'skills': ['Python', 'JavaScript', 'Git', 'Django', 'SQL'],
            'experience_years': 0, 'location': 'London, UK',
            'desired_job_types': ['full_time', 'internship'],
            'desired_salary_min': 28000, 'desired_salary_max': 40000,
        },
        'primary': ['Software Engineering'], 'related': ['Data Science', 'Healthcare Technology'],
        'relocate': True,
    },
    {
        'key': 'senior-fullstack',
        'profile': {
            'headline': 'Senior full-stack engineer | React, TypeScript, Django',
            'bio': 'Seven years building SaaS products end to end. Led a team of four. Enjoys clean APIs and accessible UIs.',
            'skills': ['React', 'TypeScript', 'Python', 'Django', 'PostgreSQL', 'Docker', 'REST APIs'],
            'experience_years': 7, 'location': 'London, UK',
            'desired_job_types': ['full_time'],
            'desired_salary_min': 70000, 'desired_salary_max': 95000,
        },
        'primary': ['Software Engineering'], 'related': ['Healthcare Technology', 'Finance & Fintech', 'Retail & E-commerce'],
        'relocate': False,
    },
    {
        'key': 'frontend-remote',
        'profile': {
            'headline': 'Frontend developer | React and accessibility',
            'bio': 'Three years building responsive React interfaces with a focus on WCAG and performance. Prefers remote work.',
            'skills': ['React', 'JavaScript', 'TypeScript', 'CSS', 'Tailwind CSS', 'Accessibility'],
            'experience_years': 3, 'location': 'Leeds, UK',
            'desired_job_types': ['full_time', 'freelance'],
            'desired_salary_min': 45000, 'desired_salary_max': 65000,
        },
        'primary': ['Software Engineering'], 'related': ['Design & UX', 'Retail & E-commerce'],
        'relocate': False,
    },
    {
        'key': 'data-scientist-mid',
        'profile': {
            'headline': 'Data scientist | machine learning and NLP',
            'bio': 'MSc Data Science, three years building predictive models and text classifiers in Python.',
            'skills': ['Python', 'Machine Learning', 'scikit-learn', 'NLP', 'SQL', 'Pandas'],
            'experience_years': 3, 'location': 'Manchester, UK',
            'desired_job_types': ['full_time'],
            'desired_salary_min': 50000, 'desired_salary_max': 70000,
        },
        'primary': ['Data Science'], 'related': ['Healthcare Technology', 'Finance & Fintech'],
        'relocate': False,
    },
    {
        'key': 'ml-engineer-senior',
        'profile': {
            'headline': 'Senior ML engineer | deep learning in production',
            'bio': 'Six years training and deploying deep learning models. PyTorch, MLOps, computer vision and language models.',
            'skills': ['Python', 'PyTorch', 'Deep Learning', 'Computer Vision', 'MLflow', 'Docker', 'Machine Learning'],
            'experience_years': 6, 'location': '',
            'desired_job_types': [],
            'desired_salary_min': None, 'desired_salary_max': None,
        },
        'primary': ['Data Science'], 'related': ['Healthcare Technology', 'Software Engineering'],
        'relocate': True,
    },
    {
        'key': 'data-analyst-junior',
        'profile': {
            'headline': 'Junior data analyst | SQL and dashboards',
            'bio': 'Maths graduate with one year analysing sales data. Builds dashboards and reports for managers.',
            'skills': ['SQL', 'Excel', 'Tableau', 'Python', 'Data Visualisation', 'Statistics'],
            'experience_years': 1, 'location': 'Birmingham, UK',
            'desired_job_types': ['full_time', 'internship'],
            'desired_salary_min': 25000, 'desired_salary_max': 35000,
        },
        'primary': ['Data Science'], 'related': ['Healthcare Technology', 'Retail & E-commerce', 'Marketing'],
        'relocate': False,
    },
    {
        'key': 'devops-mid',
        'profile': {
            'headline': 'DevOps engineer | AWS, Kubernetes, Terraform',
            'bio': 'Four years automating cloud infrastructure and CI/CD pipelines. AWS certified.',
            'skills': ['AWS', 'Kubernetes', 'Terraform', 'Docker', 'CI/CD', 'Linux', 'Python'],
            'experience_years': 4, 'location': 'London, UK',
            'desired_job_types': ['full_time', 'contract'],
            'desired_salary_min': 60000, 'desired_salary_max': 90000,
        },
        'primary': ['DevOps & Infrastructure'], 'related': ['Software Engineering'],
        'relocate': False,
    },
    {
        'key': 'ios-developer',
        'profile': {
            'headline': 'iOS developer | Swift and SwiftUI',
            'bio': 'Three years shipping native iPhone apps. SwiftUI, Core Data, offline sync.',
            'skills': ['Swift', 'SwiftUI', 'iOS', 'Xcode', 'UIKit'],
            'experience_years': 3, 'location': 'London, UK',
            'desired_job_types': ['full_time'],
            'desired_salary_min': 55000, 'desired_salary_max': 75000,
        },
        'primary': ['Mobile Development'], 'related': ['Software Engineering', 'Gaming'],
        'relocate': False,
    },
    {
        'key': 'game-developer',
        'profile': {
            'headline': 'Game developer | Unity and C#',
            'bio': 'Two years making mobile and PC games. Gameplay programming, shaders and performance tuning.',
            'skills': ['Unity', 'C#', 'Game Development', 'C++', '3D Graphics'],
            'experience_years': 2, 'location': 'Guildford, UK',
            'desired_job_types': ['full_time'],
            'desired_salary_min': 32000, 'desired_salary_max': 50000,
        },
        'primary': ['Gaming'], 'related': ['Software Engineering', 'Mobile Development'],
        'relocate': True,
    },
    # -- Finance, health, education ------------------------------------------------
    {
        'key': 'quant-developer',
        'profile': {
            'headline': 'Quantitative developer | Python and C++',
            'bio': 'Six years building pricing and risk systems at an investment bank. Strong maths background.',
            'skills': ['Python', 'C++', 'NumPy', 'Finance', 'Risk Modelling'],
            'experience_years': 6, 'location': 'London, UK',
            'desired_job_types': ['full_time'],
            'desired_salary_min': 90000, 'desired_salary_max': 130000,
        },
        'primary': ['Finance & Fintech'], 'related': ['Software Engineering', 'Data Science'],
        'relocate': False,
    },
    {
        'key': 'compliance-officer',
        'profile': {
            'headline': 'Compliance officer | FCA regulation',
            'bio': 'Eight years in financial services compliance. Regulatory reporting, risk frameworks and audits.',
            'skills': ['Compliance', 'FCA Regulation', 'Risk Management', 'Financial Services', 'Reporting'],
            'experience_years': 8, 'location': 'Manchester, UK',
            'desired_job_types': ['full_time', 'freelance', 'contract'],
            'desired_salary_min': None, 'desired_salary_max': None,
        },
        'primary': ['Finance & Fintech'], 'related': ['Legal Services'],
        'relocate': False,
    },
    {
        'key': 'health-informatics',
        'profile': {
            'headline': 'Health informatics analyst | NHS data',
            'bio': 'Three years analysing patient pathways for an NHS trust. SQL, R and clinical coding.',
            'skills': ['SQL', 'R', 'Health Informatics', 'Python', 'NHS', 'Data Visualisation'],
            'experience_years': 3, 'location': 'Birmingham, UK',
            'desired_job_types': ['full_time'],
            'desired_salary_min': 38000, 'desired_salary_max': 55000,
        },
        'primary': ['Healthcare Technology'], 'related': ['Data Science', 'Charity & Non-profit'],
        'relocate': False,
    },
    {
        'key': 'edtech-teacher',
        'profile': {
            'headline': 'Teacher moving into EdTech | curriculum design',
            'bio': 'Five years teaching secondary maths. Designs online courses and learning materials.',
            'skills': ['Curriculum Design', 'Teaching', 'Instructional Design', 'E-learning', 'Communication'],
            'experience_years': 5, 'location': 'Cambridge, UK',
            'desired_job_types': ['full_time', 'part_time'],
            'desired_salary_min': 35000, 'desired_salary_max': 50000,
        },
        'primary': ['Education Technology'], 'related': ['Charity & Non-profit', 'Media & Journalism'],
        'relocate': False,
    },
    # -- Creative, marketing, media ------------------------------------------------
    {
        'key': 'ux-designer-senior',
        'profile': {
            'headline': 'Senior UX designer | research and design systems',
            'bio': 'Six years leading UX for web and mobile products. Runs user research and builds Figma design systems.',
            'skills': ['Figma', 'UX Research', 'Prototyping', 'Design Systems', 'User Testing', 'Accessibility'],
            'experience_years': 6, 'location': 'Bristol, UK',
            'desired_job_types': ['full_time'],
            'desired_salary_min': 55000, 'desired_salary_max': 75000,
        },
        'primary': ['Design & UX'], 'related': ['Marketing', 'Software Engineering'],
        'relocate': False,
    },
    {
        'key': 'graphic-designer',
        'profile': {
            'headline': 'Graphic and brand designer',
            'bio': 'Three years creating logos, brand identities and campaign artwork for small businesses.',
            'skills': ['Brand Design', 'Adobe Illustrator', 'Adobe Photoshop', 'Typography', 'Figma'],
            'experience_years': 3, 'location': 'Bristol, UK',
            'desired_job_types': ['full_time', 'freelance'],
            'desired_salary_min': 30000, 'desired_salary_max': 45000,
        },
        'primary': ['Design & UX'], 'related': ['Marketing', 'Media & Journalism'],
        'relocate': False,
    },
    {
        'key': 'digital-marketer',
        'profile': {
            'headline': 'Digital marketing executive | SEO and social',
            'bio': 'Two years running paid social, SEO and email campaigns. Google Analytics certified.',
            'skills': ['SEO', 'Google Analytics', 'Social Media', 'Content Marketing', 'Email Marketing'],
            'experience_years': 2, 'location': 'London, UK',
            'desired_job_types': ['full_time'],
            'desired_salary_min': 28000, 'desired_salary_max': 40000,
        },
        'primary': ['Marketing'], 'related': ['Media & Journalism', 'Retail & E-commerce'],
        'relocate': False,
    },
    {
        'key': 'journalist',
        'profile': {
            'headline': 'Journalist and podcast producer',
            'bio': 'Four years reporting and producing audio documentaries. Interviewing, editing and fact-checking.',
            'skills': ['Journalism', 'Podcast Production', 'Audio Editing', 'Writing', 'Research'],
            'experience_years': 4, 'location': 'Glasgow, UK',
            'desired_job_types': ['full_time', 'freelance'],
            'desired_salary_min': None, 'desired_salary_max': None,
        },
        'primary': ['Media & Journalism'], 'related': ['Marketing', 'Charity & Non-profit'],
        'relocate': False,
    },
    # -- Other sectors ---------------------------------------------------------------
    {
        'key': 'solicitor',
        'profile': {
            'headline': 'Commercial solicitor',
            'bio': 'Five years post-qualification experience in commercial contracts and corporate transactions.',
            'skills': ['Commercial Law', 'Contract Drafting', 'Legal Research', 'Negotiation', 'Corporate Law'],
            'experience_years': 5, 'location': 'London, UK',
            'desired_job_types': ['full_time'],
            'desired_salary_min': 65000, 'desired_salary_max': 90000,
        },
        'primary': ['Legal Services'], 'related': ['Finance & Fintech'],
        'relocate': False,
    },
    {
        'key': 'architect',
        'profile': {
            'headline': 'Architect | sustainable buildings',
            'bio': 'RIBA Part 3 qualified architect with four years designing low-carbon residential schemes.',
            'skills': ['AutoCAD', 'Revit', 'Sustainable Design', 'Architecture', 'BIM'],
            'experience_years': 4, 'location': 'London, UK',
            'desired_job_types': ['full_time'],
            'desired_salary_min': 40000, 'desired_salary_max': 58000,
        },
        'primary': ['Architecture & Construction'], 'related': ['Sustainability'],
        'relocate': False,
    },
    {
        'key': 'hotel-manager',
        'profile': {
            'headline': 'Hotel operations manager',
            'bio': 'Ten years in luxury hospitality. Front office, guest experience and team leadership.',
            'skills': ['Hospitality Management', 'Guest Relations', 'Team Leadership', 'Operations', 'Customer Service'],
            'experience_years': 10, 'location': 'London, UK',
            'desired_job_types': ['full_time'],
            'desired_salary_min': 45000, 'desired_salary_max': 65000,
        },
        'primary': ['Hospitality & Tourism'], 'related': ['Retail & E-commerce'],
        'relocate': True,
    },
    {
        'key': 'retail-assistant',
        'profile': {
            'headline': 'Retail sales assistant',
            'bio': 'One year on the shop floor. Customer service, stock and tills. Studying part time.',
            'skills': ['Customer Service', 'Sales', 'Stock Management', 'Communication'],
            'experience_years': 1, 'location': 'Leeds, UK',
            'desired_job_types': ['part_time'],
            'desired_salary_min': None, 'desired_salary_max': None,
        },
        'primary': ['Retail & E-commerce'], 'related': ['Hospitality & Tourism'],
        'relocate': False,
    },
    {
        'key': 'sustainability-analyst',
        'profile': {
            'headline': 'Sustainability analyst | carbon reporting',
            'bio': 'Three years producing ESG and carbon footprint reports for clients in energy and property.',
            'skills': ['Carbon Accounting', 'ESG Reporting', 'Sustainability', 'Data Analysis', 'Excel'],
            'experience_years': 3, 'location': 'Edinburgh, UK',
            'desired_job_types': ['full_time'],
            'desired_salary_min': 35000, 'desired_salary_max': 50000,
        },
        'primary': ['Sustainability'], 'related': ['Architecture & Construction', 'Charity & Non-profit'],
        'relocate': False,
    },
    {
        'key': 'charity-fundraiser',
        'profile': {
            'headline': 'Charity fundraiser and volunteer coordinator',
            'bio': 'Four years running fundraising events and supporting young volunteers in the community.',
            'skills': ['Fundraising', 'Volunteer Management', 'Event Planning', 'Community Engagement', 'Communication'],
            'experience_years': 4, 'location': 'London, UK',
            'desired_job_types': ['full_time', 'part_time'],
            'desired_salary_min': 26000, 'desired_salary_max': 36000,
        },
        'primary': ['Charity & Non-profit'], 'related': ['Marketing', 'Education Technology'],
        'relocate': False,
    },
    {
        'key': 'sparse-profile',
        'profile': {
            'headline': 'Developer',
            'bio': '',
            'skills': ['Python'],
            'experience_years': 2, 'location': '',
            'desired_job_types': [],
            'desired_salary_min': None, 'desired_salary_max': None,
        },
        'primary': ['Software Engineering'], 'related': ['Data Science'],
        'relocate': True,
    },
]
