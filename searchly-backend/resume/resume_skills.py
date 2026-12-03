
from resume.skills import (
    extract_skills,
    skill_group,
    skill_evidence
)


def analyze_resume_skills(text):

    skills = extract_skills(text)

    technical = []
    transferable = []

    groups = {}

    for skill in skills:

        group = skill_group(skill)

        groups.setdefault(group, []).append(skill)

        if group == "Transferable":
            transferable.append(skill)

        else:
            technical.append(skill)

    evidence = skill_evidence(text)

    return {
        "technical_skills": technical,
        "transferable_skills": transferable,
        "all_skills": skills,
        "skill_groups": groups,
        "skill_evidence": evidence
    }
