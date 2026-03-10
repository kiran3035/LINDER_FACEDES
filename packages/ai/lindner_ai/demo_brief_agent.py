"""Grounded opportunity brief generation with optional Google ADK support."""

from __future__ import annotations

import json
import os
import re
from typing import Any

from pydantic import BaseModel, Field


class OpportunityBrief(BaseModel):
    """Executive-ready grounded summary for a single opportunity."""

    headline: str
    executive_summary: str
    why_fit: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    next_steps: list[str] = Field(default_factory=list)
    grounded_facts: list[str] = Field(default_factory=list)
    source: str = "fallback"


def build_fallback_brief(
    opportunity: dict[str, Any],
    match: dict[str, Any] | None = None,
) -> OpportunityBrief:
    """Create a deterministic brief without calling an LLM."""
    match = match or {}
    score = float(match.get("overall_score") or opportunity.get("match_score") or 0.0)
    reasons = [str(item) for item in match.get("score_reasons") or []]
    flags = {str(item) for item in match.get("flags") or []}

    title = str(opportunity.get("title") or "Opportunity")
    issuer = str(opportunity.get("issuer") or opportunity.get("source_name") or "Unknown issuer")
    location = str(opportunity.get("location_raw") or opportunity.get("state") or "Location TBD")
    due_date = str(opportunity.get("due_date") or "No due date captured")
    estimated_value = opportunity.get("estimated_value")
    estimated_value_text = (
        f"${estimated_value:,.0f}" if isinstance(estimated_value, (int, float)) else "No value captured"
    )

    fit_label = "strong fit" if score >= 60 else "watch list" if score >= 40 else "low fit"
    summary = (
        f"{title} is currently a {fit_label} for Lindner based on the stored match evidence. "
        f"The system scored it at {score:.0f}/100 using grounded project, geography, value, and sector signals."
    )

    why_fit = reasons[:3] or [
        "The current record does not include scored reasons yet; review the source page and rerun scoring."
    ]

    risks: list[str] = []
    if "URGENT_DUE_DATE" in flags or "NEAR_DUE_DATE" in flags:
        risks.append("Submission timeline is short and needs immediate estimator review.")
    if not opportunity.get("bid_number"):
        risks.append("Bid number is missing from the parsed record and should be verified manually.")
    if not opportunity.get("contact", {}).get("email"):
        risks.append("No contact email was extracted from the source page.")
    if score < 60:
        risks.append("The current score is below the high-priority threshold, so this may be a selective pursuit.")
    if not risks:
        risks.append("No major parser gaps are visible in the stored record; confirm scope and schedule before pursuit.")

    next_steps = [
        "Validate scope, alternates, and submission format against the source page.",
        "Confirm go/no-go with estimating and operations based on schedule and package size.",
        "Reach out to the listed contact if clarifications or pre-bid requirements need confirmation.",
    ]

    grounded_facts = [
        f"Issuer: {issuer}",
        f"Location: {location}",
        f"Due date: {due_date}",
        f"Estimated value: {estimated_value_text}",
        f"Current score: {score:.0f}/100",
    ]

    return OpportunityBrief(
        headline=f"{title} ({fit_label})",
        executive_summary=summary,
        why_fit=why_fit,
        risks=risks[:3],
        next_steps=next_steps,
        grounded_facts=grounded_facts,
        source="fallback",
    )


async def generate_opportunity_brief(
    opportunity: dict[str, Any],
    match: dict[str, Any] | None = None,
    *,
    use_adk: bool = False,
    project_id: str = "",
    location: str = "us-central1",
    model: str = "gemini-2.5-flash",
) -> OpportunityBrief:
    """Generate a grounded brief, using Google ADK when explicitly enabled."""
    fallback = build_fallback_brief(opportunity, match)

    if not use_adk or not project_id:
        return fallback

    try:
        return await _generate_with_adk(
            opportunity=opportunity,
            match=match or {},
            project_id=project_id,
            location=location,
            model=model,
            fallback=fallback,
        )
    except Exception:
        return fallback


async def _generate_with_adk(
    *,
    opportunity: dict[str, Any],
    match: dict[str, Any],
    project_id: str,
    location: str,
    model: str,
    fallback: OpportunityBrief,
) -> OpportunityBrief:
    from google.adk import Runner
    from google.adk.agents.llm_agent import Agent
    from google.adk.apps.app import App
    from google.adk.artifacts.in_memory_artifact_service import InMemoryArtifactService
    from google.adk.sessions.in_memory_session_service import InMemorySessionService
    from google.adk.utils.context_utils import Aclosing
    from google.genai import types

    os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "1"
    os.environ["GOOGLE_CLOUD_PROJECT"] = project_id
    os.environ["GOOGLE_CLOUD_LOCATION"] = location

    agent = Agent(
        name="lindner_demo_brief_agent",
        model=model,
        description="Grounded Lindner opportunity briefing agent",
        instruction=(
            "You are a grounded pre-sales analyst for Lindner Facades. "
            "Use only the supplied opportunity and match data. "
            "Do not invent facts, deadlines, contacts, or technical scope. "
            "Return JSON only with keys: headline, executive_summary, why_fit, risks, next_steps, grounded_facts."
        ),
    )
    app = App(name="lindner_demo_brief", root_agent=agent)
    session_service = InMemorySessionService()
    artifact_service = InMemoryArtifactService()
    runner = Runner(
        app=app,
        session_service=session_service,
        artifact_service=artifact_service,
    )

    session = await session_service.create_session(
        app_name=app.name,
        user_id="demo_user",
    )

    prompt = (
        "Produce a concise executive brief from the following grounded data.\n"
        "Return valid JSON only.\n\n"
        f"Opportunity:\n{json.dumps(_brief_context_from_opportunity(opportunity), indent=2)}\n\n"
        f"Match:\n{json.dumps(_brief_context_from_match(match), indent=2)}"
    )

    chunks: list[str] = []
    async with Aclosing(
        runner.run_async(
            user_id=session.user_id,
            session_id=session.id,
            new_message=types.Content(role="user", parts=[types.Part(text=prompt)]),
        )
    ) as events:
        async for event in events:
            if not event.content or not event.content.parts:
                continue
            text = "".join(part.text or "" for part in event.content.parts if part.text)
            if text:
                chunks.append(text)

    await runner.close()

    payload = _extract_json_payload("\n".join(chunks))
    parsed = OpportunityBrief.model_validate_json(payload)
    parsed.source = "adk"
    return parsed


def _brief_context_from_opportunity(opportunity: dict[str, Any]) -> dict[str, Any]:
    contact = opportunity.get("contact") or {}
    return {
        "title": opportunity.get("title"),
        "issuer": opportunity.get("issuer"),
        "location_raw": opportunity.get("location_raw"),
        "state": opportunity.get("state"),
        "due_date": opportunity.get("due_date"),
        "estimated_value": opportunity.get("estimated_value"),
        "project_type": opportunity.get("project_type"),
        "description": opportunity.get("description"),
        "scope_text": opportunity.get("scope_text"),
        "qualification_requirements": opportunity.get("qualification_requirements"),
        "contact_name": contact.get("name"),
        "contact_email": contact.get("email"),
        "contact_phone": contact.get("phone"),
    }


def _brief_context_from_match(match: dict[str, Any]) -> dict[str, Any]:
    return {
        "overall_score": match.get("overall_score"),
        "priority": match.get("priority"),
        "score_reasons": match.get("score_reasons"),
        "flags": match.get("flags"),
        "hard_filter": match.get("hard_filter"),
        "soft_score": match.get("soft_score"),
    }


def _extract_json_payload(text: str) -> str:
    code_fence_match = re.search(r"```json\s*(\{.*\})\s*```", text, re.DOTALL)
    if code_fence_match:
        return code_fence_match.group(1)

    object_match = re.search(r"(\{.*\})", text, re.DOTALL)
    if object_match:
        return object_match.group(1)

    raise ValueError("No JSON payload found in ADK response")
