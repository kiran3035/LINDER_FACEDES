# ruff: noqa: E402

import sys
import logging

logging.basicConfig(level=logging.INFO)

sys.path.insert(0, 'd:\\LINDER_FACEDES\\packages\\storage')
sys.path.insert(0, 'd:\\LINDER_FACEDES\\packages\\config')
sys.path.insert(0, 'd:\\LINDER_FACEDES\\packages\\ai')
sys.path.insert(0, 'd:\\LINDER_FACEDES\\packages\\scoring')
sys.path.insert(0, 'd:\\LINDER_FACEDES\\packages\\schemas')

from lindner_config import get_settings
from lindner_storage import FirestoreAdapter
from lindner_ai import get_adapter
from lindner_scoring import ScoringEngine
from lindner_schemas import InterestProfile, Opportunity

settings = get_settings()
db = FirestoreAdapter(project_id=settings.gcp_project_id or None)

profile_data = db.get_interest_profile()
profile = InterestProfile(**profile_data) if profile_data else InterestProfile()

ai_adapter = get_adapter(enable_ai=True)
engine = ScoringEngine(ai_adapter=ai_adapter)

unscored = db.list_all(
    "opportunities",
    limit=1,
)

if not unscored:
    print("No unscored opportunities found.")
    sys.exit(0)

opp_data = unscored[0]
opp_id = opp_data["id"]
opp = Opportunity.from_firestore(opp_id, opp_data)
source_data = db.get("sources", opp.source_id) or {}
trust_level = source_data.get("trust_level", 5)

print(f"Testing engine.evaluate on opp {opp_id}...")
try:
    match_result = engine.evaluate(opp, profile, source_trust_level=trust_level)
    print("SUCCESS! Match result:", match_result.overall_score)
except Exception as e:
    import traceback
    traceback.print_exc()
    print("FAILED with Exception:", e)
