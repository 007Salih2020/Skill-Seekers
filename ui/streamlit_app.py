from __future__ import annotations

import json

import pandas as pd
import streamlit as st

from app.config import get_settings
from app.models.analysis import AnalysisRun, ControlMapping
from app.services import ServiceContainer, build_service_container
from scripts.bootstrap_demo import bootstrap_demo


@st.cache_resource
def get_container() -> ServiceContainer:
    return build_service_container(get_settings())


def load_analysis(container: ServiceContainer, force: bool = False) -> AnalysisRun:
    if force or not container.settings.json_report_path.exists():
        bootstrap_demo(force=force)
    analysis = container.mapping_service.load_latest_analysis()
    if analysis is None:
        raise FileNotFoundError(
            "No analysis output is available. Run the bootstrap pipeline first."
        )
    return analysis


def render_header() -> None:
    st.set_page_config(
        page_title="CONTROLBRIDGE-AI",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(
        """
        <style>
        .hero {
            background: linear-gradient(135deg, #10233E 0%, #0F5FFF 55%, #90B8FF 100%);
            color: white;
            padding: 1.5rem 1.75rem;
            border-radius: 18px;
            margin-bottom: 1rem;
            box-shadow: 0 20px 40px rgba(16, 35, 62, 0.18);
        }
        .hero h1 {
            margin: 0;
            font-size: 2.3rem;
        }
        .hero p {
            margin: 0.5rem 0 0 0;
            max-width: 52rem;
            line-height: 1.45;
        }
        .metric-card {
            padding: 1rem;
            border-radius: 16px;
            background: rgba(255, 255, 255, 0.75);
            border: 1px solid rgba(16, 35, 62, 0.08);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        """
        <div class="hero">
            <h1>CONTROLBRIDGE-AI</h1>
            <p>
                AI-powered DevSecOps compliance evidence copilot for audit readiness,
                evidence traceability, logging assurance, and AI policy governance.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar(container: ServiceContainer) -> tuple[list[str], str]:
    st.sidebar.title("Controls")
    st.sidebar.caption("Use the sample evidence pack or refresh the analysis pipeline.")

    if st.sidebar.button("Refresh Demo Analysis", use_container_width=True):
        bootstrap_demo(force=True)
        st.cache_data.clear()
        st.rerun()

    framework_options = sorted(
        {control.framework for control in container.control_loader.load_controls()}
    )
    selected_frameworks = st.sidebar.multiselect(
        "Framework Filter",
        options=framework_options,
        default=framework_options,
    )
    search_query = st.sidebar.text_input(
        "Evidence Search",
        value="logging retention and AI policy",
        help="Searches the local FAISS index built from processed evidence.",
    )
    return selected_frameworks, search_query


def filter_mappings(analysis: AnalysisRun, frameworks: list[str]) -> list[ControlMapping]:
    allowed = {framework.lower() for framework in frameworks}
    return [mapping for mapping in analysis.mappings if mapping.framework.lower() in allowed]


def mapping_table(mappings: list[ControlMapping]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Control ID": mapping.control_id,
                "Framework": mapping.framework,
                "Title": mapping.title,
                "Severity": mapping.severity,
                "Status": mapping.status,
                "Confidence": mapping.confidence_score,
                "Sources": ", ".join(mapping.source_paths),
            }
            for mapping in mappings
        ]
    )


def render_metrics(analysis: AnalysisRun) -> None:
    summary = analysis.summary
    cols = st.columns(5)
    cols[0].metric("Overall Score", f"{summary.overall_score:.1f}")
    cols[1].metric("Covered", summary.covered)
    cols[2].metric("Partial", summary.partial)
    cols[3].metric("Missing", summary.missing)
    cols[4].metric("Weighted Risk", f"{summary.severity_weighted_risk:.1f}")


def render_framework_breakdown(analysis: AnalysisRun) -> None:
    st.subheader("Framework Breakdown")
    dataframe = pd.DataFrame(
        [
            {
                "Framework": framework.framework,
                "Total Controls": framework.total_controls,
                "Covered": framework.covered,
                "Partial": framework.partial,
                "Missing": framework.missing,
                "Score": framework.score,
                "Weighted Risk": framework.weighted_risk,
            }
            for framework in analysis.summary.framework_scores
        ]
    )
    st.dataframe(dataframe, use_container_width=True, hide_index=True)


def render_high_risk_gaps(mappings: list[ControlMapping]) -> None:
    st.subheader("High-Risk Gaps")
    high_risk = [
        mapping
        for mapping in mappings
        if mapping.status != "covered" and mapping.severity.lower() in {"critical", "high"}
    ]
    if not high_risk:
        st.info("No uncovered high-risk controls are present in the filtered set.")
        return

    dataframe = pd.DataFrame(
        [
            {
                "Control ID": mapping.control_id,
                "Status": mapping.status,
                "Severity": mapping.severity,
                "Rationale": mapping.rationale,
                "Remediation": " | ".join(mapping.remediation),
            }
            for mapping in high_risk
        ]
    )
    st.dataframe(dataframe, use_container_width=True, hide_index=True)


def render_search(container: ServiceContainer, query: str) -> None:
    st.subheader("Evidence Explorer")
    try:
        results = container.vector_service.search(query, top_k=5)
    except FileNotFoundError:
        st.warning("Vector index not found. Refresh the demo analysis to generate it.")
        return

    for result in results:
        with st.expander(f"{result.source_path} · score {result.score:.2f}", expanded=False):
            st.code(result.snippet, language="markdown")
            if result.metadata:
                st.json(result.metadata)


def render_control_detail(mappings: list[ControlMapping]) -> None:
    st.subheader("Detailed Control Review")
    if not mappings:
        st.info("No controls are available for the current framework filter.")
        return
    options = {f"{mapping.control_id} - {mapping.title}": mapping for mapping in mappings}
    selected_key = st.selectbox("Select a control", list(options.keys()))
    mapping = options[selected_key]

    left, right = st.columns([1.3, 1])
    left.markdown(
        f"""
        **Framework:** {mapping.framework}  
        **Severity:** {mapping.severity}  
        **Status:** {mapping.status}  
        **Confidence:** {mapping.confidence_score}
        """
    )
    left.markdown(f"**Rationale**\n\n{mapping.rationale}")
    left.markdown("**Remediation**\n\n- " + "\n- ".join(mapping.remediation))

    right.markdown("**Matched Evidence**")
    for snippet in mapping.matched_snippets[:3]:
        right.code(snippet, language="markdown")
    right.markdown("**Source Paths**")
    for source_path in mapping.source_paths:
        right.write(source_path)


def render_report_panel(container: ServiceContainer, analysis: AnalysisRun) -> None:
    st.subheader("Report Outputs")
    report_cols = st.columns(3)
    report_cols[0].download_button(
        label="Download Markdown",
        data=container.settings.markdown_report_path.read_text(encoding="utf-8"),
        file_name="audit_report.md",
        mime="text/markdown",
        use_container_width=True,
    )
    report_cols[1].download_button(
        label="Download JSON",
        data=container.settings.json_report_path.read_text(encoding="utf-8"),
        file_name="gap_analysis.json",
        mime="application/json",
        use_container_width=True,
    )
    report_cols[2].download_button(
        label="Download CSV",
        data=container.settings.csv_report_path.read_text(encoding="utf-8"),
        file_name="control_mapping.csv",
        mime="text/csv",
        use_container_width=True,
    )

    with st.expander("Executive Summary", expanded=True):
        st.write(analysis.executive_summary)

    with st.expander("Markdown Report Preview", expanded=False):
        st.code(
            container.settings.markdown_report_path.read_text(encoding="utf-8"), language="markdown"
        )


def main() -> None:
    render_header()
    container = get_container()
    selected_frameworks, search_query = render_sidebar(container)
    analysis = load_analysis(container)

    st.caption(
        "Demo mode remains fully runnable without Azure credentials. When Azure OpenAI variables "
        "are configured, chat mapping and embeddings switch to the Azure path."
    )
    render_metrics(analysis)
    render_framework_breakdown(analysis)

    filtered = filter_mappings(analysis, selected_frameworks)
    st.subheader("Control Mapping Table")
    st.dataframe(mapping_table(filtered), use_container_width=True, hide_index=True)

    render_high_risk_gaps(filtered)
    render_search(container, search_query)
    render_control_detail(filtered)
    render_report_panel(container, analysis)

    with st.expander("Raw Analysis JSON", expanded=False):
        st.code(json.dumps(analysis.model_dump(), indent=2), language="json")


if __name__ == "__main__":
    main()
