from __future__ import annotations

import os
from dataclasses import dataclass, asdict
from typing import Any

from olostep_helper import fetch_live_scheme_and_mandi_context

MAHARASHTRA_SCHEMES: list[dict[str, str]] = [
    {
        "scheme_id": "PMFBY-MH",
        "name": "Pradhan Mantri Fasal Bima Yojana (PMFBY)",
        "eligibility_summary": "Farmers with notified crops affected by unseasonal rain, hailstorm, drought, or localized calamity.",
        "benefit_summary": "Crop insurance claim assessment for yield/post-harvest loss (subject to official crop-cutting/panchnama verification).",
        "action_window": "Report localized crop loss within 72 hours via Krishi Rakshak Portal / Helpline 14447 or bank/CSC.",
        "official_portal": "https://pmfby.gov.in/",
    },
    {
        "scheme_id": "PM-KISAN",
        "name": "PM-KISAN Samman Nidhi & Namo Shetkari Mahasanman Nidhi",
        "eligibility_summary": "Eligible landholding farmer families with verified e-KYC and Aadhaar-seeded bank accounts.",
        "benefit_summary": "Direct income support installments (subject to state/central eligibility norms).",
        "action_window": "Verify beneficiary status and e-KYC at local CSC or portal.",
        "official_portal": "https://pmkisan.gov.in/",
    },
    {
        "scheme_id": "KCC-RESTRUCTURE",
        "name": "Kisan Credit Card (KCC) Short-Term Crop Loan & Natural Calamity Restructuring",
        "eligibility_summary": "KCC borrowers facing verified crop damage in calamity-declared talukas/districts.",
        "benefit_summary": "Loan restructuring / extended repayment window per RBI & bank relief guidelines.",
        "action_window": "Submit draft hardship note and crop loss acknowledgement to home bank branch.",
        "official_portal": "https://www.nabard.org/",
    },
]


@dataclass
class Step2SchemeResult:
    matched_schemes: list[dict[str, str]]
    draft_claim_checklist: dict[str, Any]
    ai_guidance_note: str
    live_web_context: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _generate_gemini_guidance(
    assessment: dict[str, Any],
    matched_schemes: list[dict[str, str]],
    live_web_context: dict[str, Any],
    gemini_api_key: str | None = None,
    target_language: str = "English",
) -> str:
    key = (gemini_api_key or os.getenv("GEMINI_API_KEY") or "").strip()
    district = assessment.get("district", "Maharashtra")
    crop = assessment.get("primary_crop", "Crop")
    risk = assessment.get("risk_level", "Moderate")
    score = assessment.get("distress_score", 0)

    fallback_note = (
        f"Draft Action Summary ({risk} Risk — {score}/100): Based on synthetic indicators for {crop} in {district}, "
        f"review {len(matched_schemes)} matched relief options with a local Krishi Sevak or CSC operator. "
        "All checklists remain human-verified drafts (no automatic submission)."
    )

    if not key:
        return fallback_note

    try:
        from google import genai

        client = genai.Client(api_key=key)
        scheme_names = ", ".join(s["name"] for s in matched_schemes)
        web_snippet = live_web_context.get("summary", "")
        prompt = (
            f"You are Kisan Kavach, a warm, clear agricultural relief assistant for Indian farmers. "
            f"Write your ENTIRE response in simple, easy-to-read {target_language}. "
            "Write a helpful 3-sentence draft action summary using ONLY the facts below. "
            "Do not invent payout amounts, do not give medical advice, and remind the farmer that a Krishi Sevak or human officer must verify before submission.\n"
            f"- District: {district}\n"
            f"- Crop: {crop}\n"
            f"- Distress Score: {score}/100 ({risk})\n"
            f"- Matched Schemes: {scheme_names}\n"
            f"- Web Context: {web_snippet}\n"
        )
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        text = (getattr(response, "text", None) or "").strip()
        return text or fallback_note
    except Exception:
        return fallback_note


def run_step2_scheme_action(
    assessment: dict[str, Any],
    olostep_api_key: str | None = None,
    gemini_api_key: str | None = None,
    target_language: str = "English",
) -> Step2SchemeResult:
    risk = str(assessment.get("risk_level", "Low"))
    crop_loss = float(assessment.get("crop_loss_pct", 0) or 0)
    debt = float(assessment.get("debt_pressure_index", 0) or 0)

    matched: list[dict[str, str]] = []
    if crop_loss >= 30 or risk in {"Moderate", "Severe"}:
        matched.append(MAHARASHTRA_SCHEMES[0])
    matched.append(MAHARASHTRA_SCHEMES[1])
    if debt >= 50 or risk == "Severe":
        matched.append(MAHARASHTRA_SCHEMES[2])

    live_ctx = fetch_live_scheme_and_mandi_context(
        district=str(assessment.get("district", "Maharashtra")),
        crop=str(assessment.get("primary_crop", "Crop")),
        api_key=olostep_api_key,
    )

    draft_checklist: dict[str, Any] = {
        "farmer_profile_id": assessment.get("farmer_id", "SYNTHETIC-ID"),
        "district": assessment.get("district", "Unknown"),
        "taluka": assessment.get("taluka", "Unknown"),
        "primary_crop": assessment.get("primary_crop", "Unknown"),
        "submission_mode": "DRAFT_ONLY_REQUIRES_HUMAN_APPROVAL",
        "required_documents_placeholders": [
            "[7/12_LAND_EXTRACT_PLACEHOLDER]",
            "[BANK_PASSBOOK_IFSC_PLACEHOLDER]",
            "[CROP_SOWING_CERTIFICATE_PLACEHOLDER]",
            "[LOCAL_PANCHNAMA_PHOTO_PLACEHOLDER]",
        ],
    }

    guidance = _generate_gemini_guidance(
        assessment=assessment,
        matched_schemes=matched,
        live_web_context=live_ctx,
        gemini_api_key=gemini_api_key,
        target_language=target_language,
    )

    return Step2SchemeResult(
        matched_schemes=matched,
        draft_claim_checklist=draft_checklist,
        ai_guidance_note=guidance,
        live_web_context=live_ctx,
    )
