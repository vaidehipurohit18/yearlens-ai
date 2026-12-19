"""Tests for mocked Gemini structured AI workflows, Ask Your Year, Reality Check, Year Ahead, PDF reports, and health."""

from __future__ import annotations

import uuid

from app.core.exceptions import AIQuotaExceededError
from app.services.ai.client import set_gemini_client_override
from app.services.ai.schemas import (
    AskYourYearAIOutput,
    MonthlyMilestoneItem,
    PlanPriorityItem,
    RealityCheckAIOutput,
    RiskItem,
    StructuredInsightOutput,
    YearAheadPlanAIOutput,
    YearAnalysisAIOutput,
)
from tests.conftest import FakeGeminiClient, auth_headers, register_user


def _seed_simple_csv(client, user: dict) -> tuple[str, list[str]]:
    ws_id = user["default_workspace_id"]
    csv_bytes = (
        b"date,record_type,title,status,content\n"
        b"2025-01-10,goal,Complete Spanish A2,postponed,Deferred due to project work\n"
        b"2025-03-10,goal,Complete Spanish A2,postponed,Deferred a second time\n"
        b"2025-04-15,achievement,Shipped YearLens backend,completed,Passed core test suite\n"
    )
    up = client.post(
        "/api/v1/uploads",
        data={"workspace_id": ws_id, "source_type": "mixed", "source_name": "Sample"},
        files={"file": ("sample.csv", csv_bytes, "text/csv")},
        headers=auth_headers(user),
    )
    assert up.status_code == 201
    recs = client.get(f"/api/v1/uploads/{up.json()['id']}/records").json()["items"]
    return ws_id, [r["id"] for r in recs]


def test_health_and_openapi(test_env):
    client, _, _ = test_env
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["integrations"]["gemini_configured"] is False

    openapi = client.get("/openapi.json")
    assert openapi.status_code == 200
    paths = openapi.json()["paths"]
    for prefix in (
        "/api/v1/auth/register",
        "/api/v1/users/me",
        "/api/v1/workspaces",
        "/api/v1/sources",
        "/api/v1/uploads",
        "/api/v1/analytics/run",
        "/api/v1/insights",
        "/api/v1/conversations",
        "/api/v1/feedback/insights/{insight_id}/challenge",
        "/api/v1/plans/generate",
        "/api/v1/reports/generate",
        "/api/v1/demo/seed",
    ):
        assert prefix in paths


def test_ai_unavailable_keeps_deterministic_analytics_alive(test_env):
    client, _, _ = test_env
    user = register_user(client, "noai@example.com")
    ws_id, _ = _seed_simple_csv(client, user)

    # No Gemini API key configured -> deterministic analytics STILL succeed
    resp = client.post(
        "/api/v1/analytics/run",
        json={"workspace_id": ws_id, "year": 2025, "include_ai": True, "force_refresh": True},
        headers=auth_headers(user),
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ai_unavailable"
    assert data["ai_status"] == "failed"
    assert data["summary_payload"]["total_records"] == 3


def test_mocked_gemini_analysis_strips_fake_evidence_ids(test_env):
    client, _, _ = test_env
    user = register_user(client, "aiuser@example.com")
    ws_id, real_ids = _seed_simple_csv(client, user)
    fake_id = str(uuid.uuid4())

    def handler(prompt, response_schema):
        return YearAnalysisAIOutput(
            executive_summary="Two postponements observed for Spanish A2 alongside one completed achievement.",
            insights=[
                StructuredInsightOutput(
                    title="Spanish goal deferred repeatedly",
                    description="Records show Spanish A2 was postponed in Jan and Mar 2025.",
                    classification="INTERPRETATION",
                    category="goals",
                    period_label="2025-Q1",
                    evidence_record_ids=[real_ids[0], fake_id],
                    limitations=["Small sample size."],
                ),
                StructuredInsightOutput(
                    title="Unsupported claim with fake citation",
                    description="Claim citing only a fabricated record ID must be downgraded.",
                    classification="FACT",
                    category="pattern",
                    period_label="2025",
                    evidence_record_ids=[fake_id],
                ),
            ],
            blind_spots=["Missing journal context for Feb."],
            missing_information=["No records for May–Dec."],
        )

    set_gemini_client_override(FakeGeminiClient(handler=handler))
    resp = client.post(
        "/api/v1/insights/generate",
        json={"workspace_id": ws_id, "year": 2025, "include_ai": True, "force_refresh": True},
        headers=auth_headers(user),
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["ai_status"] == "completed"
    ai_insights = [i for i in body["insights"] if i["generated_by"] == "gemini"]
    assert len(ai_insights) == 2

    # First insight keeps ONLY real_ids[0], strips fake_id
    first = next(i for i in ai_insights if "Spanish" in i["title"])
    assert [e["extracted_record_id"] for e in first["evidence"]] == [real_ids[0]]
    assert any("unverified" in lim.lower() for lim in first["limitations"])

    # Second insight has zero valid citations -> downgraded to INSUFFICIENT_EVIDENCE
    second = next(i for i in ai_insights if "Unsupported" in i["title"])
    assert second["classification"] == "INSUFFICIENT_EVIDENCE"
    assert second["evidence_count"] == 0


def test_ask_your_year_reality_check_year_ahead_and_pdf_reports(test_env):
    client, _, storage = test_env
    user = register_user(client, "fullflow@example.com")
    ws_id, real_ids = _seed_simple_csv(client, user)

    def multi_handler(prompt, response_schema):
        if response_schema is AskYourYearAIOutput:
            return AskYourYearAIOutput(
                answer="Your records show Spanish A2 was postponed twice in Q1 2025.",
                classification="FACT",
                cited_record_ids=[real_ids[0], real_ids[1]],
                limitations=["Only Q1 records available."],
                follow_up_questions=["Would you like to reconsider Spanish A2 scope?"],
            )
        if response_schema is RealityCheckAIOutput:
            return RealityCheckAIOutput(
                revised_interpretation="Spanish A2 was paused intentionally while preparing a major launch.",
                revised_classification="INTERPRETATION",
                what_changed="Context indicates deferral was intentional rather than forgotten.",
                what_remained_unchanged="Source records still show postponed status twice in Q1.",
                cited_record_ids=[real_ids[0]],
                user_context_assessment="Treated as unverified personal context, not source proof.",
                limitations=["No independent source document confirms the launch pause."],
            )
        if response_schema is YearAheadPlanAIOutput:
            return YearAheadPlanAIOutput(
                title="2026 Focused Execution Plan",
                summary="Narrow active goals and resume Spanish in Q2 after launch stabilization.",
                priorities=[PlanPriorityItem(title="Limit active goals", rationale="Fewer goals completed more reliably.")],
                monthly_milestones=[MonthlyMilestoneItem(month=1, focus="Baseline", milestone="Lock 2 core goals.")],
                suggested_habits=["Weekly 15-minute review"],
                goals_to_continue=["Backend engineering milestones"],
                goals_to_reconsider=["Spanish A2 weekly pace"],
                risks=[RiskItem(risk="Scope creep", mitigation="Cap active projects at 2.")],
                progress_indicators=["Monthly goal completion ratio"],
            )
        raise AssertionError(f"Unexpected schema {response_schema}")

    set_gemini_client_override(FakeGeminiClient(handler=multi_handler))

    # 1. Ask Your Year
    conv = client.post(
        "/api/v1/conversations",
        json={"workspace_id": ws_id, "target_year": 2025, "title": "My 2025 Q&A"},
        headers=auth_headers(user),
    )
    assert conv.status_code == 201
    conv_id = conv.json()["id"]
    turn = client.post(
        f"/api/v1/conversations/{conv_id}/messages",
        json={"content": "Which goals did I postpone?"},
        headers=auth_headers(user),
    )
    assert turn.status_code == 201
    assert turn.json()["assistant_message"]["cited_evidence_ids"] == [real_ids[0], real_ids[1]]

    # Verify quota error returns honest 429
    set_gemini_client_override(FakeGeminiClient(error=AIQuotaExceededError()))
    quota_resp = client.post(
        f"/api/v1/conversations/{conv_id}/messages",
        json={"content": "Follow up question"},
        headers=auth_headers(user),
    )
    assert quota_resp.status_code == 429
    assert quota_resp.json()["error"]["code"] == "AI_QUOTA_EXCEEDED"

    # Restore mock for Reality Check & Year Ahead
    set_gemini_client_override(FakeGeminiClient(handler=multi_handler))

    # 2. Run deterministic analytics to get a real insight ID
    run_resp = client.post(
        "/api/v1/analytics/run",
        json={"workspace_id": ws_id, "year": 2025, "include_ai": False},
        headers=auth_headers(user),
    )
    assert run_resp.status_code == 200
    ins_list = client.get(f"/api/v1/insights?workspace_id={ws_id}").json()["items"]
    assert len(ins_list) >= 1
    orig_insight = ins_list[0]

    # Reality Check preserves original insight & records separate feedback
    fb = client.post(
        f"/api/v1/feedback/insights/{orig_insight['id']}/challenge",
        json={
            "challenge_type": "missing_context",
            "user_context": "I intentionally paused Spanish during launch week.",
            "reassess": True,
        },
        headers=auth_headers(user),
    )
    assert fb.status_code == 201
    fb_data = fb.json()
    assert fb_data["status"] == "reassessed"
    assert fb_data["evidence_changes"]["user_context_verified_as_source"] is False
    assert fb_data["revised_insight_id"] != orig_insight["id"]
    # Original insight untouched
    orig_after = client.get(f"/api/v1/insights/{orig_insight['id']}").json()
    assert orig_after["description"] == orig_insight["description"]

    # 3. Year Ahead plan generate + patch
    plan = client.post(
        "/api/v1/plans/generate",
        json={"workspace_id": ws_id, "source_year": 2025, "target_year": 2026},
        headers=auth_headers(user),
    )
    assert plan.status_code == 201
    plan_id = plan.json()["id"]
    patched = client.patch(
        f"/api/v1/plans/{plan_id}",
        json={"title": "2026 Updated Plan"},
        headers=auth_headers(user),
    )
    assert patched.status_code == 200
    assert patched.json()["title"] == "2026 Updated Plan"

    # 4. PDF report generate + signed URL + cross-user access control
    rep = client.post(
        "/api/v1/reports/generate",
        json={"workspace_id": ws_id, "target_year": 2025, "exclude_private": True, "action_plan_id": plan_id},
        headers=auth_headers(user),
    )
    assert rep.status_code == 201
    rep_id = rep.json()["id"]
    assert rep.json()["size_bytes"] > 500
    dl = client.get(f"/api/v1/reports/{rep_id}/download")
    assert dl.status_code == 200
    assert "expires_in=" in dl.json()["download_url"]

    # Different user cannot download this report
    client.post("/api/v1/auth/logout", headers=auth_headers(user))
    other = register_user(client, "intruder@example.com")
    assert client.get(f"/api/v1/reports/{rep_id}/download").status_code == 404
    assert client.get(f"/api/v1/reports/{rep_id}").status_code == 404
    assert other["user"]["email"] == "intruder@example.com"
