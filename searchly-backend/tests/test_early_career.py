
import random
import unittest

from jobs.early_career import (
    classify_job,
    discovery_order,
    industry_for,
    matches_level
)


class EarlyCareerTests(unittest.TestCase):

    def test_graduate_jobs(self):

        titles = [
            "Junior Software Developer",
            "Graduate Trainee",
            "Entry-level HR Assistant",
            "Junior Financial Analyst"
        ]

        for title in titles:
            job = classify_job(title, "")
            self.assertEqual(job["career_level"], "early")


    def test_no_experience(self):

        job = classify_job(
            "Lab Technician",
            "No prior experience required."
        )

        self.assertEqual(job["career_level"], "early")


    def test_limited_experience(self):

        job = classify_job(
            "Research Assistant",
            "1–2 years of research experience required."
        )

        self.assertEqual(job["career_level"], "possible")


    def test_wrong_entry_level(self):

        job = classify_job(
            "Entry-level Accountant",
            "Minimum 3 years of experience."
        )

        self.assertEqual(job["career_level"], "experienced")


    def test_preferred_experience(self):

        job = classify_job(
            "Junior HR Assistant",
            """
            <h3>Required qualifications</h3>
            <li>1 year of experience</li>
            <h3>Preferred qualifications</h3>
            <li>3 years of experience</li>
            """
        )

        self.assertEqual(job["career_level"], "early")
        self.assertEqual(job["required_experience_years"], 1)
        self.assertEqual(job["preferred_experience_years"], 3)


    def test_unclear_experience(self):

        job = classify_job(
            "Junior Analyst",
            "3+ years of experience."
        )

        self.assertEqual(job["career_level"], "unknown")


    def test_unknown_experience(self):

        job = classify_job(
            "Office Coordinator",
            "A bachelor's degree."
        )

        self.assertEqual(job["career_level"], "unknown")


    def test_senior_and_internship(self):

        jobs = [
            ("Senior Research Assistant", "experienced"),
            ("Finance Intern", "internship")
        ]

        for title, level in jobs:

            job = classify_job(
                title,
                "No experience required."
            )

            self.assertEqual(job["career_level"], level)
            self.assertFalse(matches_level(job, "graduate"))
            self.assertTrue(matches_level(job, "all"))


    def test_training(self):

        job = classify_job(
            "Training Manager",
            "5 years of experience required. Training provided."
        )

        self.assertEqual(job["career_level"], "experienced")


    def test_industry(self):

        job = {
            "title": "HR Assistant",
            "category": "Software"
        }

        self.assertEqual(
            industry_for(job),
            "Human resources"
        )


    def test_job_diversity(self):

        jobs = [
            {
                "id": str(i),
                "title": f"Junior Developer {i}",
                "company": "X"
            }
            for i in range(10)
        ]

        jobs += [
            {
                "id": "hr",
                "title": "HR Assistant",
                "company": "Y"
            },
            {
                "id": "lab",
                "title": "Lab Technician",
                "company": "Z"
            },
            {
                "id": "bank",
                "title": "Bank Associate",
                "company": "W"
            }
        ]

        jobs.append(dict(jobs[-1], id="duplicate"))

        results = discovery_order(
            jobs,
            random.Random(42)
        )

        self.assertEqual(len(results), 13)

        industries = {
            industry_for(job)
            for job in results[:4]
        }

        self.assertEqual(len(industries), 4)

        self.assertEqual(
            {job["id"] for job in results},
            {job["id"] for job in jobs[:-1]}
        )


if __name__ == "__main__":
    unittest.main()
