"""Generate data/jobs.json (300 synthetic listings with industries so deal-breakers mean something)."""
import json
import random
from pathlib import Path

rnd = random.Random(7)
ROLES = {
    "Data Scientist": ["python", "statistics", "machine learning", "sql"],
    "Machine Learning Engineer": ["python", "pytorch", "llm", "docker"],
    "Data Analyst": ["sql", "excel", "tableau", "python"],
    "Backend Developer": ["python", "java", "postgresql", "apis"],
    "Frontend Developer": ["javascript", "react", "css", "typescript"],
    "DevOps Engineer": ["aws", "docker", "kubernetes", "linux"],
    "Product Manager": ["roadmap", "analytics", "research", "strategy"],
}
INDUSTRIES = ["fintech", "healthtech", "edtech", "ecommerce", "gambling", "crypto", "adtech", "defence", "logistics"]
CITIES = ["Bangalore", "Pune", "Hyderabad", "Mumbai", "Delhi"]
NAMES = ["Nova", "Zen", "Apex", "Orbit", "Pixel", "Quanta", "Lumen", "Vertex", "Kite", "Blue"]
def article(word: str) -> str:
    return "an" if word[0].lower() in "aeiou" else "a"


jobs = []
for i in range(300):
    role, skills = rnd.choice(list(ROLES.items()))
    ind, level = rnd.choice(INDUSTRIES), rnd.choice(["intern", "junior", "mid", "senior"])
    comp = f"{rnd.choice(NAMES)} {rnd.choice(['Labs', 'Systems', 'Works', 'Tech'])}"
    jobs.append(dict(id=i, title=role, company=comp, industry=ind, location=rnd.choice(CITIES),
                     work_mode=rnd.choice(["remote", "hybrid", "onsite"]), seniority=level,
                     salary_lpa=round(rnd.uniform(4, 45), 1), skills=skills,
                     description=f"{comp} is {article(ind)} {ind} company hiring {article(level)} {level} {role}. Skills: {', '.join(skills)}."))
Path(__file__).resolve().parent.parent.joinpath("data", "jobs.json").write_text(json.dumps(jobs, indent=1))
print("wrote", len(jobs), "jobs")
