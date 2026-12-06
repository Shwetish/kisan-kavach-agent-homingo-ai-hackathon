from __future__ import annotations

import os
import pandas as pd
import streamlit as st

from distress_scorer import run_batch_scoring, score_farmer_record
from scheme_matcher import run_step2_scheme_action
from crisis_router import run_step3_crisis_router


st.set_page_config(
    page_title="Kisan Kavach — Agricultural Distress & Relief Agent",
    page_icon="🌾",
    layout="wide",
)

SUPPORTED_LANGUAGES: dict[str, tuple[str, str]] = {
    "English": ("en", "English"),
    "मराठी (Marathi)": ("mr", "Marathi"),
    "हिंदी (Hindi)": ("hi", "Hindi"),
    "தமிழ் (Tamil)": ("ta", "Tamil"),
    "తెలుగు (Telugu)": ("te", "Telugu"),
    "ಕನ್ನಡ (Kannada)": ("kn", "Kannada"),
    "বাংলা (Bengali)": ("bn", "Bengali"),
    "ગુજરાતી (Gujarati)": ("gu", "Gujarati"),
    "Español (Spanish)": ("es", "Spanish"),
}


def get_secret_or_env(name: str) -> str | None:
    """Reads an API key from Streamlit Secrets first, then environment variables."""
    try:
        if name in st.secrets and st.secrets[name]:
            val = str(st.secrets[name]).strip()
            if val:
                os.environ[name] = val
                return val
    except Exception:
        pass
    env_val = (os.getenv(name) or "").strip()
    return env_val or None


@st.cache_data(show_spinner=False, ttl=86400)
def tr(text: str, target_language: str) -> str:
    """Translates any UI or output string into the selected language using Gemini, with safe fallback."""
    if not text or target_language == "English":
        return text
    key = get_secret_or_env("GEMINI_API_KEY")
    if not key:
        return text
    try:
        from google import genai

        client = genai.Client(api_key=key)
        prompt = (
            f"Translate the following agricultural farmer-support app text into simple, natural {target_language} "
            f"that a farmer can easily understand. Keep numbers, URLs, helpline numbers (14416, 1800-180-1551), "
            f"and Markdown formatting intact. Return ONLY the translated text without quotes or commentary:\n\n{text}"
        )
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        translated = (getattr(response, "text", None) or "").strip()
        return translated or text
    except Exception:
        return text


def render_live_web_context(live_ctx: dict, target_language: str) -> None:
    """Renders live web grounding results or offline fallback in the selected language."""
    st.markdown(f"#### 🌐 {tr('Latest Web Updates', target_language)}")
    if live_ctx.get("live"):
        st.success(tr("Fresh web context loaded", target_language))
        if live_ctx.get("summary"):
            st.markdown(tr(live_ctx["summary"], target_language))
    else:
        st.info(tr(live_ctx.get("summary", "Offline/curated guidance active."), target_language))

    for src in live_ctx.get("sources") or []:
        url = src.get("url") if isinstance(src, dict) else getattr(src, "url", None)
        title = (
            (src.get("title") if isinstance(src, dict) else getattr(src, "title", None))
            or url
        )
        if url:
            st.markdown(f"- [{tr(str(title), target_language)}]({url})")


# Top Language Selector
selected_lang_label = st.selectbox(
    "Select Language / भाषा निवडा / भाषा चुनें",
    options=list(SUPPORTED_LANGUAGES.keys()),
    index=0,
)
lang_code, target_language = SUPPORTED_LANGUAGES[selected_lang_label]

gemini_key = get_secret_or_env("GEMINI_API_KEY")
olostep_key = get_secret_or_env("OLOSTEP_API_KEY")

# Clean Sidebar
with st.sidebar:
    st.header(f"🛡️ {tr('Ethical & DPDP Guardrails', target_language)}")
    st.info(
        tr(
            "**100% Synthetic Data Only**\n\n"
            "- No real farmer PII or land records.\n"
            "- **No Medical Diagnosis:** Immediate human helpline routing only.\n"
            "- **Human-in-the-Loop:** Draft-only scheme checklists (no auto-submission) & simulated alerts.",
            target_language,
        )
    )

    st.divider()
    use_olostep_live = st.checkbox(
        tr("Fetch fresh online scheme & mandi updates (uses web credits)", target_language),
        value=False,
        help=tr("Keep unchecked while adjusting sliders so you conserve web credits.", target_language),
    )

    st.divider()
    st.markdown(
        tr(
            "**Verified Emergency Helplines**\n"
            "- **Tele-MANAS:** `14416` (24x7 Mental Health)\n"
            "- **Kisan Call Center:** `1800-180-1551`",
            target_language,
        )
    )

# Main Header & Helpline Banner
st.title(f"🌾 {tr('Kisan Kavach — Proactive Farmer Distress & Relief Agent', target_language)}")
st.caption(
    tr(
        "Human-in-the-loop distress triage, scheme guidance & crisis support (Prototype) | "
        "Homingo Hack Days (Track: Agents — Statement A3) | Modeled on ICAR-CRIDA's Farmers Distress Index",
        target_language,
    )
)
st.warning(
    f"📞 **{tr('24/7 Support: Tele-MANAS 14416 (Mental Health) | Kisan Call Center 1800-180-1551', target_language)}**"
)
st.caption(
    tr(
        "Note: Current scheme rules are tailored to Maharashtra/India; crisis numbers shown apply to India unless localized.",
        target_language,
    )
)

# Load & Score Dataset
scored_df = run_batch_scoring("data/sample_farmers.csv")
raw_df = pd.read_csv("data/sample_farmers.csv")

counts = scored_df["risk_level"].value_counts().to_dict()
col1, col2, col3, col4 = st.columns(4)
col1.metric(tr("Total Synthetic Profiles", target_language), len(scored_df))
col2.metric(tr("Severe Distress Cases", target_language), counts.get("Severe", 0))
col3.metric(tr("Moderate Distress Cases", target_language), counts.get("Moderate", 0))
col4.metric(tr("Low Risk Cases", target_language), counts.get("Low", 0))

st.divider()

tab1, tab2 = st.tabs([
    f"📋 {tr('Evaluate Synthetic Cohort (20 Farmers)', target_language)}",
    f"🧪 {tr('Custom Scenario Simulator', target_language)}",
])

with tab1:
    st.subheader(tr("Select a Synthetic Maharashtra Farmer Profile", target_language))
    farmer_options = [
        f"{row['farmer_id']} — {row['synthetic_label']} ({row['taluka']}, {row['district']} | {row['primary_crop']} | {tr(str(row['risk_level']), target_language)})"
        for _, row in scored_df.iterrows()
    ]
    selected_option = st.selectbox(
        tr("Choose profile to run 3-Step Agent Pipeline:", target_language),
        farmer_options,
    )
    selected_id = selected_option.split(" — ")[0].strip()

    raw_row = raw_df[raw_df["farmer_id"] == selected_id].iloc[0].to_dict()
    assessment = score_farmer_record(raw_row).to_dict()

    farmer_note = st.text_area(
        tr("Farmer Field Note / Message (English, Marathi, or Hindi):", target_language),
        value=tr(str(raw_row.get("notes", "")), target_language),
        height=80,
    )

    if st.button(f"🚀 {tr('Check Relief & Support Options', target_language)}", type="primary", key="run_cohort"):
        effective_olostep_key = olostep_key if use_olostep_live else None

        st.markdown(f"### {tr('Step 1: ICAR-CRIDA Distress Risk Scoring', target_language)}")
        s1_c1, s1_c2, s1_c3 = st.columns(3)
        s1_c1.metric(tr("Distress Index Score", target_language), f"{assessment['distress_score']} / 100")
        s1_c2.metric(tr("Risk Classification", target_language), tr(str(assessment["risk_level"]), target_language))
        s1_c3.metric(
            tr("Crisis Escalation Flag", target_language),
            tr("YES" if assessment["triggers_crisis_escalation"] else "NO", target_language),
        )
        st.write(f"**{tr('Rationale:', target_language)}** {tr(str(assessment['rationale']), target_language)}")
        drivers_translated = ", ".join(tr(d, target_language) for d in assessment["primary_drivers"])
        st.write(f"**{tr('Primary Stress Drivers:', target_language)}** {drivers_translated}")

        st.markdown("---")
        st.markdown(f"### {tr('Step 2: Automated Relief & Scheme Action (Draft-Only)', target_language)}")
        step2_res = run_step2_scheme_action(
            assessment,
            olostep_api_key=effective_olostep_key,
            gemini_api_key=gemini_key,
            target_language=target_language,
        )
        st.info(step2_res.ai_guidance_note)
        render_live_web_context(step2_res.live_web_context, target_language)

        for scheme in step2_res.matched_schemes:
            with st.expander(f"✅ {tr(scheme['name'], target_language)} ({scheme['scheme_id']})", expanded=True):
                st.write(f"**{tr('Eligibility:', target_language)}** {tr(scheme['eligibility_summary'], target_language)}")
                st.write(f"**{tr('Benefit:', target_language)}** {tr(scheme['benefit_summary'], target_language)}")
                st.write(f"**{tr('Action Window:', target_language)}** {tr(scheme['action_window'], target_language)}")
                st.write(f"**{tr('Official Portal:', target_language)}** {scheme['official_portal']}")

        st.write(f"**{tr('DPDP-Safe Draft Claim Checklist (Requires Human Verification):', target_language)}**")
        st.json(step2_res.draft_claim_checklist)

        st.markdown("---")
        st.markdown(f"### {tr('Step 3: Human Escalation & Multilingual Helpline Routing', target_language)}")
        step3_res = run_step3_crisis_router(assessment, farmer_note)
        support_msg = tr(step3_res.supportive_farmer_message, target_language)
        priority_lbl = tr(step3_res.escalation_priority, target_language)

        if step3_res.crisis_detected:
            st.error(f"🚨 **{priority_lbl}** | {tr('Selected Language:', target_language)} **{target_language}**")
            st.warning(support_msg)
        else:
            st.success(f"✅ **{priority_lbl}** | {tr('Selected Language:', target_language)} **{target_language}**")
            st.write(support_msg)

        h_col1, h_col2 = st.columns(2)
        with h_col1:
            st.write(f"**{tr('Verified Human Helplines:', target_language)}**")
            st.table(pd.DataFrame(step3_res.verified_helplines))
        with h_col2:
            st.write(f"**{tr('Simulated Krishi Sevak Alert (Sandbox Only):', target_language)}**")
            st.json(step3_res.simulated_krishi_sevak_alert)

    with st.expander(f"📊 {tr('View Full 20-Farmer Scored Dataset', target_language)}"):
        st.dataframe(scored_df, width="stretch")

with tab2:
    st.subheader(tr("Simulate a Custom Synthetic Scenario", target_language))
    c1, c2, c3 = st.columns(3)
    sim_district = c1.text_input(tr("District", target_language), value="Yavatmal")
    sim_taluka = c2.text_input(tr("Taluka", target_language), value="Pusad")
    sim_crop = c3.text_input(tr("Primary Crop", target_language), value="Cotton")

    s1, s2, s3, s4 = st.columns(4)
    crop_loss = s1.slider(tr("Crop Loss (%)", target_language), 0, 100, 75)
    weather_anom = s2.slider(tr("Weather Anomaly (0-100)", target_language), 0, 100, 82)
    mandi_drop = s3.slider(tr("Mandi Price Drop (%)", target_language), 0, 60, 40)
    debt_press = s4.slider(tr("Debt Pressure (0-100)", target_language), 0, 100, 80)

    custom_msg = st.text_area(
        tr("Farmer Message (Try English, Marathi, or Hindi):", target_language),
        value="दुष्काळामुळे पीक पूर्ण गेले आहे, खूप तणाव आहे, काहीच उरले नाही.",
    )

    if st.button(f"🧪 {tr('Check Custom Farm Situation', target_language)}", type="primary", key="run_custom"):
        effective_olostep_key = olostep_key if use_olostep_live else None

        custom_record = {
            "farmer_id": "FK-SIM-999",
            "synthetic_label": "Custom Synthetic Farmer",
            "district": sim_district,
            "taluka": sim_taluka,
            "primary_crop": sim_crop,
            "land_acres": 3.5,
            "crop_loss_pct": crop_loss,
            "weather_anomaly_score": weather_anom,
            "mandi_price_drop_pct": mandi_drop,
            "debt_pressure_index": debt_press,
            "emotional_distress_flag": 0,
        }
        custom_assessment = score_farmer_record(custom_record).to_dict()
        s2_custom = run_step2_scheme_action(
            custom_assessment,
            olostep_api_key=effective_olostep_key,
            gemini_api_key=gemini_key,
            target_language=target_language,
        )
        s3_custom = run_step3_crisis_router(custom_assessment, custom_msg)
        custom_support = tr(s3_custom.supportive_farmer_message, target_language)

        st.metric(
            tr("Computed Distress Score", target_language),
            f"{custom_assessment['distress_score']} / 100 ({tr(str(custom_assessment['risk_level']), target_language)})",
        )
        st.info(s2_custom.ai_guidance_note)
        render_live_web_context(s2_custom.live_web_context, target_language)

        if s3_custom.crisis_detected:
            st.error(custom_support)
        else:
            st.success(custom_support)
        st.json(s3_custom.simulated_krishi_sevak_alert)
