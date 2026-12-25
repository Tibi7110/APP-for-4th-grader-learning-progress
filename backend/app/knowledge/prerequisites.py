"""Order prerequisite practice by observed mastery."""


def weakest_prerequisite(curriculum, competency, profile):
    prerequisites = curriculum.competencies.get(competency, {}).get('prerequisites', [])
    return min(prerequisites, key=lambda p: profile.get(p, 0), default=None)
