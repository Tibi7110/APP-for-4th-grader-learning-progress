"""Local, versioned educational content and ID-based lookups."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[3]


class Curriculum:
    def __init__(self, path=ROOT / 'knowledge'):
        self.path = Path(path)
        self.data = self._read('curriculum.json')
        self.exercises = self._read('exercises.json')
        if isinstance(self.exercises, dict):
            self.exercises = self.exercises['exercises']
        self.competencies = {}
        self.lessons = {}
        self.questions = {q['id']: q for q in self.exercises}
        self.tests = self.data.get('tests', [])
        if (self.path / 'tests.json').exists():
            extra = self._read('tests.json')
            self.tests += extra if isinstance(extra, list) else extra['tests']
        for subject in self.data['subjects']:
            for chapter in subject['chapters']:
                for topic in chapter['topics']:
                    for competency in topic['competencies']:
                        metadata = {'subject': subject['id'], 'chapter': chapter['id'],
                                    'topic': topic['id'], 'topic_title': topic['title']}
                        item = {**competency, **metadata}
                        self.competencies[item['id']] = item
                        for lesson in item['lessons']:
                            self.lessons[lesson['id']] = {**lesson, **metadata,
                                                          'competency': item['id'],
                                                          'prerequisites': item.get('prerequisites', [])}

    def _read(self, name):
        return json.loads((self.path / name).read_text(encoding='utf-8'))

    def relevant(self, competency):
        item = self.competencies.get(competency, {})
        return {'lesson': item.get('lessons', [])[:1],
                'prerequisites': [self.competencies[p] for p in item.get('prerequisites', [])
                                  if p in self.competencies]}

    def candidates(self, subject, topic=None, competency=None, *, include_test_only=False):
        return [q for q in self.questions.values()
                if q.get('validation_status') == 'verified' and q['subject'] == subject
                and (include_test_only or not q.get('test_only'))
                and (not topic or q['topic'] == topic)
                and (not competency or q['competency'] == competency)]


def public_question(q, catalog=None):
    fields = ('id', 'subject', 'topic', 'competency', 'difficulty', 'question',
              'answer_type', 'options', 'visual', 'passage', 'matching_left',
              'matching_right', 'items', 'answer_placeholder', 'points', 'source')
    result = {key: q[key] for key in fields if key in q}
    if q.get('topic') == 'math.geometry' and not result.get('visual'):
        known = (catalog or {}).get(q.get('id'), {})
        if known.get('question') == q.get('question') and known.get('visual'):
            result['visual'] = known['visual']
        else:
            provenance = q.get('provenance')
            if isinstance(provenance, dict) and provenance.get('template') in ('perimeter', 'area'):
                from ..services.ai.question_generator import render_template
                parameters = provenance.get('parameters', {})
                if not all(key in parameters for key in ('a', 'b', 'c')):
                    return result
                rebuilt = render_template(provenance['template'], parameters)
                if rebuilt['question'] == q['question']:
                    result['visual'] = rebuilt['visual']
    return result
