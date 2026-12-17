import hashlib
import urllib.parse
from datetime import datetime, timedelta
from typing import Dict, List
import feedparser
from dateutil import parser as date_parser

from ml_matcher import classify_and_score_job, extract_email, extract_salary

PORTALS: List[Dict[str, str]] = [
    # 1 - 20 General, Tech, Management & Pharma Portals
    {"name": "Naukri", "domain": "naukri.com", "sector": "Private"},
    {"name": "LinkedIn", "domain": "linkedin.com/jobs", "sector": "Private"},
    {"name": "Indeed", "domain": "in.indeed.com", "sector": "Private"},
    {"name": "Foundit", "domain": "foundit.in", "sector": "Private"},
    {"name": "IIMJobs", "domain": "iimjobs.com", "sector": "Management"},
    {"name": "Glassdoor", "domain": "glassdoor.co.in", "sector": "Private"},
    {"name": "Instahyre", "domain": "instahyre.com", "sector": "Private"},
    {"name": "Pharma Talent Hub", "domain": "pharmatalenthub.com", "sector": "Pharma"},
    {"name": "PharmaBharat", "domain": "pharmabharat.com", "sector": "Pharma"},
    {"name": "Pharmanika", "domain": "pharmanika.com", "sector": "Pharma"},
    {"name": "MyPharmaJOBS", "domain": "mypharmajobs.com", "sector": "Pharma"},
    {"name": "BioTecNika", "domain": "biotecnika.org", "sector": "Pharma"},
    {"name": "PharmaTutor", "domain": "pharmatutor.org", "sector": "Pharma"},
    {"name": "PharmaState", "domain": "pharmastate.com", "sector": "Pharma"},
    {"name": "Freshersworld", "domain": "freshersworld.com", "sector": "Private"},
    {"name": "TimesJobs", "domain": "timesjobs.com", "sector": "Private"},
    {"name": "Shine", "domain": "shine.com", "sector": "Private"},
    {"name": "Cutshort", "domain": "cutshort.io", "sector": "Private"},
    {"name": "Wellfound", "domain": "wellfound.com", "sector": "Private"},
    {"name": "iimjobs.com", "domain": "iimjobs.com", "sector": "Management"},
    # 21 - 34 Pharma Government Job Websites (Sarkari)
    {"name": "Sarkari Result", "domain": "sarkariresult.com", "sector": "Govt (Sarkari)"},
    {"name": "Free Job Alert", "domain": "freejobalert.com", "sector": "Govt (Sarkari)"},
    {"name": "National Career Service", "domain": "ncs.gov.in", "sector": "Govt (Sarkari)"},
    {"name": "UPSC", "domain": "upsc.gov.in", "sector": "Govt (Sarkari)"},
    {"name": "SSC", "domain": "ssc.gov.in", "sector": "Govt (Sarkari)"},
    {"name": "Railway Recruitment Board", "domain": "rrbcdg.gov.in", "sector": "Govt (Sarkari)"},
    {"name": "AIIMS Recruitment", "domain": "aiimsexams.ac.in", "sector": "Govt (Sarkari)"},
    {"name": "ESIC Recruitment", "domain": "esic.gov.in", "sector": "Govt (Sarkari)"},
    {"name": "Ministry of Health and Family Welfare", "domain": "mohfw.gov.in", "sector": "Govt (Sarkari)"},
    {"name": "CDSCO", "domain": "cdsco.gov.in", "sector": "Govt (Sarkari)"},
    {"name": "Indian Pharmacopoeia Commission", "domain": "ipc.gov.in", "sector": "Govt (Sarkari)"},
    {"name": "DRDO", "domain": "drdo.gov.in", "sector": "Govt (Sarkari)"},
    {"name": "RRB Apply", "domain": "rrbapply.gov.in", "sector": "Govt (Sarkari)"},
    {"name": "NIPER", "domain": "niper.gov.in", "sector": "Govt (Sarkari)"},
]

ROLE_QUERIES = [
    "pharma business development manager mba",
    "international business development pharma ibd",
    "pharma market research analyst mba",
    "healthcare consulting strategy manager mba",
    "pharma product manager brand manager mba",
    "supply chain manager pharma operations mba",
    "data analyst business analyst pharma healthcare",
    "pharmacist drug inspector cdsco niper aiims esic",
]


def _make_job_key(title: str, source: str, posted_date: str) -> str:
    raw = f"{title.strip().lower()}|{source.strip().lower()}|{posted_date}"
    return hashlib.md5(raw.encode("utf-8")).hexdigest()


def _parse_date_safe(date_str: str) -> datetime:
    if not date_str:
        return datetime.now()
    try:
        dt = date_parser.parse(date_str)
        if dt.tzinfo is not None:
            dt = dt.astimezone().replace(tzinfo=None)
        return dt
    except Exception:
        return datetime.now()


def _sample_jobs() -> List[Dict]:
    """Starter roles across portals so the dashboard works immediately even offline."""
    today = datetime.now()
    samples = [
        {
            "title": "Product Manager - Cardiology & Diabetes (M.Pharm + MBA)",
            "company": "Cipla / Pharma Formulation Co.",
            "source": "Naukri",
            "sector": "Private",
            "location": "Mumbai, Maharashtra",
            "salary": "14 - 20 LPA",
            "email": "careers.pharma@example.com",
            "apply_url": "https://www.naukri.com",
            "how_to_apply": "Search role on Naukri, attach M.Pharm + MBA resume with brand launch case studies, and apply directly.",
            "days_ago": 2,
            "summary": "Product management, brand positioning, therapy launch strategy, KOL engagement, and sales forecasting.",
        },
        {
            "title": "International Business Development (IBD) Manager - Generics & Formulations",
            "company": "Lupin / Global Generics",
            "source": "LinkedIn",
            "sector": "Private",
            "location": "Hyderabad, Telangana",
            "salary": "15 - 24 LPA",
            "email": "ibd.hiring@example.com",
            "apply_url": "https://www.linkedin.com/jobs",
            "how_to_apply": "Apply via LinkedIn Easy Apply or send portfolio of dossier licensing/export deals to hiring contact.",
            "days_ago": 4,
            "summary": "International business development, out-licensing, in-licensing, dossier partnering, and export markets.",
        },
        {
            "title": "Healthcare & Pharma Market Research Consultant (MBA / M.Pharm)",
            "company": "IQVIA / Life Sciences Advisory",
            "source": "IIMJobs",
            "sector": "Management",
            "location": "Gurugram, Haryana",
            "salary": "12 - 18 LPA",
            "email": "analytics.careers@example.com",
            "apply_url": "https://www.iimjobs.com",
            "how_to_apply": "Submit profile on IIMJobs with primary/secondary market research and pricing insights experience.",
            "days_ago": 5,
            "summary": "Market research, competitive intelligence, commercial strategy, data analytics, and consulting.",
        },
        {
            "title": "Supply Chain & Demand Planning Lead - Pharma Operations",
            "company": "Sun Pharma / Supply Chain Ops",
            "source": "Foundit",
            "sector": "Private",
            "location": "Ahmedabad, Gujarat",
            "salary": "11 - 16 LPA",
            "email": "",
            "apply_url": "https://www.foundit.in",
            "how_to_apply": "Create profile on Foundit and apply with S&OP, inventory optimization, and cold-chain logistics details.",
            "days_ago": 7,
            "summary": "Supply chain management, operations, inventory control, procurement, and business analytics.",
        },
        {
            "title": "Executive / Officer - Regulatory & Management Cadre",
            "company": "CDSCO / NIPER / Govt Health Body",
            "source": "CDSCO",
            "sector": "Govt (Sarkari)",
            "location": "New Delhi / Pan India",
            "salary": "Level 10 Pay Matrix (As per Govt norms)",
            "email": "",
            "apply_url": "https://cdsco.gov.in",
            "how_to_apply": "Check official notification PDF on CDSCO / Sarkari Result / NCS, verify eligibility, and fill online form before deadline.",
            "days_ago": 9,
            "summary": "Government pharma/health recruitment, compliance, project coordination, and public health administration.",
        },
    ]

    enriched = []
    for s in samples:
        p_date = (today - timedelta(days=s["days_ago"])).strftime("%Y-%m-%d")
        is_mgmt, category, score = classify_and_score_job(s["title"], s["summary"])
        enriched.append(
            {
                "job_key": _make_job_key(s["title"], s["source"], p_date),
                "title": s["title"],
                "company": s["company"],
                "source": s["source"],
                "sector": s["sector"],
                "location": s["location"],
                "salary": s["salary"],
                "email": s["email"],
                "apply_url": s["apply_url"],
                "how_to_apply": s["how_to_apply"],
                "posted_date": p_date,
                "summary": s["summary"],
                "is_management": is_mgmt,
                "role_category": category,
                "match_score": score,
            }
        )
    return enriched


def fetch_last_15_days_jobs(days: int = 15, max_per_query: int = 8) -> List[Dict]:
    """
    Fetches recent job/recruitment items from Google News RSS across target roles
    within the last `days` (default 15), and combines with starter entries.
    """
    cutoff_dt = datetime.now() - timedelta(days=days)
    jobs: List[Dict] = _sample_jobs()
    seen_keys = {j["job_key"] for j in jobs}

    for q in ROLE_QUERIES:
        query_str = urllib.parse.quote(f"{q} when:{days}d")
        rss_url = f"https://news.google.com/rss/search?q={query_str}&hl=en-IN&gl=IN&ceid=IN:en"
        try:
            feed = feedparser.parse(rss_url)
            for entry in feed.entries[:max_per_query]:
                pub_dt = _parse_date_safe(entry.get("published", ""))
                if pub_dt < cutoff_dt:
                    continue

                raw_title = entry.get("title", "").strip()
                if not raw_title:
                    continue

                # Split source if title ends with " - PortalName"
                title_part = raw_title
                source_name = "Web / Aggregator"
                if " - " in raw_title:
                    parts = raw_title.rsplit(" - ", 1)
                    title_part, source_name = parts[0].strip(), parts[1].strip()

                sector = "Govt (Sarkari)" if any(
                    k in (title_part + source_name).lower()
                    for k in ["govt", "government", "upsc", "ssc", "rrb", "aiims", "esic", "cdsco", "niper", "drdo", "mohfw", "sarkari"]
                ) else "Private"

                posted_str = pub_dt.strftime("%Y-%m-%d")
                key = _make_job_key(title_part, source_name, posted_str)
                if key in seen_keys:
                    continue
                seen_keys.add(key)

                summary_text = entry.get("summary", "")
                email_found = extract_email(f"{raw_title} {summary_text}")
                salary_found = extract_salary(f"{raw_title} {summary_text}")
                is_mgmt, category, score = classify_and_score_job(title_part, summary_text)

                apply_link = entry.get("link", "")
                jobs.append(
                    {
                        "job_key": key,
                        "title": title_part,
                        "company": source_name,
                        "source": source_name,
                        "sector": sector,
                        "location": "India (Check job post)",
                        "salary": salary_found,
                        "email": email_found,
                        "apply_url": apply_link,
                        "how_to_apply": f"Open the job link ({source_name}), verify last date & M.Pharm/MBA criteria, and apply directly on the portal.",
                        "posted_date": posted_str,
                        "summary": summary_text,
                        "is_management": is_mgmt,
                        "role_category": category,
                        "match_score": score,
                    }
                )
        except Exception:
            # Skip single query network issues gracefully
            continue

    return jobs