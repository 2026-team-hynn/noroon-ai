def reverse_min_max_scale(value, min_value, max_value):
    if max_value == min_value:
        return 50.0

    score = 100 - ((value - min_value) / (max_value - min_value) * 100)

    return round(score, 2)
