import re
from typing import Dict, Tuple
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ROLE_CATEGORIES: Dict[str, str] = {
    "Market Research": "market research competitive intelligence primary secondary research pharma insights market access pricing",
    "BD / IBD": "business development international business development ibd licensing partnering out-licensing in-licensing export pharma sales bd",
    "Consulting & Strategy": "consulting strategy corporate strategy management consultant healthcare advisory commercial strategy pharma strategy",
    "Product Management": "product manager product management pmt therapy area lifecycle management launch plan pharma marketing",
    "Brand Management": "brand manager brand management branding communication positioning promotion pharma brand",
    "Project Management": "project manager project management pmo program manager stakeholder timeline pharma operations",
    "Sales & Marketing": "sales and marketing marketing manager regional manager area sales key account digital marketing institutional sales",
    "Data / Business Analyst": "data analytics business analyst bi power bi sql tableau forecasting pharma analytics commercial analytics",
    "Operations": "operations manager commercial operations clinical operations supply operations process improvement",
    "Supply Chain Management": "supply chain scm procurement logistics inventory demand planning distribution pharma supply chain",
    "Pharma Regulatory / Govt": "drug inspector pharmacovigilance regulatory affairs cdsco ipc aiims esic niper drdo pharmacist sarkari government",
}

TARGET_PROFILE_TEXT = (
    "m.pharm mba pharma management business development international business "
    "market research consulting strategy product management brand management "
    "project management sales marketing data analytics business analyst operations "
    "supply chain management healthcare pharmaceutical"
)


def extract_email(text: str) -> str:
    if not text:
        return ""
    match = re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text)
    return match.group(0) if match else ""


def extract_salary(text: str) -> str:
    if not text:
        return "Not Disclosed"
    patterns = [
        r"(?:₹|Rs\.?|INR)\s?[\d.,]+\s?(?:LPA|lpa|lakhs?|Lakhs?|L|k|K|pm|per month|PA|pa)?",
        r"[\d.]+\s?-\s?[\d.]+\s?(?:LPA|lpa|Lakhs|lakhs)",
    ]
    for pat in patterns:
        match = re.search(pat, text)
        if match:
            return match.group(0).strip()
    return "Not Disclosed"


def classify_and_score_job(title: str, summary: str = "") -> Tuple[bool, str, float]:
    """
    Uses TF-IDF + Cosine Similarity to score job relevance for M.Pharm + MBA
    and classify the closest management/pharma role category.
    """
    job_text = f"{title} {title} {summary}".lower()

    # 1. Score against target M.Pharm + MBA profile
    profile_vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    tfidf_profile = profile_vec.fit_transform([TARGET_PROFILE_TEXT, job_text])
    raw_sim = cosine_similarity(tfidf_profile[0:1], tfidf_profile[1:2])[0][0]
    match_score = round(min(max(raw_sim * 220, 0), 100), 1)

    # 2. Match best role category
    categories = list(ROLE_CATEGORIES.keys())
    cat_docs = list(ROLE_CATEGORIES.values())
    cat_vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    tfidf_cat = cat_vec.fit_transform(cat_docs + [job_text])
    sims = cosine_similarity(tfidf_cat[-1:], tfidf_cat[:-1])[0]

    best_idx = int(sims.argmax())
    best_sim = float(sims[best_idx])

    if best_sim > 0.04:
        category = categories[best_idx]
    else:
        category = "General / Other"

    mgmt_categories = {
        "Market Research",
        "BD / IBD",
        "Consulting & Strategy",
        "Product Management",
        "Brand Management",
        "Project Management",
        "Sales & Marketing",
        "Data / Business Analyst",
        "Operations",
        "Supply Chain Management",
    }
    mgmt_keywords = [
        "manager", "management", "analyst", "consultant", "strategy", "lead",
        "executive", "business", "marketing", "brand", "product", "operations",
        "supply chain", "bd", "ibd", "research", "mba",
    ]
    is_management = (category in mgmt_categories) or any(
        kw in job_text for kw in mgmt_keywords
    )

    return is_management, category, match_score