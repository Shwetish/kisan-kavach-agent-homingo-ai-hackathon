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

INSTANT_DICT: dict[str, dict[str, str]] = {
    "mr": {
        "Kisan Kavach — Proactive Farmer Distress & Relief Agent": "किसान कवच — शेतकरी तणाव ओळख व मदत प्रणाली",
        "Human-in-the-loop distress triage, scheme guidance & crisis support (Prototype)": "मानवी देखरेखीखाली तणाव तपासणी, योजना मार्गदर्शन व मदत प्रणाली (नमुना आवृत्ती)",
        "Homingo Hack Days (Track: Agents — Statement A3)": "होमिंगो हॅक डेज (ट्रॅक: एजंट्स — स्टेटमेंट A3)",
        "Modeled on ICAR-CRIDA's Farmers Distress Index": "ICAR-CRIDA शेतकरी तणाव निर्देशांकावर आधारित",
        "24/7 Support: Tele-MANAS 14416 (Mental Health) | Kisan Call Center 1800-180-1551": "२४x७ मदत: टेली-मानस १४४१६ (मानसिक आरोग्य) | किसान कॉल सेंटर १८००-१८०-१५५१",
        "Note: Current scheme rules are tailored to Maharashtra/India; crisis numbers shown apply to India unless localized.": "नोंद: सद्य योजना नियम महाराष्ट्र/भारतासाठी आहेत; आपत्कालीन क्रमांक भारतासाठी लागू आहेत.",
        "Ethical & DPDP Guardrails": "नैतिक व DPDP सुरक्षितता नियम",
        "100% Synthetic Data Only": "फक्त १००% नमुना (Synthetic) माहिती",
        "No real farmer PII or land records.": "कोणतीही खरी वैयक्तिक माहिती किंवा ७/१२ नोंदी वापरल्या नाहीत.",
        "No Medical Diagnosis: Immediate human helpline routing only.": "वैद्यकीय निदान नाही: थेट तज्ज्ञ हेल्पलाइनकडे मार्गदर्शन.",
        "Human-in-the-Loop: Draft-only scheme checklists (no auto-submission) & simulated alerts.": "मानवी पडताळणी आवश्यक: फक्त मसुदा यादी (स्वयंचलित अर्ज नाही) व नमुना सूचना.",
        "Fetch fresh online scheme & mandi updates (uses web credits)": "नवीनतम ऑनलाइन योजना व बाजार माहिती घ्या (क्रेडिट वापरते)",
        "Keep unchecked while adjusting sliders so you conserve web credits.": "क्रेडिट वाचवण्यासाठी गरज नसताना हे टिक न केलेले ठेवा.",
        "Verified Emergency Helplines": "खात्रीशीर आपत्कालीन हेल्पलाइन",
        "(24x7 Mental Health)": "(२४x७ मानसिक आरोग्य मदत)",
        "Total Synthetic Profiles": "एकूण नमुना शेतकरी नोंदणी",
        "Severe Distress Cases": "तीव्र तणाव प्रकरणे",
        "Moderate Distress Cases": "मध्यम तणाव प्रकरणे",
        "Low Risk Cases": "कमी जोखीम प्रकरणे",
        "Evaluate Synthetic Cohort (20 Farmers)": "२० नमुना शेतकऱ्यांची तपासणी",
        "Custom Scenario Simulator": "स्वतंत्र परिस्थिती तपासा",
        "Select a Synthetic Maharashtra Farmer Profile": "महाराष्ट्रातील नमुना शेतकरी प्रोफाइल निवडा",
        "Choose profile to run 3-Step Agent Pipeline:": "३-टप्प्यांची मदत प्रक्रिया चालवण्यासाठी प्रोफाइल निवडा:",
        "Farmer Field Note / Message (English, Marathi, or Hindi):": "शेतकरी नोंद / संदेश (इंग्रजी, मराठी किंवा हिंदी):",
        "Check Relief & Support Options": "मदत व योजना माहिती तपासा",
        "Step 1: ICAR-CRIDA Distress Risk Scoring": "टप्पा १: ICAR-CRIDA शेतकरी तणाव गुणांकन",
        "Distress Index Score": "तणाव निर्देशांक गुण",
        "Risk Classification": "जोखीम स्तर",
        "Crisis Escalation Flag": "तातडीची मदत गरज",
        "YES": "होय",
        "NO": "नाही",
        "Low": "कमी",
        "Moderate": "मध्यम",
        "Severe": "तीव्र",
        "Rationale:": "स्पष्टीकरण:",
        "Primary Stress Drivers:": "मुख्य तणावाची कारणे:",
        "Mandi Price Drop": "बाजारभावातील घट",
        "Weather Anomaly": "हवामानातील बदल",
        "Crop Loss": "पीक नुकसान",
        "Debt Pressure": "कर्जाचा ताण",
        "Step 2: Automated Relief & Scheme Action (Draft-Only)": "टप्पा २: योजना व मदत मार्गदर्शन (फक्त मसुदा)",
        "Latest Web Updates": "ताजी वेब माहिती",
        "Fresh web context loaded": "नवीन वेब माहिती उपलब्ध झाली",
        "Eligibility:": "पात्रता:",
        "Benefit:": "मिळणारा लाभ:",
        "Action Window:": "अर्जाचा कालावधी:",
        "Official Portal:": "अधिकृत संकेतस्थळ:",
        "DPDP-Safe Draft Claim Checklist (Requires Human Verification):": "सुरक्षित मसुदा तपासणी यादी (अधिकाऱ्याची पडताळणी आवश्यक):",
        "Step 3: Human Escalation & Multilingual Helpline Routing": "टप्पा ३: तज्ज्ञ मदत व हेल्पलाइन मार्गदर्शन",
        "Selected Language:": "निवडलेली भाषा:",
        "Verified Human Helplines:": "खात्रीशीर मदत क्रमांक:",
        "Simulated Krishi Sevak Alert (Sandbox Only):": "नमुना कृषी सेवक सूचना (फक्त चाचणीसाठी):",
        "View Full 20-Farmer Scored Dataset": "सर्व २० शेतकऱ्यांची सविस्तर यादी पहा",
        "Simulate a Custom Synthetic Scenario": "स्वतःची शेती परिस्थिती तपासा",
        "District": "जिल्हा",
        "Taluka": "तालुका",
        "Primary Crop": "मुख्य पीक",
        "Crop Loss (%)": "पीक नुकसान (%)",
        "Weather Anomaly (0-100)": "हवामान बदल (०-१००)",
        "Mandi Price Drop (%)": "बाजारभाव घट (%)",
        "Debt Pressure (0-100)": "कर्जाचा ताण (०-१००)",
        "Farmer Message (Try English, Marathi, or Hindi):": "शेतकरी संदेश (इंग्रजी, मराठी किंवा हिंदीमध्ये लिहा):",
        "Check Custom Farm Situation": "परिस्थिती तपासा",
        "Computed Distress Score": "मोजलेला तणाव गुण",
    },
    "hi": {
        "Kisan Kavach — Proactive Farmer Distress & Relief Agent": "किसान कवच — किसान संकट पहचान व सहायता एजेंट",
        "Human-in-the-loop distress triage, scheme guidance & crisis support (Prototype)": "मानवी निगरानी के साथ संकट आकलन, योजना मार्गदर्शन और सहायता (प्रोटोटाइप)",
        "Homingo Hack Days (Track: Agents — Statement A3)": "होमिंगो हैक डेज (ट्रैक: एजेंट्स — स्टेटमेंट A3)",
        "Modeled on ICAR-CRIDA's Farmers Distress Index": "ICAR-CRIDA किसान संकट सूचकांक पर आधारित",
        "24/7 Support: Tele-MANAS 14416 (Mental Health) | Kisan Call Center 1800-180-1551": "24/7 सहायता: टेली-मानस 14416 (मानसिक स्वास्थ्य) | किसान कॉल सेंटर 1800-180-1551",
        "Note: Current scheme rules are tailored to Maharashtra/India; crisis numbers shown apply to India unless localized.": "नोट: वर्तमान योजना नियम महाराष्ट्र/भारत के लिए हैं; आपातकालीन नंबर भारत के लिए लागू हैं।",
        "Ethical & DPDP Guardrails": "नैतिक व DPDP सुरक्षा नियम",
        "100% Synthetic Data Only": "केवल 100% सिंथेटिक डेटा",
        "No real farmer PII or land records.": "कोई वास्तविक व्यक्तिगत जानकारी या भूमि रिकॉर्ड नहीं।",
        "No Medical Diagnosis: Immediate human helpline routing only.": "चिकित्सा निदान नहीं: केवल प्रमाणित हेल्पलाइन पर मार्गदर्शन।",
        "Human-in-the-Loop: Draft-only scheme checklists (no auto-submission) & simulated alerts.": "मानवी सत्यापन आवश्यक: केवल ड्राफ्ट चेकलिस्ट (स्वतः आवेदन नहीं) व सिम्युलेटेड अलर्ट।",
        "Fetch fresh online scheme & mandi updates (uses web credits)": "ताज़ा ऑनलाइन योजना व मंडी जानकारी लें (क्रेडिट का उपयोग होगा)",
        "Keep unchecked while adjusting sliders so you conserve web credits.": "क्रेडिट बचाने के लिए ज़रूरत न होने पर इसे अनचेक रखें।",
        "Verified Emergency Helplines": "प्रमाणित आपातकालीन हेल्पलाइन",
        "(24x7 Mental Health)": "(24x7 मानसिक स्वास्थ्य सहायता)",
        "Total Synthetic Profiles": "कुल सिंथेटिक प्रोफाइल",
        "Severe Distress Cases": "गंभीर संकट मामले",
        "Moderate Distress Cases": "मध्यम संकट मामले",
        "Low Risk Cases": "कम जोखिम मामले",
        "Evaluate Synthetic Cohort (20 Farmers)": "20 सिंथेटिक किसानों का मूल्यांकन",
        "Custom Scenario Simulator": "कस्टम स्थिति सिम्युलेटर",
        "Select a Synthetic Maharashtra Farmer Profile": "महाराष्ट्र के सिंथेटिक किसान प्रोफाइल चुनें",
        "Choose profile to run 3-Step Agent Pipeline:": "3-चरणीय प्रक्रिया चलाने के लिए प्रोफाइल चुनें:",
        "Farmer Field Note / Message (English, Marathi, or Hindi):": "किसान नोट / संदेश (अंग्रेज़ी, मराठी या हिंदी):",
        "Check Relief & Support Options": "सहायता व योजना विकल्प देखें",
        "Step 1: ICAR-CRIDA Distress Risk Scoring": "चरण 1: ICAR-CRIDA संकट जोखिम स्कोरिंग",
        "Distress Index Score": "संकट सूचकांक स्कोर",
        "Risk Classification": "जोखिम श्रेणी",
        "Crisis Escalation Flag": "आपातकालीन संकेत",
        "YES": "हाँ",
        "NO": "नहीं",
        "Low": "कम",
        "Moderate": "मध्यम",
        "Severe": "गंभीर",
        "Rationale:": "कारण:",
        "Primary Stress Drivers:": "मुख्य तनाव कारक:",
        "Mandi Price Drop": "मंडी भाव में गिरावट",
        "Weather Anomaly": "मौसम में बदलाव",
        "Crop Loss": "फसल नुकसान",
        "Debt Pressure": "कर्ज़ का दबाव",
        "Step 2: Automated Relief & Scheme Action (Draft-Only)": "चरण 2: योजना व सहायता मार्गदर्शन (केवल ड्राफ्ट)",
        "Latest Web Updates": "ताज़ा वेब जानकारी",
        "Fresh web context loaded": "ताज़ा वेब जानकारी लोड हो गई",
        "Eligibility:": "पात्रता:",
        "Benefit:": "लाभ:",
        "Action Window:": "आवेदन समय-सीमा:",
        "Official Portal:": "आधिकारिक पोर्टल:",
        "DPDP-Safe Draft Claim Checklist (Requires Human Verification):": "ड्राफ्ट दावा चेकलिस्ट (मानवी सत्यापन आवश्यक):",
        "Step 3: Human Escalation & Multilingual Helpline Routing": "चरण 3: विशेषज्ञ सहायता व हेल्पलाइन मार्गदर्शन",
        "Selected Language:": "चयनित भाषा:",
        "Verified Human Helplines:": "प्रमाणित हेल्पलाइन नंबर:",
        "Simulated Krishi Sevak Alert (Sandbox Only):": "सिम्युलेटेड कृषि सेवक अलर्ट (केवल सैंडबॉक्स):",
        "View Full 20-Farmer Scored Dataset": "सभी 20 किसानों का डेटा देखें",
        "Simulate a Custom Synthetic Scenario": "कस्टम कृषि स्थिति जांचें",
        "District": "ज़िला",
        "Taluka": "तालुका",
        "Primary Crop": "मुख्य फ़सल",
        "Crop Loss (%)": "फ़सल नुकसान (%)",
        "Weather Anomaly (0-100)": "मौसम बदलाव (0-100)",
        "Mandi Price Drop (%)": "मंडी भाव गिरावट (%)",
        "Debt Pressure (0-100)": "कर्ज़ दबाव (0-100)",
        "Farmer Message (Try English, Marathi, or Hindi):": "किसान संदेश (अंग्रेज़ी, मराठी या हिंदी आज़माएं):",
        "Check Custom Farm Situation": "कस्टम स्थिति की जांच करें",
        "Computed Distress Score": "गणना किया गया संकट स्कोर",
    },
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
def _gemini_translate(text: str, target_language: str) -> str:
    key = get_secret_or_env("GEMINI_API_KEY")
    if not key:
        return text
    try:
        from google import genai

        client = genai.Client(api_key=key)
        prompt = (
            f"Translate this text into simple, natural {target_language} for an Indian farmer. "
            f"Keep numbers, URLs, and helpline numbers (14416, 1800-180-1551) unchanged. "
            f"Return ONLY the translated text:\n\n{text}"
        )
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        out = (getattr(response, "text", None) or "").strip()
        return out or text
    except Exception:
        return text


def tr(text: str, lang_code: str, target_language: str) -> str:
    if not text or lang_code == "en":
        return text
    lang_map = INSTANT_DICT.get(lang_code, {})
    if text in lang_map:
        return lang_map[text]
    for k, v in lang_map.items():
        if k in text:
            text = text.replace(k, v)
    if lang_code in {"mr", "hi"}:
        return text
    return _gemini_translate(text, target_language)


def _translate_helpline_rows(helplines: list | None, lang_code: str, target_language: str) -> list[dict]:
    if not helplines:
        return []
    translated_rows: list[dict] = []
    for item in helplines:
        if isinstance(item, dict):
            translated_rows.append({
                tr(str(k), lang_code, target_language): (
                    v if str(k).lower() in {"number", "phone", "helpline_number"} else tr(str(v), lang_code, target_language)
                )
                for k, v in item.items()
            })
        else:
            translated_rows.append({"Helpline": tr(str(item), lang_code, target_language)})
    return translated_rows


def render_live_web_context(live_ctx: dict, lang_code: str, target_language: str) -> None:
    st.markdown(f"#### 🌐 {tr('Latest Web Updates', lang_code, target_language)}")
    if live_ctx.get("live"):
        st.success(tr("Fresh web context loaded", lang_code, target_language))
        if live_ctx.get("summary"):
            st.markdown(tr(str(live_ctx["summary"]), lang_code, target_language))
    else:
        st.info(tr(str(live_ctx.get("summary", "Offline/curated guidance active.")), lang_code, target_language))

    for src in live_ctx.get("sources") or []:
        url = src.get("url") if isinstance(src, dict) else getattr(src, "url", None)
        title = (
            (src.get("title") if isinstance(src, dict) else getattr(src, "title", None))
            or url
        )
        if url:
            st.markdown(f"- [{tr(str(title), lang_code, target_language)}]({url})")


selected_lang_label = st.selectbox(
    "Select Language / भाषा निवडा / भाषा चुनें",
    options=list(SUPPORTED_LANGUAGES.keys()),
    index=0,
)
lang_code, target_language = SUPPORTED_LANGUAGES[selected_lang_label]

gemini_key = get_secret_or_env("GEMINI_API_KEY")
olostep_key = get_secret_or_env("OLOSTEP_API_KEY")

with st.sidebar:
    st.header(f"🛡️ {tr('Ethical & DPDP Guardrails', lang_code, target_language)}")
    st.info(
        f"**{tr('100% Synthetic Data Only', lang_code, target_language)}**\n\n"
        f"- {tr('No real farmer PII or land records.', lang_code, target_language)}\n"
        f"- **{tr('No Medical Diagnosis:', lang_code, target_language)}** "
        f"{tr('Immediate human helpline routing only.', lang_code, target_language).replace('No Medical Diagnosis: ', '')}\n"
        f"- **{tr('Human-in-the-Loop:', lang_code, target_language)}** "
        f"{tr('Draft-only scheme checklists (no auto-submission) & simulated alerts.', lang_code, target_language)}"
    )

    st.divider()
    use_olostep_live = st.checkbox(
        tr("Fetch fresh online scheme & mandi updates (uses web credits)", lang_code, target_language),
        value=False,
        help=tr("Keep unchecked while adjusting sliders so you conserve web credits.", lang_code, target_language),
    )

    st.divider()
    st.markdown(
        f"**{tr('Verified Emergency Helplines', lang_code, target_language)}**\n"
        f"- **Tele-MANAS:** `14416` {tr('(24x7 Mental Health)', lang_code, target_language)}\n"
        f"- **Kisan Call Center:** `1800-180-1551`"
    )

st.title(f"🌾 {tr('Kisan Kavach — Proactive Farmer Distress & Relief Agent', lang_code, target_language)}")
st.caption(
    f"{tr('Human-in-the-loop distress triage, scheme guidance & crisis support (Prototype)', lang_code, target_language)} | "
    f"{tr('Homingo Hack Days (Track: Agents — Statement A3)', lang_code, target_language)} | "
    f"{tr(\"Modeled on ICAR-CRIDA's Farmers Distress Index\", lang_code, target_language)}"
)
st.warning(
    f"📞 **{tr('24/7 Support: Tele-MANAS 14416 (Mental Health) | Kisan Call Center 1800-180-1551', lang_code, target_language)}**"
)
st.caption(
    tr(
        "Note: Current scheme rules are tailored to Maharashtra/India; crisis numbers shown apply to India unless localized.",
        lang_code,
        target_language,
    )
)

scored_df = run_batch_scoring("data/sample_farmers.csv")
raw_df = pd.read_csv("data/sample_farmers.csv")

counts = scored_df["risk_level"].value_counts().to_dict()
col1, col2, col3, col4 = st.columns(4)
col1.metric(tr("Total Synthetic Profiles", lang_code, target_language), len(scored_df))
col2.metric(tr("Severe Distress Cases", lang_code, target_language), counts.get("Severe", 0))
col3.metric(tr("Moderate Distress Cases", lang_code, target_language), counts.get("Moderate", 0))
col4.metric(tr("Low Risk Cases", lang_code, target_language), counts.get("Low", 0))

st.divider()

tab1, tab2 = st.tabs([
    f"📋 {tr('Evaluate Synthetic Cohort (20 Farmers)', lang_code, target_language)}",
    f"🧪 {tr('Custom Scenario Simulator', lang_code, target_language)}",
])

with tab1:
    st.subheader(tr("Select a Synthetic Maharashtra Farmer Profile", lang_code, target_language))
    farmer_options = [
        f"{row['farmer_id']} — {row['synthetic_label']} ({row['taluka']}, {row['district']} | {row['primary_crop']} | {tr(str(row['risk_level']), lang_code, target_language)})"
        for _, row in scored_df.iterrows()
    ]
    selected_option = st.selectbox(
        tr("Choose profile to run 3-Step Agent Pipeline:", lang_code, target_language),
        farmer_options,
    )
    selected_id = selected_option.split(" — ")[0].strip()

    raw_row = raw_df[raw_df["farmer_id"] == selected_id].iloc[0].to_dict()
    assessment = score_farmer_record(raw_row).to_dict()

    farmer_note = st.text_area(
        tr("Farmer Field Note / Message (English, Marathi, or Hindi):", lang_code, target_language),
        value=str(raw_row.get("notes", "")),
        height=80,
    )

    if st.button(f"🚀 {tr('Check Relief & Support Options', lang_code, target_language)}", type="primary", key="run_cohort"):
        effective_olostep_key = olostep_key if use_olostep_live else None

        st.markdown(f"### {tr('Step 1: ICAR-CRIDA Distress Risk Scoring', lang_code, target_language)}")
        s1_c1, s1_c2, s1_c3 = st.columns(3)
        s1_c1.metric(tr("Distress Index Score", lang_code, target_language), f"{assessment['distress_score']} / 100")
        s1_c2.metric(tr("Risk Classification", lang_code, target_language), tr(str(assessment["risk_level"]), lang_code, target_language))
        s1_c3.metric(
            tr("Crisis Escalation Flag", lang_code, target_language),
            tr("YES" if assessment["triggers_crisis_escalation"] else "NO", lang_code, target_language),
        )
        st.write(f"**{tr('Rationale:', lang_code, target_language)}** {tr(str(assessment['rationale']), lang_code, target_language)}")
        drivers_translated = ", ".join(tr(str(d), lang_code, target_language) for d in assessment["primary_drivers"])
        st.write(f"**{tr('Primary Stress Drivers:', lang_code, target_language)}** {drivers_translated}")

        st.markdown("---")
        st.markdown(f"### {tr('Step 2: Automated Relief & Scheme Action (Draft-Only)', lang_code, target_language)}")
        step2_res = run_step2_scheme_action(
            assessment,
            olostep_api_key=effective_olostep_key,
            gemini_api_key=gemini_key,
        )
        st.info(tr(str(step2_res.ai_guidance_note), lang_code, target_language))
        render_live_web_context(step2_res.live_web_context, lang_code, target_language)

        for scheme in step2_res.matched_schemes:
            with st.expander(f"✅ {tr(str(scheme['name']), lang_code, target_language)} ({scheme['scheme_id']})", expanded=True):
                st.write(f"**{tr('Eligibility:', lang_code, target_language)}** {tr(str(scheme['eligibility_summary']), lang_code, target_language)}")
                st.write(f"**{tr('Benefit:', lang_code, target_language)}** {tr(str(scheme['benefit_summary']), lang_code, target_language)}")
                st.write(f"**{tr('Action Window:', lang_code, target_language)}** {tr(str(scheme['action_window']), lang_code, target_language)}")
                st.write(f"**{tr('Official Portal:', lang_code, target_language)}** {scheme['official_portal']}")

        st.write(f"**{tr('DPDP-Safe Draft Claim Checklist (Requires Human Verification):', lang_code, target_language)}**")
        st.json(step2_res.draft_claim_checklist)

        st.markdown("---")
        st.markdown(f"### {tr('Step 3: Human Escalation & Multilingual Helpline Routing', lang_code, target_language)}")
        step3_res = run_step3_crisis_router(assessment, farmer_note)
        support_msg = tr(str(step3_res.supportive_farmer_message), lang_code, target_language)
        priority_lbl = tr(str(step3_res.escalation_priority), lang_code, target_language)

        if step3_res.crisis_detected:
            st.error(f"🚨 **{priority_lbl}** | {tr('Selected Language:', lang_code, target_language)} **{target_language}**")
            st.warning(support_msg)
        else:
            st.success(f"✅ **{priority_lbl}** | {tr('Selected Language:', lang_code, target_language)} **{target_language}**")
            st.write(support_msg)

        h_col1, h_col2 = st.columns(2)
        with h_col1:
            st.write(f"**{tr('Verified Human Helplines:', lang_code, target_language)}**")
            translated_helplines = _translate_helpline_rows(step3_res.verified_helplines, lang_code, target_language)
            if translated_helplines:
                st.table(pd.DataFrame(translated_helplines))
        with h_col2:
            st.write(f"**{tr('Simulated Krishi Sevak Alert (Sandbox Only):', lang_code, target_language)}**")
            st.json(step3_res.simulated_krishi_sevak_alert)

    with st.expander(f"📊 {tr('View Full 20-Farmer Scored Dataset', lang_code, target_language)}"):
        st.dataframe(scored_df, width="stretch")

with tab2:
    st.subheader(tr("Simulate a Custom Synthetic Scenario", lang_code, target_language))
    c1, c2, c3 = st.columns(3)
    sim_district = c1.text_input(tr("District", lang_code, target_language), value="Yavatmal")
    sim_taluka = c2.text_input(tr("Taluka", lang_code, target_language), value="Pusad")
    sim_crop = c3.text_input(tr("Primary Crop", lang_code, target_language), value="Cotton")

    s1, s2, s3, s4 = st.columns(4)
    crop_loss = s1.slider(tr("Crop Loss (%)", lang_code, target_language), 0, 100, 75)
    weather_anom = s2.slider(tr("Weather Anomaly (0-100)", lang_code, target_language), 0, 100, 82)
    mandi_drop = s3.slider(tr("Mandi Price Drop (%)", lang_code, target_language), 0, 60, 40)
    debt_press = s4.slider(tr("Debt Pressure (0-100)", lang_code, target_language), 0, 100, 80)

    custom_msg = st.text_area(
        tr("Farmer Message (Try English, Marathi, or Hindi):", lang_code, target_language),
        value="दुष्काळामुळे पीक पूर्ण गेले आहे, खूप तणाव आहे, काहीच उरले नाही.",
    )

    if st.button(f"🧪 {tr('Check Custom Farm Situation', lang_code, target_language)}", type="primary", key="run_custom"):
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
        custom_support = tr(str(s3_custom.supportive_farmer_message), lang_code, target_language)

        st.metric(
            tr("Computed Distress Score", lang_code, target_language),
            f"{custom_assessment['distress_score']} / 100 ({tr(str(custom_assessment['risk_level']), lang_code, target_language)})",
        )
        st.info(tr(str(s2_custom.ai_guidance_note), lang_code, target_language))
        render_live_web_context(s2_custom.live_web_context, lang_code, target_language)

        if s3_custom.crisis_detected:
            st.error(custom_support)
        else:
            st.success(custom_support)
        st.json(s3_custom.simulated_krishi_sevak_alert)
