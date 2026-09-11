import pandas as pd

# CSV 읽기
df = pd.read_csv("data/raw/noise/raw_dataset_noise.csv")

# 출력 확인
print(df.head())
print(df.columns)
