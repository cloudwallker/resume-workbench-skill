import copy
import unittest
from rw.targeting import analyze_jd, recommend_experiences


class TargetingTests(unittest.TestCase):
    def test_diversify_prefers_new_requirements_without_mutating_or_including_pending_facts(self):
        master = {"experiences": [
            {"id": "A", "title": "SQL Python", "status": "confirmed"},
            {"id": "B", "title": "SQL Python", "status": "confirmed"},
            {"id": "C", "title": "Linux", "status": "confirmed"},
            {"id": "D", "title": "SQL Python Linux", "status": "pending"},
        ]}
        before = copy.deepcopy(master)
        jd = "SQL\nPython\nLinux"
        regular = recommend_experiences(master, jd, 2)
        self.assertEqual(regular["selected_ids"], ["A", "B"])
        diverse = recommend_experiences(master, jd, 3, diversify=True)
        self.assertEqual(diverse["selected_ids"], ["A", "C", "B"])
        self.assertEqual([row["additional_requirement_ids"] for row in diverse["candidates"]],
                         [["r1", "r2"], ["r3"], []])
        self.assertEqual(recommend_experiences(master, jd, 0, diversify=True)["selected_ids"], [])
        self.assertEqual(master, before)

    def test_partial_match_is_scoped_to_one_confirmed_experience(self):
        inputs = {"experiences": [{"id": term, "title": term, "status": "confirmed"}
                                  for term in ["Python", "SQL"]]}
        result = recommend_experiences(inputs, "Python and SQL\nPython")
        python, sql = result["candidates"]
        self.assertEqual(python["reasons"][0]["unmatched_keywords"], ["sql"])
        self.assertEqual(python["reasons"][1]["unmatched_keywords"], [])
        self.assertEqual(sql["reasons"][0]["unmatched_keywords"], ["python"])
        self.assertEqual(sql["matched_requirement_ids"], ["r1"])

    def test_full_width_terms_and_dates_keep_original_evidence(self):
        jd = "2026年项目计划\n2.5 年工作经验\n３＋ 年经验\nＰｙｔｈｏｎ 和 C＋＋"
        rows = analyze_jd(jd)["requirements"]
        self.assertEqual([r["kind"] for r in rows],
                         ["skill_or_responsibility", "qualification", "qualification", "skill_or_responsibility"])
        self.assertEqual([r["text"] for r in rows], jd.splitlines())
        master = {"experiences": [{"id": "demo", "title": "Python Ｃ＋＋", "kind": "project",
                                   "status": "confirmed", "bullets": []}]}
        matches = recommend_experiences(master, jd)["candidates"][0]["reasons"]
        self.assertEqual(set(matches[0]["matched_keywords"]), {"python", "c++"})

    def test_technical_punctuation_and_experience_thresholds(self):
        rows = analyze_jd("Mastering C++ and Node.js.\n3+ years in C#.\n要求：2+ 年经验\nPh.D. in CS")["requirements"]
        self.assertEqual([r["kind"] for r in rows], [
            "skill_or_responsibility", "qualification", "qualification", "qualification"])
        self.assertIn("node.js", rows[0]["keywords"])
        self.assertIn("c++", rows[0]["keywords"])
        self.assertIn("c#", rows[1]["keywords"])
        self.assertNotIn("node.js.", rows[0]["keywords"])

    def test_terminal_period_does_not_hide_matching_technical_evidence(self):
        master = {"experiences": [{"id": "demo", "title": "Node.js", "kind": "project",
                                   "status": "confirmed", "bullets": []}]}
        report = recommend_experiences(master, "Node.js.")
        self.assertEqual(report["candidates"][0]["matched_requirement_ids"], ["r1"])

    def test_requirements_keep_qualification_and_language_context(self):
        report = analyze_jd('岗位要求：\n1. 本科及以上学历\n2. 熟悉 Python 和 SQL\n3. 三年以上数据分析经验')
        self.assertEqual(len(report['requirements']), 3)
        self.assertTrue(any('本科' in r['text'] and r['kind'] == 'qualification' for r in report['requirements']))
        self.assertEqual(report['method'], 'keyword_heuristic')

    def test_no_matching_requirements_still_report_gaps(self):
        master = {'experiences': [{'id': 'x', 'kind': 'work', 'title': '运营', 'status': 'confirmed', 'bullets': []}]}
        report = recommend_experiences(master, '要求：Python 开发经验\n必须持有注册会计师证书')
        self.assertEqual(len(report['gaps']), 2)
        self.assertNotIn('ats_score', report)

    def test_keyword_evidence_does_not_prove_qualification_and_facts_stay_intact(self):
        master = {'experiences': [{'id': 'p', 'kind': 'project', 'title': 'Python 工具', 'tags': ['Python'],
                  'status': 'confirmed', 'start': '2024-01', 'bullets': [{'text': '团队协作开发 Python 工具', 'status': 'confirmed', 'contribution': 'team'}]},
                  {'id': 'c', 'kind': 'certificate', 'title': '注册会计师', 'status': 'pending', 'bullets': []}]}
        before = copy.deepcopy(master)
        report = recommend_experiences(master, 'Python 开发\n必须持有注册会计师证书', limit=1)
        self.assertEqual(report['candidates'][0]['id'], 'p')
        self.assertTrue(report['candidates'][0]['reasons'])
        self.assertTrue(any('注册会计师' in g['requirement'] for g in report['gaps']))
        self.assertEqual(master, before)
        self.assertNotIn('qualified', report)

    def test_without_jd_returns_general_recommendations(self):
        report = recommend_experiences({'experiences': [{'id': 'v', 'kind': 'volunteer', 'title': '社区服务', 'status': 'confirmed', 'bullets': []}]}, '')
        self.assertEqual(report['candidates'][0]['id'], 'v')
        self.assertEqual(report['gaps'], [])

    def test_english_keyword_boundary_does_not_claim_java_from_javascript(self):
        master = {'experiences': [{'id': 'web', 'title': 'JavaScript frontend', 'kind': 'project', 'status': 'confirmed', 'bullets': []}]}
        report = recommend_experiences(master, 'Java backend development')
        self.assertEqual(report['candidates'][0]['matched_requirement_ids'], [])
        self.assertTrue(report['candidates'][0]['reasons'])
        self.assertEqual(len(report['gaps']), 1)


if __name__ == '__main__':
    unittest.main()
