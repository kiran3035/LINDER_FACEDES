"""Stage A: Hard filters - binary pass/fail gates."""

from __future__ import annotations

from datetime import date

from lindner_logging import get_logger
from lindner_schemas import Opportunity, InterestProfile, HardFilterResult

logger = get_logger(__name__)


class HardFilterStage:
    """
    Stage A of the matching pipeline.

    Applies binary pass/fail filters. If any filter fails, the
    opportunity is excluded from soft scoring with no further processing.

    Filter order (fail-fast):
      1. Geography exclusion
      2. Project type exclusion
      3. Due date validity
      4. Exclusion keywords in title/description
      5. Source trust level
    """

    def evaluate(
        self,
        opportunity: Opportunity,
        profile: InterestProfile,
        source_trust_level: int = 5,
    ) -> HardFilterResult:
        """
        Evaluate all hard filters for an opportunity.

        Args:
            opportunity: The opportunity to evaluate
            profile: The active interest profile
            source_trust_level: Trust level of the source (1-10)

        Returns:
            HardFilterResult with passed=True/False and details
        """
        failed_filters: list[str] = []
        filter_details: dict = {}

        # 1. Geography exclusion
        geo_result = self._check_geography(opportunity, profile)
        if not geo_result["passed"]:
            failed_filters.append("geography_excluded")
        filter_details["geography"] = geo_result

        # 2. Project type exclusion
        type_result = self._check_project_type(opportunity, profile)
        if not type_result["passed"]:
            failed_filters.append("project_type_excluded")
        filter_details["project_type"] = type_result

        # 3. Due date validity
        date_result = self._check_due_date(opportunity, profile)
        if not date_result["passed"]:
            failed_filters.append("due_date_invalid")
        filter_details["due_date"] = date_result

        # 4. Exclusion keywords
        keyword_result = self._check_exclusion_keywords(opportunity, profile)
        if not keyword_result["passed"]:
            failed_filters.append("exclusion_keyword_matched")
        filter_details["exclusion_keywords"] = keyword_result

        # 5. Source trust level
        trust_result = self._check_trust_level(source_trust_level, profile)
        if not trust_result["passed"]:
            failed_filters.append("source_trust_too_low")
        filter_details["trust_level"] = trust_result

        passed = len(failed_filters) == 0

        if not passed:
            logger.debug(
                "Opportunity failed hard filters",
                extra={
                    "opportunity_id": opportunity.id,
                    "failed_filters": failed_filters,
                }
            )

        return HardFilterResult(
            passed=passed,
            failed_filters=failed_filters,
            filter_details=filter_details,
        )

    def _check_geography(self, opp: Opportunity, profile: InterestProfile) -> dict:
        geo = profile.geography

        # Explicit country exclusion
        if opp.country and opp.country in geo.exclude_countries:
            return {"passed": False, "reason": f"Country {opp.country} excluded"}

        # If no state extracted, allow (unknown is not excluded)
        if not opp.state:
            return {"passed": True, "reason": "No state detected; allowing"}

        # Explicit state exclusion
        if opp.state in geo.exclude_states:
            return {"passed": False, "reason": f"State {opp.state} explicitly excluded"}

        # If include_states is set, must be in list
        if geo.include_states and opp.state not in geo.include_states:
            return {"passed": False, "reason": f"State {opp.state} not in target states"}

        return {"passed": True, "reason": f"State {opp.state} allowed"}

    def _check_project_type(self, opp: Opportunity, profile: InterestProfile) -> dict:
        if not opp.project_type:
            return {"passed": True, "reason": "No project type detected"}

        if opp.project_type in profile.excluded_project_types:
            return {
                "passed": False,
                "reason": f"Project type '{opp.project_type}' is excluded",
            }

        return {"passed": True, "reason": f"Project type '{opp.project_type}' allowed"}

    def _check_due_date(self, opp: Opportunity, profile: InterestProfile) -> dict:
        if not opp.due_date:
            if profile.require_due_date:
                return {"passed": False, "reason": "Due date required but not found"}
            return {"passed": True, "reason": "No due date; not required"}

        today = date.today()

        # Already expired
        if opp.due_date < today:
            return {"passed": False, "reason": f"Due date {opp.due_date} is in the past"}

        # Too soon
        days_remaining = (opp.due_date - today).days
        if days_remaining < profile.min_days_until_due:
            return {
                "passed": False,
                "reason": f"Only {days_remaining} days until due ({profile.min_days_until_due} required)",
            }

        return {"passed": True, "reason": f"{days_remaining} days until due"}

    def _check_exclusion_keywords(self, opp: Opportunity, profile: InterestProfile) -> dict:
        if not profile.exclusion_keywords:
            return {"passed": True, "reason": "No exclusion keywords configured"}

        combined_text = f"{opp.title} {opp.description} {opp.scope_text}".lower()

        for kw in profile.exclusion_keywords:
            if kw.lower() in combined_text:
                return {"passed": False, "reason": f"Exclusion keyword matched: '{kw}'"}

        return {"passed": True, "reason": "No exclusion keywords matched"}

    def _check_trust_level(self, trust_level: int, profile: InterestProfile) -> dict:
        if trust_level < profile.min_trust_level:
            return {
                "passed": False,
                "reason": f"Source trust level {trust_level} below minimum {profile.min_trust_level}",
            }
        return {"passed": True, "reason": f"Trust level {trust_level} OK"}
