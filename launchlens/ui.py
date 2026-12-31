"""Dashboard rendering from redacted scan records only."""

from collections import Counter

import plotly.graph_objects as go
import streamlit as st

from launchlens.analysis import SEVERITIES
from launchlens.reports import REPORT_FORMAT_VERSION, generate_pdf

COLORS = {"critical": "#FB7185", "high": "#FB923C", "medium": "#FBBF24", "low": "#38BDF8", "info": "#94A3B8"}


@st.cache_data(max_entries=20, ttl=300, show_spinner=False)
def report_bytes(result, report_format=REPORT_FORMAT_VERSION):
    """The format version prevents an old PDF layout being reused from cache."""
    return generate_pdf(result)


def finding_card(finding):
    with st.expander(f"{finding['severity'].upper()} · {finding['title']}"):
        st.text(f"{finding['path']} · {finding['subject']}" + (f" · line {finding['line']}" if finding["line"] else ""))
        st.caption(f"{finding['rule_id']} v{finding['rule_version']} · {finding['category'].title()} · {finding['certainty']}")
        st.write(finding["explanation"])
        st.markdown("**Why it matters**")
        st.write(finding["impact"])
        st.markdown("**Suggested fix**")
        st.write(finding["remediation"])
        st.code(finding["snippet"], language="text")
        st.caption("Illustrative snippet: adapt to your application and validate before use. It does not modify your files.")
        st.link_button("Read rule reference", finding["reference"])


def render_dashboard(result, *, cache_report=True):
    readiness = result["readiness"]
    st.divider()
    st.subheader("Audit results")
    st.text(result["label"])
    st.caption(f"Completed {result['created_at']} · engine {result['engine_version']} · policy {readiness['policy_version']}")
    if result.get("revision"):
        st.text(f"GitHub commit: {result['revision']}")
    pdf = report_bytes(result) if cache_report else generate_pdf(result)
    st.download_button("Download PDF report", pdf, file_name=f"launchlens-report-{result['id'][:8]}.pdf", mime="application/pdf")
    score, count, accepted, blockers = st.columns(4)
    score.metric("Readiness", f"{readiness['overall']}/100" if readiness["overall"] is not None else "Not scored")
    count.metric("Findings", len(result["findings"]))
    accepted.metric("Accepted files", result["coverage"]["accepted"])
    blockers.metric("Security blockers", len(readiness["blockers"]))
    announce = {"NO-GO": st.error, "INCOMPLETE": st.warning, "REVIEW": st.warning, "GO WITH CHECKS": st.success}[readiness["decision"]]
    announce(f"{readiness['decision']} — {readiness['rationale']}")
    st.caption("Static preflight advice within supported coverage. No application code was run; a clean score is not a security guarantee.")
    overview, findings_tab, coverage_tab, scoring_tab = st.tabs(["Overview", "Findings & fixes", "Files & coverage", "Score breakdown"])
    with overview:
        left, right = st.columns([1, 1])
        with left:
            st.subheader("Findings by severity")
            counts = Counter(f["severity"] for f in result["findings"])
            if counts:
                chart = go.Figure(go.Bar(x=[s.title() for s in SEVERITIES], y=[counts[s] for s in SEVERITIES], marker_color=[COLORS[s] for s in SEVERITIES]))
                chart.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=280, margin=dict(l=0, r=0, t=10, b=0), yaxis=dict(title="Findings", dtick=1), showlegend=False)
                st.plotly_chart(chart)
            else:
                st.success("No findings from the applicable rules.")
        with right:
            st.subheader("What to address first")
            for finding in result["findings"][:3]:
                st.markdown(f"**{finding['title']}**")
                st.text(finding["path"])
                st.caption(finding["remediation"])
            if not result["findings"]:
                st.write("Review coverage, validate runtime behavior and complete a manual deployment review.")
        st.subheader("Detected technologies")
        if result["technologies"]:
            st.dataframe(result["technologies"], hide_index=True)
        else:
            st.info("No supported technology evidence was found.")
    with findings_tab:
        st.caption("Confirmed means an explicit configuration was observed. Potential risks need context or manual verification.")
        severity_col, category_col, certainty_col = st.columns(3)
        severities = severity_col.multiselect("Severity", list(SEVERITIES), default=list(SEVERITIES))
        categories = category_col.multiselect("Category", list(readiness["categories"]), default=list(readiness["categories"]))
        certainties = certainty_col.multiselect("Certainty", ["confirmed configuration", "potential risk"], default=["confirmed configuration", "potential risk"])
        shown = [f for f in result["findings"] if f["severity"] in severities and f["category"] in categories and f["certainty"] in certainties]
        st.caption(f"Showing {len(shown)} of {len(result['findings'])} findings")
        page = 1
        if len(shown) > 25:
            page = st.number_input("Findings page (25 per page)", min_value=1, max_value=(len(shown) + 24) // 25, value=1, step=1)
        for finding in shown[(page - 1) * 25:page * 25]:
            finding_card(finding)
        if not shown:
            st.info("No findings match these filters.")
    with coverage_tab:
        st.write(f"{len(result['checks'])} applicable rule checks · {result['coverage']['deployment_files']} deployment files · {result['coverage']['skipped']} skipped files · {result['coverage']['incomplete']} incomplete/partial parses")
        for warning in result["warnings"]:
            st.text(warning)
        st.dataframe(result["files"], hide_index=True)
        st.caption("Generic text receives only supported credential/debug checks. Generic YAML is parsed but does not receive deployment rules. Includes, external images, interpolation and runtime behavior are not resolved.")
    with scoring_tab:
        st.write("Each applicable category starts at 100. Severity deductions: critical 30, high 20, medium 10, low 3, info 0. Potential risks use half weight. Categories floor at zero; N/A weights are redistributed. Overall uses round-half-up.")
        st.dataframe([{"category": c.title(), "score": v, "weight": readiness["weights"][c]} for c, v in readiness["categories"].items()], hide_index=True)
        st.caption("Category values describe evaluated checks even when overall readiness is withheld. Missing or unresolved deployment coverage cannot receive an overall score.")
        st.dataframe(readiness["deductions"], hide_index=True)


