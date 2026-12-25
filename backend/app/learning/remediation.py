def fallback_feedback(question, attempt_number, answer, *, reasoning_invalid=False):
    hints = question.get('hints', [])
    if reasoning_invalid:
        return {'feedback': 'Rezultatul este corect, dar o egalitate din explicația ta nu este corectă. Verifică fiecare calcul.',
                'hint': hints[0] if hints else 'Verifică operațiile, pe rând.', 'recommended_next_action': 'retry',
                'reveal_solution': False, 'explanation_steps': []}
    if attempt_number >= 3:
        return {'feedback': 'Hai să parcurgem rezolvarea, pas cu pas. Apoi vei încerca un exercițiu asemănător.',
                'explanation_steps': question.get('solution', []), 'reveal_solution': True,
                'recommended_next_action': 'equivalent_question'}
    hint = hints[min(attempt_number - 1, len(hints) - 1)] if hints else 'Recitește cerința și încearcă să o împarți în pași mai mici.'
    return {'feedback': 'Mai încearcă! Gândește-te la datele din cerință.' if attempt_number == 1 else 'Să încercăm o altă cale. Luăm problema pas cu pas.',
            'hint': hint, 'explanation_steps': [], 'reveal_solution': False,
            'recommended_next_action': 'retry' if attempt_number == 1 else 'show_alternative_explanation'}
