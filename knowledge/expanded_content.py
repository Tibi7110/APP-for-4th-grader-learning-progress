"""Extend the existing bank to exactly 2,500 original exercises and simulations."""
from collections import defaultdict
import json
from random import Random

from expanded_math import math_items
from expanded_romanian import romanian_items


def expand_bank(competencies, exercises, question_factory, tests):
    pools=defaultdict(list)

    def fingerprint(item):
        options=item.get('options')
        if isinstance(options,list):
            options=sorted(options,key=lambda value:json.dumps(value,ensure_ascii=False,sort_keys=True))
        return json.dumps([' '.join(item['question'].split()).casefold(),options,item.get('visual'),item.get('passage')],ensure_ascii=False,sort_keys=True)

    existing={fingerprint(item) for item in exercises}

    def collect(competency, question, answer, solution, hint, **kwargs):
        item=question_factory(question,answer,solution,hint,**kwargs)
        signature=fingerprint(item)
        if signature not in existing:
            existing.add(signature)
            pools[competency].append(item)

    def choice(competency, question, answer, distractors, solution, hint, **kwargs):
        collect(competency,question,answer,solution,hint,kind='multiple_choice',options=[answer,*distractors],**kwargs)

    math_items(collect,choice)
    romanian_items(collect,choice)
    assert set(pools)==set(competencies)
    target=2500-len(exercises)
    assert sum(map(len,pools.values()))>=target

    # Give every competency comparable expansion. If there are extra variants,
    # favor more demanding ones and retain the original deterministic ordering.
    selection={}
    for competency,items in pools.items():
        limit=32 if competency.startswith('romanian.') else 31
        ranked=sorted(range(len(items)),key=lambda i:-items[i]['difficulty'])
        selection[competency]=set(ranked[:limit])
    while sum(map(len,selection.values()))<target:
        for competency,items in pools.items():
            remaining=[i for i in range(len(items)) if i not in selection[competency]]
            if remaining:
                selection[competency].add(max(remaining,key=lambda i:items[i]['difficulty']))
                if sum(map(len,selection.values()))==target:
                    break
    assert sum(map(len,selection.values()))==target

    by_competency=defaultdict(list)
    for competency,items in pools.items():
        metadata=competencies[competency]
        for index in sorted(selection[competency]):
            item={key:value for key,value in items[index].items() if value is not None}
            # Index follows the candidate pool, so IDs survive future additions.
            identifier=f'{competency}.advanced.{index+1:03}'
            if item['answer_type'] in ('multiple_choice','multiple_select'):
                item['options']=list(item['options'])
                Random(identifier).shuffle(item['options'])
            item.update(id=identifier,subject=competency.split('.')[0],topic=competency.rsplit('.',1)[0],competency=competency,
                        prerequisites=metadata['prerequisites'],grade=metadata['grade'],validation_status='verified',
                        source='Exercițiu original — consolidare și pregătire pentru admiterea în clasa a V-a',
                        provenance='original_local',explanation=item.get('explanation') or item['solution'][-1],
                        misconceptions=item['misconceptions'] or ['conceptual_error','incomplete_reasoning'])
            exercises.append(item)
            by_competency[competency].append(item)

    # The simulations draw distinct, challenging new items. They are reserved
    # for the named papers so practice does not expose their exact answers.
    math_topics=[
        'math.operations.order','math.operations.unknown','math.numbers.place_value','math.fractions.fraction_of_quantity',
        'math.problems.bar_model','math.problems.comparison','math.problems.reverse','math.problems.false_assumption',
        'math.patterns.combinatorics','math.patterns.sequences','math.geometry.perimeter','math.geometry.area',
    ]
    language_topics=[
        'romanian.reading.details','romanian.reading.inference','romanian.reading.main_idea','romanian.reading.literary',
        'romanian.vocabulary.synonyms','romanian.vocabulary.polysemy','romanian.vocabulary.word_family',
        'romanian.grammar.adjective','romanian.orthography.spelling','romanian.syntax.subject_predicate',
        'romanian.syntax.sentence','romanian.writing.narrative',
    ]
    def paper(identifier,title,subject,topics,minutes,weights,base=10):
        questions=[]
        for competency in topics:
            candidates=[q for q in by_competency[competency] if not q.get('test_only')]
            # Vary selected content among papers instead of repeatedly using
            # the first problem of a particular type.
            Random(identifier+competency).shuffle(candidates)
            question=max(candidates,key=lambda q:q['difficulty'])
            question.update(test_only=True,provenance='original_simulation',source='Simulare originală de admitere în clasa a V-a')
            questions.append(question)
        assert len(questions)==len(weights)
        points={q['id']:weight for q,weight in zip(questions,weights)}
        for q in questions:
            q['points']=points[q['id']]
            if q['subject']=='math' and q['competency'] in ('math.problems.bar_model','math.problems.reverse','math.problems.comparison','math.problems.false_assumption'):
                # Admission papers assess the method and intermediate steps.
                weight=points[q['id']]
                steps=q['solution']
                each,extra=divmod(weight,len(steps))
                q['question']+=' Prezintă toate calculele și explică metoda folosită.'
                q['answer_type']='reasoning'
                q['partial_credit']=True
                q['rubric']=[{'id':f'step_{i+1}','description':step,'points':each+(i<extra)} for i,step in enumerate(steps)]
        definition=dict(id=identifier,title=title,subject=subject,type='admission',duration_minutes=minutes,
                        question_ids=[q['id'] for q in questions],source='Subiecte originale de pregătire, clasa a V-a',
                        scoring='90 de puncte pentru exerciții și 10 puncte din oficiu.',scoring_method='points',
                        points=points,base_points=base,max_points=base+sum(weights),official=False,original_simulation=True)
        if subject=='mixed':
            definition['base_points_by_subject']={'math':5,'romanian':5}
        tests.append(definition)

    weights=[5,5,5,5,8,7,10,10,10,7,8,10]
    for number in (1,2):
        paper(f'admission-grade5-math-{number}',f'Admitere clasa a V-a — matematică, varianta {number}', 'math',math_topics,90,weights)
        paper(f'admission-grade5-romanian-{number}',f'Admitere clasa a V-a — limba română, varianta {number}', 'romanian',language_topics,90,[5,8,8,5,5,6,6,5,5,5,7,25])
        mixed_math=[math_topics[i] for i in ((0,3,4,6,8,10) if number==1 else (1,2,5,7,9,11))]
        mixed_language=[language_topics[i] for i in ((0,1,4,6,10,11) if number==1 else (2,3,5,7,8,11))]
        paper(f'admission-grade5-mixed-{number}',f'Admitere clasa a V-a — simulare mixtă, varianta {number}', 'mixed',mixed_math+mixed_language,120,[5,7,8,8,9,8,5,6,6,6,7,15])
    assert len(exercises)==2500
