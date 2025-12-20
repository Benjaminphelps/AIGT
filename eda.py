import pandas as pd
import matplotlib.pyplot as plt

# Load processed data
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





import numpy as np
import matplotlib.pyplot as plt

x = df["avgMinDistance"].to_numpy()
y = df["frustrationScore"].to_numpy()

# Remove NaNs
mask = ~np.isnan(x) & ~np.isnan(y)
x, y = x[mask], y[mask]

plt.figure(figsize=(5, 4))
plt.scatter(x, y, alpha=0.5)

# Quadratic fit (degree=2). Try 3 if you want a bit more flexibility.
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






