USER_SKILLS = [
    "laravel",
    "php",
    "angular",
    "nuxt",
    "javascript",
    "python",
    "mysql",
    "saas",
    "ai",
    "wordpress",
    "woocommerce",
    "rest api",
    "full stack",
    "livewire",
    "vue",
    "automation",
]

SOFTWARE_TERMS = [
    "software",
    "developer",
    "programmer",
    "engineer",
    "full stack",
    "website",
    "web app",
    "app",
    "laravel",
    "php",
    "python",
    "javascript",
    "wordpress",
    "coder",
    "coding",
    "it help",
    "it task",
    "it support",
    "build me",
    "build a",
]

HIRING_SIGNALS = [
    "looking for a developer",
    "looking for developer",
    "looking for a programmer",
    "looking for a freelancer",
    "looking for freelance",
    "need a developer",
    "need a programmer",
    "need a freelancer",
    "need a software",
    "need an engineer",
    "need someone to",
    "need help with",
    "want to hire",
    "trying to hire",
    "seeking a developer",
    "seeking freelancer",
    "anyone know a developer",
    "anyone recommend a developer",
    "recommend a developer",
    "hire a developer",
    "hire a programmer",
    "hire a freelancer",
    "looking to hire",
    "need a website",
    "need a web",
    "need an app",
    "build my website",
    "build a website",
    "build an app",
]

JOB_SEEKER_SIGNALS = [
    "for hire",
    "open to work",
    "looking for work",
    "looking for a job",
    "available for work",
    "seeking work",
    "seeking opportunities",
    "hire me",
    "i am a developer",
    "i'm a developer",
    "i am a software engineer",
    "portfolio",
]

JUNK_DOMAINS = [
    "pornhub",
    "xvideos",
    "xhamster",
    "onlyfans",
    "litv.tv",
    "omegle",
    "wikipedia.org",
    "chrome.google",
    "microsoft.com",
]

COMPANY_PAGE_HINTS = [
    "/jobs/",
    "/job/",
    "/company/",
    "/careers",
    "jobsdb",
    "indeed.com",
    "seek.com",
    "glassdoor",
    "recruit",
    "we're hiring for our team",
    "join our team",
]

SOCIAL_QUERIES = [
    {
        "platform": "LinkedIn",
        "query": 'site:linkedin.com/posts ("Saudi Arabia" OR Riyadh OR Jeddah OR KSA) ("looking for a developer" OR "need a developer" OR "need a programmer" OR "hire a freelancer")',
    },
    {
        "platform": "LinkedIn",
        "query": 'site:linkedin.com/in ("Saudi Arabia" OR Riyadh) ("looking for a developer" OR "need a programmer" OR "need a website" OR "hiring a freelancer")',
    },
    {
        "platform": "LinkedIn",
        "query": 'site:linkedin.com ("Saudi Arabia" OR KSA) ("anyone recommend a developer" OR "need someone to build" OR "looking to hire a developer")',
    },
    {
        "platform": "X",
        "query": 'site:x.com ("Saudi Arabia" OR Riyadh OR Jeddah) ("need a developer" OR "looking for a developer" OR "need a programmer")',
    },
    {
        "platform": "X",
        "query": 'site:twitter.com ("Saudi Arabia" OR KSA) ("need a developer" OR "looking for a developer" OR "need a website")',
    },
    {
        "platform": "Facebook",
        "query": 'site:facebook.com ("Saudi Arabia" OR Riyadh) ("looking for a developer" OR "need a programmer" OR "need a website")',
    },
    {
        "platform": "Threads",
        "query": 'site:threads.net ("Saudi Arabia" OR Riyadh) ("developer" OR "programmer") ("need" OR "looking for" OR "hire")',
    },
]

REDDIT_QUERIES = [
    ("forhire", 'saudi (hiring OR "looking for" OR need) (developer OR programmer OR website OR freelancer)'),
    ("HireAProgrammer", "saudi arabia OR riyadh"),
    ("cscareerquestions", 'saudi (developer OR programmer OR website) (need OR "looking for" OR hire)'),
]

HN_SEEKING_QUERY = "SEEKING FREELANCER Saudi OR Riyadh OR KSA"
USER_AGENT = (
    "KSAJobFinder/1.0 (+personal outreach for software engineering work; "
    "hello@mubashirhussain.com)"
)
REQUEST_GAP_SECONDS = 0.7
MAX_AGE_DAYS = 7
