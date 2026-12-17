"""Exercise the portable skill through a fresh CLI process for every turn."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


CLI = Path(__file__).resolve().parents[1] / "persona-core" / "scripts" / "core.py"
SUMMARY = "Start project updates with the decision."
DETAIL = "For incident reports, lead with a timeline."


def update(event, **overrides):
    turn = {
        "key": "update-format",
        "scope": "general",
        "kind": "communication",
        "statement": SUMMARY,
        "evidence": "On the weekly call, I need the decision in line one.",
        "event": event,
        "basis": "explicit",
    }
    return {**turn, **overrides}


class CoreTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.profile = Path(tmp.name) / "owner"

    def run_cli(self, *args, profile=None, payload=None, success=True, entrypoint=CLI):
        # No shell or ambient profile: only this synthetic user's store is visible.
        result = subprocess.run(
            [sys.executable, str(entrypoint), "--home", str(profile or self.profile), *map(str, args)],
            input=json.dumps(payload, ensure_ascii=False) if payload is not None else "",
            text=True,
            encoding="utf-8",
            capture_output=True,
            timeout=20,
            cwd=self.profile.parent,
        )
        if success:
            self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
            return json.loads(result.stdout)
        self.assertNotEqual(result.returncode, 0, result.stdout)

    def observe(self, event, **overrides):
        return self.run_cli("observe", payload=update(event, **overrides))["id"]

    def rules(self, scope="general", profile=None):
        return self.run_cli("context", "--scope", scope, profile=profile)["rules"]

    def test_cover_help_describes_the_two_lines_without_opening_a_store(self):
        result = subprocess.run(
            [sys.executable, str(CLI), "--home", str(self.profile), "cover", "--help"],
            text=True, encoding="utf-8", capture_output=True, check=True, timeout=20,
        )
        help_text = " ".join(result.stdout.split())
        self.assertIn("book title (up to 24 characters)", help_text)
        self.assertIn("pen name (up to 14)", help_text)
        self.assertFalse(self.profile.exists())

    def test_opt_in_and_profile_isolation(self):
        state = self.run_cli("status")
        self.assertFalse(state["initialized"])
        self.assertFalse(state["enabled"])
        self.run_cli("context", "--scope", "general", success=False)
        self.run_cli("observe", payload=update("chat-a/1"), success=False)
        self.assertFalse(self.profile.exists())
        self.run_cli("init")
        first = self.observe("chat-a/1")
        self.run_cli("confirm", first)
        self.run_cli("init")
        self.assertEqual([rule["statement"] for rule in self.rules()], [SUMMARY])
        sibling = self.profile.parent / "second-owner"
        self.run_cli("init", profile=sibling)
        self.assertEqual(self.rules(profile=sibling), [])
        self.assertEqual(self.run_cli("review", profile=sibling)["candidates"], [])

    def test_pause_persists_across_processes_until_explicit_resume(self):
        self.run_cli("init")
        confirmed = self.observe("speaker-a/1")
        self.run_cli("confirm", confirmed)
        self.assertFalse(self.run_cli("pause")["enabled"])
        self.assertFalse(self.run_cli("init")["enabled"])
        self.assertFalse(self.run_cli("status")["enabled"])
        self.run_cli("observe", payload=update("speaker-b/9"), success=False)
        details = self.run_cli("explain", "--scope", "general", "--key", "update-format")["records"]
        self.assertEqual(details[0]["evidence_count"], 1)
        self.assertEqual(self.rules()[0]["statement"], SUMMARY)
        self.assertTrue(self.run_cli("resume")["enabled"])
        self.assertTrue(self.run_cli("status")["enabled"])
        self.assertEqual(self.observe("speaker-b/10"), confirmed)
        details = self.run_cli("explain", "--scope", "general", "--key", "update-format")["records"]
        self.assertEqual(details[0]["evidence_count"], 2)
        self.assertEqual({e["event"] for e in details[0]["evidence"]}, {"speaker-a/1", "speaker-b/10"})

    def test_independent_events_accumulate_without_auto_activation(self):
        self.run_cli("init")
        identifier = self.observe("chat-a/1")
        replay = self.observe("chat-a/1", statement="Put the decision at the top.")
        self.assertEqual(replay, identifier)
        self.assertEqual(self.run_cli("review")["candidates"][0]["evidence_count"], 1)
        another = self.observe(
            "chat-b/4", basis="observed",
            evidence="I moved the decision to the first line again.",
        )
        self.assertEqual(another, identifier)
        candidates = self.run_cli("review")["candidates"]
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0]["evidence_count"], 2)
        for evidence in candidates[0]["evidence"]:
            self.assertRegex(evidence["captured_at"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$")
        self.assertEqual(
            {item["event"] for item in candidates[0]["evidence"]},
            {"chat-a/1", "chat-b/4"},
        )
        self.assertEqual(self.rules(), [])
        self.run_cli("confirm", identifier)
        exported = self.run_cli("context", "--scope", "general")
        self.assertEqual(exported["version"], 1)
        self.assertEqual(exported["rules"][0]["statement"], SUMMARY)
        self.assertEqual(set(exported["rules"][0]), {"kind", "key", "scope", "statement"})
        for owner_only in ("chat-a/1", "chat-b/4", "weekly call", "I moved the decision"):
            self.assertNotIn(owner_only, json.dumps(exported))

    def test_specific_setting_shadows_general_only_in_its_scope(self):
        self.run_cli("init")
        self.run_cli("confirm", self.observe("desk/1"))
        private = self.observe(
            "desk/2", scope="incident", statement=DETAIL,
            evidence="In incident reports, show me the timeline first.",
        )
        self.assertEqual(self.rules("incident")[0]["statement"], SUMMARY)
        self.run_cli("confirm", private)
        self.assertEqual([r["statement"] for r in self.rules("incident")], [DETAIL])
        self.assertEqual([r["statement"] for r in self.rules("planning")], [SUMMARY])
        self.run_cli("forget", "--scope", "incident", "--key", "update-format")
        self.assertEqual([r["statement"] for r in self.rules("incident")], [SUMMARY])

    def test_correction_replaces_only_after_confirmation_and_forget_removes_all_versions(self):
        self.run_cli("init")
        old = self.observe("first/1")
        self.run_cli("confirm", old)
        revised = self.observe(
            "second/1", statement="Start project updates with unresolved questions.",
            evidence="I've changed my mind. Put the unresolved questions first now.",
        )
        self.assertEqual(self.rules()[0]["statement"], SUMMARY)
        self.run_cli("confirm", revised)
        self.assertEqual(
            [r["statement"] for r in self.rules()], ["Start project updates with unresolved questions."]
        )
        pending = self.observe("second/2", statement="End updates with the budget.", basis="observed",
                               evidence="Just for this week's note, end with the budget.")
        other = self.observe("second/3", key="meeting-duration", kind="preference",
                             statement="Prefer short meetings.", evidence="I prefer short meetings.")
        self.run_cli("confirm", other)
        self.run_cli("forget", "--scope", "general", "--key", "update-format")
        self.assertEqual([r["key"] for r in self.rules()], ["meeting-duration"])
        self.assertEqual(self.run_cli("review")["candidates"], [])
        self.assertEqual(self.run_cli("explain", "--scope", "general", "--key", "update-format")["records"], [])
        for deleted in (old, revised, pending):
            self.run_cli("confirm", deleted, success=False)

    def test_dismissed_guess_never_appears_in_context(self):
        self.run_cli("init")
        guess = self.observe("design/17", scope="design", basis="observed",
                             statement="Use monochrome charts.", evidence="This chart can be monochrome.")
        self.run_cli("dismiss", guess)
        self.assertEqual(self.run_cli("review")["candidates"], [])
        self.assertEqual(self.rules("design"), [])

    def test_topic_index_counts_records_and_locates_every_scope_before_forgetting(self):
        self.run_cli("init")
        for i in range(3):
            record = self.observe(f"planning/{i}", statement=f"Private planning decision {i}.")
            self.run_cli("confirm", record)
        # More evidence for an active record must not count as a second decision.
        self.observe("planning/4", statement="Private planning decision 2.")
        self.observe("planning/5", statement="Review a new possibility.")
        rejected = self.observe("planning/6", statement="Review another possibility.")
        self.run_cli("dismiss", rejected)
        self.observe("trip/1", scope="travel.family")
        self.observe("work/1", key="calendar")
        index = self.run_cli("topics")["topics"]
        base = {"scope": "general", "key": "update-format",
                "statuses": {"active": 1, "superseded": 2, "pending": 1, "dismissed": 1}}
        family = {"scope": "travel.family", "key": "update-format", "statuses": {"pending": 1}}
        expected = [{"scope": "general", "key": "calendar", "statuses": {"pending": 1}}, base, family]
        self.assertEqual(index, expected)  # Also excludes statements, raw evidence and timestamps.
        found = self.run_cli("topics", "--key", "update-format")["topics"]
        self.assertEqual(found, [base, family])
        for topic in found:
            self.run_cli("forget", "--key", topic["key"], "--scope", topic["scope"])
        self.assertEqual(self.run_cli("topics", "--key", "update-format")["topics"], [])
        self.assertEqual(self.run_cli("topics")["topics"], [expected[0]])

    def test_dotted_scope_inherits_only_from_ancestors_and_prefers_closest_rule_per_key(self):
        self.run_cli("init")
        records = [
            ("general", "selection", "Choose the simplest option."),
            ("travel", "selection", "Choose the shortest journey."),
            ("travel.family", "selection", "Choose the fewest transfers."),
            ("travel", "booking", "Choose refundable tickets."),
            ("travel.solo", "baggage", "Bring one carry-on."),
            ("travelogue", "writing", "Open with a photograph."),
        ]
        for i, (scope, key, statement) in enumerate(records):
            self.run_cli("confirm", self.observe(f"notebook/{i}", scope=scope, key=key,
                                                statement=statement, evidence=statement))
        self.observe("notebook/after", scope="travel.family.weekend", key="selection",
                     statement="Choose the cheapest tickets.", evidence="Just looking at the cheaper ones today.")

        def check(scope, expected_ids):
            actual = sorted((r["scope"], r["key"], r["statement"]) for r in self.rules(scope))
            self.assertEqual(actual, sorted(records[i] for i in expected_ids))

        check("travel.family.weekend", [2, 3])
        check("travel.solo", [1, 3, 4])
        check("travel", [1, 3])
        check("travelogue", [0, 5])
        check("work", [0])
        self.run_cli("forget", "--scope", "travel.family", "--key", "selection")
        check("travel.family.weekend", [1, 3])
        self.run_cli("forget", "--scope", "travel", "--key", "selection")
        check("travel.family.weekend", [0, 3])
        check("travel.solo", [0, 3, 4])

    def test_two_separately_installed_clients_share_only_the_chosen_profile(self):
        second_cli = self.profile.parent / "other-client" / "persona-core" / "scripts" / "core.py"
        second_cli.parent.mkdir(parents=True)
        for module in ("core.py", "card.py", "profile_location.py", "local_volume.py",
                       "book_languages.py", "language.py",
                       "language.py", "book_languages.py", "memoir.py", "book_design.py", "book_store.py", "studio_data.py", "daily_hook.py"):
            shutil.copyfile(CLI.with_name(module), second_cli.with_name(module))
        self.run_cli("init")
        record = self.observe("host-a/1")
        self.run_cli("confirm", record)
        handoff = self.run_cli("context", "--scope", "work", entrypoint=second_cli)
        self.assertEqual([r["statement"] for r in handoff["rules"]], [SUMMARY])
        self.run_cli("forget", "--scope", "general", "--key", "update-format", entrypoint=second_cli)
        self.assertEqual(self.rules("work"), [])

    def test_concurrent_hosts_preserve_distinct_evidence(self):
        self.run_cli("init")
        events = ["host-a/4", "host-b/8", "host-a/4", "host-c/1"]
        with ThreadPoolExecutor(max_workers=4) as pool:
            identifiers = list(pool.map(self.observe, events))
        self.assertEqual(len(set(identifiers)), 1)
        candidate = self.run_cli("review")["candidates"][0]
        self.assertEqual(candidate["evidence_count"], len(set(events)))
        self.assertEqual(self.rules(), [])

    def test_user_can_carry_a_decision_rule_and_its_exception_in_their_own_language(self):
        self.run_cli("init")
        ordinary = self.observe("lunch/1", key="food-choice", kind="decision",
                                statement="选餐时优先步行能到的店。",
                                evidence="平时选餐，我宁可走路过去。")
        family = self.observe("family/7", key="food-choice", scope="family", kind="value",
                              statement="带长辈聚餐时，优先考虑无障碍入口。",
                              evidence="带我爸妈吃饭，我会先看轮椅进门方便不方便。")
        for identifier in (ordinary, family):
            self.run_cli("confirm", identifier)
        family_context = self.rules("family")
        self.assertEqual([(r["kind"], r["statement"]) for r in family_context],
                         [("value", "带长辈聚餐时，优先考虑无障碍入口。")])
        self.assertEqual(self.rules("weekday")[0]["kind"], "decision")
        self.assertNotIn("我爸妈", json.dumps(family_context, ensure_ascii=False))


if __name__ == "__main__":
    unittest.main()
