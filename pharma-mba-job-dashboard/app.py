import streamlit as st
from db import fetch_jobs, init_db, update_application, upsert_jobs
from fetcher import PORTALS, fetch_last_15_days_jobs

st.set_page_config(
    page_title="M.Pharm + MBA Job & Management Tracker (Last 15 Days)",
    page_icon="💼",
    layout="wide",
)

# Initialize SQLite DB
init_db()

# Load initial sample/fetched data on first empty DB run
if not fetch_jobs(days=15):
    initial_jobs = fetch_last_15_days_jobs(days=15)
    upsert_jobs(initial_jobs)

st.title("M.Pharm + MBA Job & Management Dashboard")
st.caption(
    "Tracks jobs from the last 15 days across Pharma, Management & Govt portals | "
    "ML Role Scoring + Live Refresh + Application Tracker"
)

# Top Refresh Bar
col_r1, col_r2, col_r3 = st.columns([2, 2, 6])
with col_r1:
    if st.button("Refresh / Fetch New Jobs", type="primary", use_container_width=True):
        with st.spinner("Fetching latest jobs from last 15 days and scoring roles..."):
            new_fetched = fetch_last_15_days_jobs(days=15)
            added_count = upsert_jobs(new_fetched)
        st.success(f"Refresh complete! {added_count} new job(s) added to database.")
        st.rerun()

with col_r2:
    days_window = st.selectbox("Posted Window", options=[15, 10, 7, 3], index=0, format_func=lambda d: f"Last {d} Days")

# Sidebar Filters
st.sidebar.header("Filter Jobs")
only_mgmt = st.sidebar.checkbox("Only Management-Related Roles", value=False)
sector_filter = st.sidebar.selectbox(
    "Sector / Portal Type",
    options=["All", "Private", "Management", "Govt (Sarkari)"],
    index=0,
)
status_filter = st.sidebar.selectbox(
    "Application Status",
    options=["All", "Not Applied", "Applied", "Shortlisted", "Interview", "Rejected", "Offer"],
    index=0,
)
search_query = st.sidebar.text_input("Search (Role, BD, IBD, MR, Pharma, City...)", value="")

jobs = fetch_jobs(
    days=days_window,
    only_management=only_mgmt,
    status_filter=status_filter,
    sector_filter=sector_filter,
    search_text=search_query,
)

# Summary Metrics
total_count = len(jobs)
mgmt_count = sum(1 for j in jobs if j["is_management"])
applied_count = sum(1 for j in jobs if j["applied"] == 1 or j["status"] != "Not Applied")
not_applied_count = total_count - applied_count

m1, m2, m3, m4 = st.columns(4)
m1.metric("Jobs (Last 15 Days)", total_count)
m2.metric("Management Related", mgmt_count)
m3.metric("Applied / In Process", applied_count)
m4.metric("Not Applied Yet", not_applied_count)

st.divider()

tab_jobs, tab_portals = st.tabs(["Job Listings & Tracker", "Monitored Portals (34)"])

with tab_jobs:
    if not jobs:
        st.info("No matching jobs found for the selected filters. Try clicking 'Refresh / Fetch New Jobs' or clearing filters.")
    else:
        for job in jobs:
            mgmt_badge = "Management Role" if job["is_management"] else "Non-Management / General"
            applied_badge = "Applied" if (job["applied"] == 1 or job["status"] != "Not Applied") else "Not Applied"

            header_label = (
                f"{job['title']}  |  {job['source']}  |  {mgmt_badge}  |  "
                f"Status: {job['status']}  |  Posted: {job['posted_date']}"
            )

            with st.expander(header_label, expanded=False):
                c1, c2, c3 = st.columns([2, 2, 2])
                with c1:
                    st.markdown(f"**Company / Org:** {job['company']}")
                    st.markdown(f"**Portal / Source:** {job['source']} ({job['sector']})")
                    st.markdown(f"**Posted Date:** {job['posted_date']}")
                    st.markdown(f"**Location:** {job['location']}")
                with c2:
                    st.markdown(f"**Salary / Package:** {job['salary'] or 'Not Disclosed'}")
                    st.markdown(f"**Management Tag:** {mgmt_badge}")
                    st.markdown(f"**Role Category:** {job['role_category']}")
                    st.markdown(f"**ML Relevance Score:** {job['match_score']}%")
                with c3:
                    st.markdown(f"**Contact Email:** {job['email'] if job['email'] else 'Not listed in post'}")
                    st.markdown(f"**Applied Flag:** {applied_badge}")
                    st.markdown(f"**Current Status:** {job['status']}")
                    if job["apply_url"]:
                        st.link_button("Open Job / Apply Link", job["apply_url"])

                st.markdown("**How to Apply:**")
                st.write(job["how_to_apply"])

                if job["summary"]:
                    st.markdown("**Role Summary / Highlights:**")
                    st.write(job["summary"])

                st.markdown("---")
                st.markdown("**Update Your Application Status**")

                u1, u2, u3 = st.columns([1.5, 2, 4])
                with u1:
                    is_applied_check = st.checkbox(
                        "Mark as Applied",
                        value=bool(job["applied"]),
                        key=f"chk_{job['id']}",
                    )
                with u2:
                    status_options = ["Not Applied", "Applied", "Shortlisted", "Interview", "Rejected", "Offer"]
                    curr_idx = status_options.index(job["status"]) if job["status"] in status_options else 0
                    new_status = st.selectbox(
                        "Status",
                        options=status_options,
                        index=curr_idx,
                        key=f"sel_{job['id']}",
                    )
                with u3:
                    new_notes = st.text_input(
                        "Notes (date applied, referral, HR name...)",
                        value=job["notes"] or "",
                        key=f"txt_{job['id']}",
                    )

                if st.button("Save Status", key=f"save_{job['id']}"):
                    final_applied = True if new_status != "Not Applied" else is_applied_check
                    update_application(job["id"], final_applied, new_status, new_notes)
                    st.success("Application status saved!")
                    st.rerun()

with tab_portals:
    st.subheader("Configured Job Portals & Govt Recruiters")
    st.dataframe(PORTALS, use_container_width=True)