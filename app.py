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

SUPPORTED_LANGUAGES: dict[str, str] = {
    "English": "en",
    "मराठी (Marathi)": "mr",
    "हिंदी (Hindi)": "hi",
    "தமிழ் (Tamil)": "ta",
    "తెలుగు (Telugu)": "te",
    "ಕನ್ನಡ (Kannada)": "kn",
    "বাংলা (Bengali)": "bn",
    "ગુજરાતી (Gujarati)": "gu",
    "Español (Spanish)": "es",
}

UI_TEXT: dict[str, dict[str, str]] = {
    "en": {
        "app_title": "🌾 Kisan Kavach — Proactive Farmer Distress & Relief Agent",
        "subtitle": "Human-in-the-loop distress triage, scheme guidance & crisis support (Prototype)",
        "language_label": "Select Language / भाषा निवडा / भाषा चुनें",
        "helpline_banner": "24/7 Support: Tele-MANAS 14416 (Mental Health) | Kisan Call Center 1800-180-1551",
        "run_agent": "🚀 Check Relief & Support Options",
        "run_custom": "🧪 Check Custom Farm Situation",
        "olostep_toggle": "Fetch fresh online scheme & mandi updates (uses web credits)",
        "region_note": "Note: Current scheme rules are tailored to Maharashtra/India; crisis numbers shown apply to India unless localized.",
        "live_web_heading": "🌐 Latest Web Updates",
    },
    "mr": {
        "app_title": "🌾 किसान कवच — शेतकरी तणाव ओळख व मदत प्रणाली",
        "subtitle": "मानवी देखरेखीखाली तणाव तपासणी, योजना मार्गदर्शन व तातडीची मदत (नमुना आवृत्ती)",
        "language_label": "भाषा निवडा / Select Language",
        "helpline_banner": "२४x७ मदत: टेली-मानस १४४१६ | किसान कॉल सेंटर १८००-१८०-१५५१",
        "run_agent": "🚀 मदत व योजना माहिती तपासा",
        "run_custom": "🧪 सानुकूल शेती परिस्थिती तपासा",
        "olostep_toggle": "नवीनतम ऑनलाइन योजना व बाजार माहिती घ्या (क्रेडिट वापरते)",
        "region_note": "नोंद: सद्य योजना माहिती प्रामुख्याने महाराष्ट्र/भारतासाठी आहे; आपत्कालीन क्रमांक स्थानिक नियमांनुसार बदलू शकतात.",
        "live_web_heading": "🌐 ताजी वेब माहिती",
    },
    "hi": {
        "app_title": "🌾 किसान कवच — किसान संकट पहचान व सहायता एजेंट",
        "subtitle": "मानवी निगरानी के साथ संकट आकलन, योजना मार्गदर्शन और सहायता (प्रोटोटाइप)",
        "language_label": "भाषा चुनें / Select Language",
        "helpline_banner": "24x7 सहायता: टेली-मानस 14416 | किसान कॉल सेंटर 1800-180-1551",
        "run_agent": "🚀 सहायता व योजना विकल्प देखें",
        "run_custom": "🧪 कस्टम स्थिति की जांच करें",
        "olostep_toggle": "ताज़ा ऑनलाइन योजना व मंडी जानकारी लें (क्रेडिट का उपयोग होगा)",
        "region_note": "नोट: वर्तमान योजना नियम महाराष्ट्र/भारत के लिए हैं; आपातकालीन नंबर क्षेत्र के अनुसार अलग हो सकते हैं।",
        "live_web_heading": "🌐 ताज़ा वेब जानकारी",
    },
    "ta": {
        "app_title": "🌾 கிசான் கவாச் — விவசாய நெருக்கடி & உதவி முகவர்",
        "subtitle": "மனித வழிகாட்டுதலுடன் கூடிய நெருக்கடி மதிப்பீடு மற்றும் திட்ட வழிகாட்டுதல் (முன்மாதிரி)",
        "language_label": "மொழியைத் தேர்ந்தெடுக்கவும்",
        "helpline_banner": "24/7 உதவி: டெலி-மானஸ் 14416 | கிசான் கால் சென்டர் 1800-180-1551",
        "run_agent": "🚀 உதவி மற்றும் திட்ட விவரங்களைப் பார்க்கவும்",
        "run_custom": "🧪 தனிப்பயன் சூழ்நிலையை சரிபார்க்கவும்",
        "olostep_toggle": "புதிய ஆன்லைன் திட்டம் & சந்தை தகவல்களைப் பெறுக (கிரெடிட் பயன்படுத்தப்படும்)",
        "region_note": "குறிப்பு: தற்போதைய திட்ட விதிகள் மகாராஷ்டிரா/இந்தியாவுக்கானவை; அவசர எண்கள் பிராந்தியத்திற்கு ஏற்ப மாறுபடலாம்.",
        "live_web_heading": "🌐 புதிய இணையத் தகவல்",
    },
    "te": {
        "app_title": "🌾 కిసాన్ కవచ్ — రైతు సంక్షోభ గుర్తింపు & సహాయ ఏజెంట్",
        "subtitle": "మానవ పర్యవేక్షణతో సంక్షోభ అంచనా, పథకాల సమాచారం & సహాయం (ప్రోటోటైప్)",
        "language_label": "భాషను ఎంచుకోండి",
        "helpline_banner": "24/7 సహాయం: టెలి-మానస్ 14416 | కిసాన్ కాల్ సెంటర్ 1800-180-1551",
        "run_agent": "🚀 సహాయం మరియు పథకాల వివరాలు చూడండి",
        "run_custom": "🧪 అనుకూల పరిస్థితిని తనిఖీ చేయండి",
        "olostep_toggle": "తాజా ఆన్‌లైన్ పథకం & మార్కెట్ సమాచారం పొందండి (క్రెడిట్స్ ఉపయోగిస్తుంది)",
        "region_note": "గమనిక: ప్రస్తుత పథక నియమాలు మహారాష్ట్ర/భారత్ కోసం రూపొందించబడ్డాయి.",
        "live_web_heading": "🌐 తాజా వెబ్ సమాచారం",
    },
    "kn": {
        "app_title": "🌾 ಕಿಸಾನ್ ಕವಚ — ರೈತ ಸಂಕಷ್ಟ ಗುರುತಿಸುವಿಕೆ ಮತ್ತು ನೆರವು ಏಜೆಂಟ್",
        "subtitle": "ಮಾನವ ಮೇಲ್ವಿಚಾರಣೆಯೊಂದಿಗೆ ಸಂಕಷ್ಟ ಮೌಲ್ಯಮಾಪನ ಮತ್ತು ಯೋಜನೆ ಮಾರ್ಗದರ್ಶನ (ಮಾದರಿ)",
        "language_label": "ಭಾಷೆಯನ್ನು ಆಯ್ಕೆಮಾಡಿ",
        "helpline_banner": "24/7 ಸಹಾಯ: ಟೆಲಿ-ಮಾನಸ್ 14416 | ಕಿಸಾನ್ ಕಾಲ್ ಸೆಂಟರ್ 1800-180-1551",
        "run_agent": "🚀 ನೆರವು ಮತ್ತು ಯೋಜನೆ ವಿವರಗಳನ್ನು ಪರಿಶೀಲಿಸಿ",
        "run_custom": "🧪 ಕಸ್ಟಮ್ ಸನ್ನಿವೇಶವನ್ನು ಪರಿಶೀಲಿಸಿ",
        "olostep_toggle": "ಇತ್ತೀಚಿನ ಆನ್‌ಲೈನ್ ಯೋಜನೆ ಮತ್ತು ಮಾರುಕಟ್ಟೆ ಮಾಹಿತಿ ಪಡೆಯಿರಿ (ಕ್ರೆಡಿಟ್ ಬಳಸುತ್ತದೆ)",
        "region_note": "ಗಮನಿಸಿ: ಪ್ರಸ್ತುತ ಯೋಜನಾ ನಿಯಮಗಳು ಮಹಾರಾಷ್ಟ್ರ/ಭಾರತಕ್ಕೆ ಸಂಬಂಧಿಸಿವೆ.",
        "live_web_heading": "🌐 ಇತ್ತೀಚಿನ ವೆಬ್ ಮಾಹಿತಿ",
    },
    "bn": {
        "app_title": "🌾 কিষাণ কবচ — কৃষক সংকট শনাক্তকরণ ও সহায়তা এজেন্ট",
        "subtitle": "মানব তত্ত্বাবধানে সংকট মূল্যায়ন, প্রকল্প নির্দেশিকা ও সহায়তা (প্রোটোটাইপ)",
        "language_label": "ভাষা নির্বাচন করুন",
        "helpline_banner": "২৪/৭ সহায়তা: টেলি-মানস ১৪৪১৬ | কিষাণ কল সেন্টার ১৮০০-১৮০-১৫৫১",
        "run_agent": "🚀 সহায়তা ও প্রকল্পের তথ্য দেখুন",
        "run_custom": "🧪 কাস্টম পরিস্থিতি যাচাই করুন",
        "olostep_toggle": "সর্বশেষ অনলাইন প্রকল্প ও বাজার তথ্য নিন (ক্রেডিট ব্যবহার করে)",
        "region_note": "দ্রষ্টব্য: বর্তমান প্রকল্পের নিয়মাবলী মহারাষ্ট্র/ভারতের জন্য প্রযোজ্য।",
        "live_web_heading": "🌐 সর্বশেষ ওয়েব তথ্য",
    },
    "gu": {
        "app_title": "🌾 કિસાન કવચ — ખેડૂત સંકટ ઓળખ અને સહાય એજન્ટ",
        "subtitle": "માનવ દેખરેખ સાથે સંકટ મૂલ્યાંકન, યોજના માર્ગદર્શન અને સહાય (પ્રોટોટાઇપ)",
        "language_label": "ભાષા પસંદ કરો",
        "helpline_banner": "24/7 સહાય: ટેલી-માનસ 14416 | કિસાન કૉલ સેન્ટર 1800-180-1551",
        "run_agent": "🚀 સહાય અને યોજના વિગતો તપાસો",
        "run_custom": "🧪 કસ્ટમ પરિસ્થિતિ ચકાસો",
        "olostep_toggle": "તાજેતરની ઓનલાઇન યોજના અને બજાર માહિતી મેળવો (ક્રેડિટ વાપરે છે)",
        "region_note": "નોંધ: વર્તમાન યોજના નિયમો મહારાષ્ટ્ર/ભારત માટે છે.",
        "live_web_heading": "🌐 તાજેતરની વેબ માહિતી",
    },
    "es": {
        "app_title": "🌾 Kisan Kavach — Agente de Detección de Estrés y Apoyo Agrícola",
        "subtitle": "Evaluación de estrés con supervisión humana, orientación de ayudas y apoyo (Prototipo)",
        "language_label": "Seleccionar idioma",
        "helpline_banner": "Apoyo 24/7: Tele-MANAS 14416 | Kisan Call Center 1800-180-1551 (India)",
        "run_agent": "🚀 Ver Opciones de Apoyo y Ayudas",
        "run_custom": "🧪 Evaluar Situación Personalizada",
        "olostep_toggle": "Buscar actualizaciones web recientes (usa créditos)",
        "region_note": "Nota: Las reglas de esquemas actuales corresponden a Maharashtra/India; verifique las líneas de emergencia locales en su país.",
        "live_web_heading": "🌐 Actualizaciones Web Recientes",
    },
}


def t(lang_code: str, key: str) -> str:
    """Returns translated text for lang_code with automatic fallback to English."""
    return UI_TEXT.get(lang_code, UI_TEXT["en"]).get(key, UI_TEXT["en"].get(key, key))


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


def render_live_web_context(live_ctx: dict, lang_code: str) -> None:
    """Renders live web grounding results or offline fallback cleanly."""
    st.markdown(f"#### {t(lang_code, 'live_web_heading')}")
    if live_ctx.get("live"):
        st.success("Fresh web context loaded")
        if live_ctx.get("summary"):
            st.markdown(live_ctx["summary"])
    else:
        st.info(live_ctx.get("summary", "Offline/curated guidance active."))

    for src in live_ctx.get("sources") or []:
        url = src.get("url") if isinstance(src, dict) else getattr(src, "url", None)
        title = (
            (src.get("title") if isinstance(src, dict) else getattr(src, "title", None))
            or url
        )
        if url:
            st.markdown(f"- [{title}]({url})")


# Top Language Selector (Accessible right away on mobile and desktop)
selected_lang_label = st.selectbox(
    UI_TEXT["en"]["language_label"],
    options=list(SUPPORTED_LANGUAGES.keys()),
    index=0,
)
lang_code = SUPPORTED_LANGUAGES[selected_lang_label]

gemini_key = get_secret_or_env("GEMINI_API_KEY")
olostep_key = get_secret_or_env("OLOSTEP_API_KEY")

# Clean Sidebar: Guardrails, Optional Live Lookup Toggle & Helplines
with st.sidebar:
    st.header("🛡️ Ethical & DPDP Guardrails")
    st.info(
        "**100% Synthetic Data Only**\n\n"
        "- No real farmer PII or land records.\n"
        "- **No Medical Diagnosis:** Immediate human helpline routing only.\n"
        "- **Human-in-the-Loop:** Draft-only scheme checklists (no auto-submission) & simulated alerts."
    )

    st.divider()
    use_olostep_live = st.checkbox(
        t(lang_code, "olostep_toggle"),
        value=False,
        help="Keep unchecked while adjusting sliders so you conserve web credits.",
    )

    st.divider()
    st.markdown(
        "**Verified Emergency Helplines**\n"
        "- **Tele-MANAS:** `14416` (24x7 Mental Health)\n"
        "- **Kisan Call Center:** `1800-180-1551`"
    )

# Main Header & Immediate Helpline Banner
st.title(t(lang_code, "app_title"))
st.caption(
    f"{t(lang_code, 'subtitle')} | Homingo Hack Days (Track: Agents — Statement A3) | "
    "Modeled on ICAR-CRIDA's Farmers Distress Index"
)
st.warning(f"📞 **{t(lang_code, 'helpline_banner')}**")
st.caption(t(lang_code, "region_note"))

# Load & Score Dataset (Step 1 Batch Overview)
scored_df = run_batch_scoring("data/sample_farmers.csv")
raw_df = pd.read_csv("data/sample_farmers.csv")

# Top KPI Summary Metrics
counts = scored_df["risk_level"].value_counts().to_dict()
col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Synthetic Profiles", len(scored_df))
col2.metric("Severe Distress Cases", counts.get("Severe", 0))
col3.metric("Moderate Distress Cases", counts.get("Moderate", 0))
col4.metric("Low Risk Cases", counts.get("Low", 0))

st.divider()

tab1, tab2 = st.tabs(["📋 Evaluate Synthetic Cohort (20 Farmers)", "🧪 Custom Scenario Simulator"])

with tab1:
    st.subheader("Select a Synthetic Maharashtra Farmer Profile")
    farmer_options = [
        f"{row['farmer_id']} — {row['synthetic_label']} ({row['taluka']}, {row['district']} | {row['primary_crop']} | {row['risk_level']})"
        for _, row in scored_df.iterrows()
    ]
    selected_option = st.selectbox("Choose profile to run 3-Step Agent Pipeline:", farmer_options)
    selected_id = selected_option.split(" — ")[0].strip()

    raw_row = raw_df[raw_df["farmer_id"] == selected_id].iloc[0].to_dict()
    assessment = score_farmer_record(raw_row).to_dict()

    farmer_note = st.text_area(
        "Farmer Field Note / Message (English, Marathi, or Hindi):",
        value=str(raw_row.get("notes", "")),
        height=80,
    )

    if st.button(t(lang_code, "run_agent"), type="primary", key="run_cohort"):
        effective_olostep_key = olostep_key if use_olostep_live else None

        st.markdown("### Step 1: ICAR-CRIDA Distress Risk Scoring")
        s1_c1, s1_c2, s1_c3 = st.columns(3)
        s1_c1.metric("Distress Index Score", f"{assessment['distress_score']} / 100")
        s1_c2.metric("Risk Classification", assessment["risk_level"])
        s1_c3.metric("Crisis Escalation Flag", "YES" if assessment["triggers_crisis_escalation"] else "NO")
        st.write(f"**Rationale:** {assessment['rationale']}")
        st.write(f"**Primary Stress Drivers:** {', '.join(assessment['primary_drivers'])}")

        st.markdown("---")
        st.markdown("### Step 2: Automated Relief & Scheme Action (Draft-Only)")
        step2_res = run_step2_scheme_action(
            assessment,
            olostep_api_key=effective_olostep_key,
            gemini_api_key=gemini_key,
        )
        st.info(step2_res.ai_guidance_note)
        render_live_web_context(step2_res.live_web_context, lang_code)

        for scheme in step2_res.matched_schemes:
            with st.expander(f"✅ {scheme['name']} ({scheme['scheme_id']})", expanded=True):
                st.write(f"**Eligibility:** {scheme['eligibility_summary']}")
                st.write(f"**Benefit:** {scheme['benefit_summary']}")
                st.write(f"**Action Window:** {scheme['action_window']}")
                st.write(f"**Official Portal:** {scheme['official_portal']}")

        st.write("**DPDP-Safe Draft Claim Checklist (Requires Human Verification):**")
        st.json(step2_res.draft_claim_checklist)

        st.markdown("---")
        st.markdown("### Step 3: Human Escalation & Multilingual Helpline Routing")
        step3_res = run_step3_crisis_router(assessment, farmer_note)

        if step3_res.crisis_detected:
            st.error(
                f"🚨 **{step3_res.escalation_priority}** | Language Detected: **{step3_res.detected_language}**"
            )
            st.warning(step3_res.supportive_farmer_message)
        else:
            st.success(
                f"✅ **{step3_res.escalation_priority}** | Language Detected: **{step3_res.detected_language}**"
            )
            st.write(step3_res.supportive_farmer_message)

        h_col1, h_col2 = st.columns(2)
        with h_col1:
            st.write("**Verified Human Helplines:**")
            st.table(pd.DataFrame(step3_res.verified_helplines))
        with h_col2:
            st.write("**Simulated Krishi Sevak Alert (Sandbox Only):**")
            st.json(step3_res.simulated_krishi_sevak_alert)

    with st.expander("📊 View Full 20-Farmer Scored Dataset"):
        st.dataframe(scored_df, use_container_width=True)

with tab2:
    st.subheader("Simulate a Custom Synthetic Scenario")
    c1, c2, c3 = st.columns(3)
    sim_district = c1.text_input("District", value="Yavatmal")
    sim_taluka = c2.text_input("Taluka", value="Pusad")
    sim_crop = c3.text_input("Primary Crop", value="Cotton")

    s1, s2, s3, s4 = st.columns(4)
    crop_loss = s1.slider("Crop Loss (%)", 0, 100, 75)
    weather_anom = s2.slider("Weather Anomaly (0-100)", 0, 100, 82)
    mandi_drop = s3.slider("Mandi Price Drop (%)", 0, 60, 40)
    debt_press = s4.slider("Debt Pressure (0-100)", 0, 100, 80)

    custom_msg = st.text_area(
        "Farmer Message (Try English, Marathi, or Hindi):",
        value="दुष्काळामुळे पीक पूर्ण गेले आहे, खूप तणाव आहे, काहीच उरले नाही.",
    )

    if st.button(t(lang_code, "run_custom"), type="primary", key="run_custom"):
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
        )
        s3_custom = run_step3_crisis_router(custom_assessment, custom_msg)

        st.metric(
            "Computed Distress Score",
            f"{custom_assessment['distress_score']} / 100 ({custom_assessment['risk_level']})",
        )
        st.info(s2_custom.ai_guidance_note)
        render_live_web_context(s2_custom.live_web_context, lang_code)

        if s3_custom.crisis_detected:
            st.error(s3_custom.supportive_farmer_message)
        else:
            st.success(s3_custom.supportive_farmer_message)
        st.json(s3_custom.simulated_krishi_sevak_alert)
