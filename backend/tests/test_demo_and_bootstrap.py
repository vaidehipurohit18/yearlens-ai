"""Tests for synthetic demo dataset accuracy, idempotent seeding, reset isolation, and evaluator bootstrap."""

from __future__ import annotations

from scripts.bootstrap_evaluator import bootstrap_evaluator
from tests.conftest import auth_headers, register_user


def test_demo_seed_matches_expected_results_and_is_idempotent(test_env):
    client, _, _ = test_env
    user = register_user(client, "demo_user@example.com")

    expected = client.get("/api/v1/demo/expected-results").json()["expected_summary"]

    # Seed first time
    seed1 = client.post("/api/v1/demo/seed", headers=auth_headers(user))
    assert seed1.status_code == 200, seed1.text
    s1 = seed1.json()
    assert s1["is_synthetic"] is True
    assert len(s1["seeded_files"]) == 4

    summary = s1["summary"]
    assert summary["distinct_source_count"] == expected["distinct_source_count"]
    assert summary["months_with_data_count"] == expected["months_with_data_count"]
    assert summary["missing_months"] == expected["missing_months"]
    assert summary["achievement_count"] == expected["achievement_count"]
    assert summary["goal_summary"]["total"] == expected["goal_summary"]["total"]
    assert summary["goal_summary"]["completed"] == expected["goal_summary"]["completed"]
    assert summary["goal_summary"]["postponed"] == expected["goal_summary"]["postponed"]
    assert summary["goal_summary"]["completion_rate"] == expected["goal_summary"]["completion_rate"]
    assert summary["milestone_summary"]["total"] == expected["milestone_summary"]["total"]
    assert summary["milestone_summary"]["completed"] == expected["milestone_summary"]["completed"]
    assert summary["expense_summary"]["record_count"] == expected["expense_summary"]["record_count"]
    assert summary["expense_summary"]["records_with_valid_amount"] == expected["expense_summary"]["records_with_valid_amount"]
    assert summary["expense_summary"]["missing_amount_count"] == expected["expense_summary"]["missing_amount_count"]
    assert summary["expense_summary"]["single_currency_total"] == expected["expense_summary"]["single_currency_total_usd"]
    assert summary["total_records"] == expected["total_records"]

    # Seed second time -> idempotent, zero duplicate files/records
    seed2 = client.post("/api/v1/demo/seed", headers=auth_headers(user))
    assert seed2.status_code == 200
    assert seed2.json()["seeded_files"] == []
    assert len(seed2.json()["skipped_existing_files"]) == 4
    assert seed2.json()["summary"]["total_records"] == expected["total_records"]

    # Reset restores clean canonical counts
    reset = client.post("/api/v1/demo/reset", headers=auth_headers(user))
    assert reset.status_code == 200
    assert len(reset.json()["seeded_files"]) == 4
    assert reset.json()["summary"]["total_records"] == expected["total_records"]


def test_evaluator_bootstrap_generates_strong_password_and_is_idempotent(test_env):
    _, _, _ = test_env
    res1 = bootstrap_evaluator(email="evaluator@yearlens.app", seed=True)
    assert res1["created"] is True
    assert res1["password_generated"] is True
    assert res1["password_once"] and len(res1["password_once"]) >= 18
    assert res1["demo_seeded"] is True

    # Re-running bootstrap preserves existing evaluator account
    res2 = bootstrap_evaluator(email="evaluator@yearlens.app", seed=True)
    assert res2["created"] is False
    assert res2["demo_workspace_id"] == res1["demo_workspace_id"]
