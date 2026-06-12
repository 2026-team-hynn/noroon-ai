import pandas as pd

from batch.common.scaler import reverse_min_max_scale

df = pd.read_csv("data/raw/noise/noise_2014.csv", encoding="cp949")

# 예시 컬럼
noise_values = df["생활소음민원"]

min_value = noise_values.min()
max_value = noise_values.max()

df["noise_score"] = noise_values.apply(
    lambda x: reverse_min_max_scale(x, min_value, max_value)
)

print(df[["자치구", "noise_score"]])
