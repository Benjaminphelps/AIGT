import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

df = pd.read_csv("data/processed/level_data.csv")

plt.figure(figsize=(5, 4))

order = ["easy", "medium", "hard"]
df["difficulty"] = pd.Categorical(df["difficulty"], categories=order, ordered=True)

groups = [df.loc[df["difficulty"] == d, "frustrationScore"].dropna() for d in order]
plt.boxplot(groups, labels=["Easy", "Medium", "Hard"], showfliers=True)

plt.title("Frustration score by difficulty level")
plt.xlabel("Difficulty level")
plt.ylabel("Frustration score (1–7)")
plt.tight_layout()
plt.show()


x = df["avgMinDistance"].to_numpy()
y = df["frustrationScore"].to_numpy()

plt.figure(figsize=(5, 4))
plt.scatter(x, y, alpha=0.5)

degree = 3
coeffs = np.polyfit(x, y, degree)
poly = np.poly1d(coeffs)

x_line = np.linspace(x.min(), x.max(), 200)
plt.plot(x_line,
    poly(x_line),
    color="red",
    linestyle="--",
    linewidth=2)

plt.xlabel("Average minimum cursor–target distance (pixels)")
plt.ylabel("Frustration score (1–7)")
plt.title("Minimum Cursor-Target Distance vs Frustration")
plt.tight_layout()
plt.show()







