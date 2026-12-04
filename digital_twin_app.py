"""
Interactive digital twin demo: generate a synthetic patient, watch its
state evolve, get an LLM-based risk assessment, and compare hypothetical
interventions by re-running the actual MDAgents pipeline under each
projected scenario. See digital_twin.py's module docstring and HANDOFF.md
for the design rationale (fully LLM-orchestrated, no trained models,
adapting "AI-Augmented Digital Twins for Personalized Patient Monitoring"
(Anne & Sharma, 2025) to this project's existing architecture).

Run with: streamlit run digital_twin_app.py
"""
import os
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

import google.generativeai as genai
from digital_twin import (
    PatientState, generate_synthetic_patient, update_state, assess_risk,
    simulate_intervention, rank_interventions, forecast_trajectory,
    explain_prediction, render_state_as_context,
)

if os.environ.get('GENAI_API_KEY'):
    genai.configure(api_key=os.environ['GENAI_API_KEY'])

st.set_page_config(page_title="Digital Twin Demo", layout="wide")

MODEL_OPTIONS = [
    "openai/gpt-oss-20b",
    "openai/gpt-oss-120b",
    "qwen/qwen3.8-27b",
    "gemini-2.5-flash",
]

RISK_LABEL = {"A": "Low", "B": "Moderate", "C": "High", "D": "Critical"}
RISK_COLOR = {"A": "#16a34a", "B": "#d97706", "C": "#ea580c", "D": "#dc2626"}

SCENARIO_PRESETS = [
    "elderly patient recovering from surgery with suspected early sepsis",
    "middle-aged patient with poorly controlled type 2 diabetes and rising glucose readings",
    "young adult with asthma exacerbation and declining oxygen saturation",
    "custom (describe below)",
]


def render_risk_badge(risk):
    level = risk.get("risk_level")
    label = RISK_LABEL.get(level, level or "Unknown")
    color = RISK_COLOR.get(level, "#6b7280")
    conf = risk.get("confidence")
    conf_str = f"{round(conf * 100)}%" if conf is not None else "n/a"
    st.markdown(
        f"<span style='background:{color};color:white;padding:4px 10px;"
        f"border-radius:6px;font-weight:600'>Risk: {label}</span> "
        f"<span style='color:#666'>(confidence: {conf_str}, "
        f"{risk.get('confidence_detail', {}).get('n', '?')} samples)</span>",
        unsafe_allow_html=True,
    )
    st.caption(risk.get("reasoning", ""))


def render_state_table(state: PatientState):
    demo = state.demographics
    st.markdown(f"**Patient {state.patient_id}** — {demo.get('age', '?')} y/o {demo.get('sex', '?')}")
    if state.history:
        st.markdown(f"**History:** {', '.join(state.history)}")
    if state.medications:
        st.markdown(f"**Medications:** {', '.join(state.medications)}")
    if state.vitals_timeline:
        st.markdown("**Vitals timeline:**")
        st.table(state.vitals_timeline)
    if state.symptoms_timeline:
        st.markdown("**Symptoms:**")
        for s in state.symptoms_timeline:
            st.markdown(f"- *{s.get('t', '?')}*: {s.get('complaint', '')}")
    if state.notes:
        with st.expander(f"Interpretive notes ({len(state.notes)})", expanded=False):
            for n in state.notes:
                st.markdown(f"- {n}")


# ---------------------------------------------------------------- UI ------

st.title("Digital Twin — Patient Session Demo")
st.caption(
    "Illustrative simulation only — not a clinically validated system. "
    "See digital_twin.py for the architecture this adapts from "
    "'AI-Augmented Digital Twins for Personalized Patient Monitoring' (Anne & Sharma, 2025)."
)

if "patient" not in st.session_state:
    st.session_state.patient = None

with st.sidebar:
    st.header("Setup")
    model = st.selectbox("Model", MODEL_OPTIONS, index=0)

    st.markdown("---")
    st.header("1. Generate a patient")
    scenario_choice = st.selectbox("Scenario", SCENARIO_PRESETS)
    custom_scenario = st.text_input("Custom scenario", value="") if scenario_choice.startswith("custom") else ""
    if st.button("Generate synthetic patient", type="primary"):
        scenario = custom_scenario.strip() or scenario_choice
        with st.spinner("Generating patient..."):
            st.session_state.patient = generate_synthetic_patient(scenario, model=model)
        st.rerun()

if st.session_state.patient is None:
    st.info("Generate a synthetic patient in the sidebar to begin.")
    st.stop()

state = st.session_state.patient

col1, col2 = st.columns([1, 1])
with col1:
    st.markdown("## Patient State")
    render_state_table(state)

with col2:
    st.markdown("## Risk Assessment")
    if st.button("Assess current risk"):
        with st.spinner("Assessing risk..."):
            st.session_state.last_risk = assess_risk(state, model=model)
    if "last_risk" in st.session_state:
        render_risk_badge(st.session_state.last_risk)
        if st.button("Explain this prediction"):
            with st.spinner("Explaining..."):
                st.session_state.risk_explanation = explain_prediction(
                    state, st.session_state.last_risk, model=model
                )
        if "risk_explanation" in st.session_state:
            st.info(st.session_state.risk_explanation)

    st.markdown("## Forecast a Variable")
    st.caption("Reproduces DT-GPT's headline task via prompting: forecast one named "
               "variable at explicit future time points.")
    forecast_var = st.text_input("Variable to forecast", value="temperature (C)")
    forecast_horizon = st.text_input("Future time points (comma-separated)", value="Day 2, Day 3, Day 4")
    if st.button("Forecast trajectory"):
        horizon_labels = [h.strip() for h in forecast_horizon.split(",") if h.strip()]
        with st.spinner("Forecasting..."):
            st.session_state.last_forecast = forecast_trajectory(state, forecast_var, horizon_labels, model=model)
    if "last_forecast" in st.session_state:
        fc = st.session_state.last_forecast
        st.table({"time point": fc["horizon"], "predicted value": fc["predicted_values"]})
        st.caption(f"Averaged across {fc['n_samples']} sample(s).")
        if st.button("Explain this forecast"):
            with st.spinner("Explaining..."):
                st.session_state.forecast_explanation = explain_prediction(state, fc, model=model)
        if "forecast_explanation" in st.session_state:
            st.info(st.session_state.forecast_explanation)

    st.markdown("## Add an observation")
    st.caption("Simulates a new vitals reading or symptom arriving, updating the twin's state.")
    with st.form("add_observation"):
        obs_time = st.text_input("Timestamp label", value="Day 2 14:00")
        obs_hr = st.text_input("HR", value="")
        obs_bp = st.text_input("BP", value="")
        obs_spo2 = st.text_input("SpO2", value="")
        obs_temp = st.text_input("Temp (C)", value="")
        obs_rr = st.text_input("RR", value="")
        obs_symptom = st.text_input("New symptom (optional)", value="")
        submitted = st.form_submit_button("Add observation")
        if submitted:
            vitals = {"t": obs_time}
            for key, val in [("hr", obs_hr), ("bp", obs_bp), ("spo2", obs_spo2), ("temp_c", obs_temp), ("rr", obs_rr)]:
                if val.strip():
                    vitals[key] = val.strip()
            observation = {}
            if len(vitals) > 1:
                observation["vitals"] = vitals
            if obs_symptom.strip():
                observation["symptom"] = {"t": obs_time, "complaint": obs_symptom.strip()}
            if observation:
                with st.spinner("Updating patient state..."):
                    st.session_state.patient = update_state(state, observation, model=model)
                st.rerun()

st.markdown("---")
st.markdown("## What-if: Compare Interventions")
st.caption(
    "Projects each intervention's plausible near-term effect, then asks the model to "
    "compare and rank all projected outcomes directly in one call — apples-to-apples, "
    "unlike re-running independent MDAgents debates per scenario (see digital_twin.py's "
    "module docstring for why that approach was replaced)."
)
interventions_text = st.text_area(
    "One intervention per line",
    value="Start broad-spectrum IV antibiotics\nContinue current monitoring, no change\nOrder additional blood cultures and imaging",
    height=100,
)
if st.button("Compare interventions", type="primary"):
    interventions = [line.strip() for line in interventions_text.split('\n') if line.strip()]
    with st.spinner(f"Simulating and ranking {len(interventions)} scenario(s)..."):
        st.session_state.ranking = rank_interventions(state, interventions, model=model)

if "ranking" in st.session_state:
    ranking = st.session_state.ranking
    if ranking.get("ranking_raw"):
        st.markdown(f"**Ranking:** {ranking['ranking_raw']}")
    st.write(ranking["reasoning"])
    for i, (intervention, projected) in enumerate(zip(ranking["interventions"], ranking["projected_states"])):
        with st.expander(f"Option {i + 1}: {intervention} — projected state", expanded=False):
            st.json(projected, expanded=False)
