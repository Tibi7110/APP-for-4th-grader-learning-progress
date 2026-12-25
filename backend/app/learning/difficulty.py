def target_difficulty(score):
    return 1 if score < 0.35 else 2 if score < 0.55 else 3 if score < 0.75 else 4 if score < 0.9 else 5
