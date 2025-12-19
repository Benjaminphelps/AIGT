import os
import json
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import LeaveOneGroupOut, KFold, cross_val_predict
from sklearn.metrics import mean_squared_error, r2_score
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline


DATA_ROOT = "data"

sns.set_style("whitegrid")
plt.rcParams.update({'figure.figsize': (10, 6)})


all_records = []
sanity_violations = []

print(f"Scanning for data in '{DATA_ROOT}'...")

if not os.path.exists(DATA_ROOT):
    print(f"Error: Folder '{DATA_ROOT}' not found.")
    exit()

# Walk through player folders
for player_folder in os.listdir(DATA_ROOT):
    player_path = os.path.join(DATA_ROOT, player_folder)

    if not os.path.isdir(player_path):
        continue

    for file_name in os.listdir(player_path):
        if not file_name.endswith(".json"):
            continue

        file_path = os.path.join(player_path, file_name)

        try:
            with open(file_path, "r") as f:
                data = json.load(f)

            if 'levels' not in data:
                continue

            for level in data['levels']:
                s = level['levelSummary']
                agg = s.get('aggregatedStats', {})

                # Sanity Check Logic
                raw_timeouts = s["targetTimeouts"]
                corrected_timeouts = raw_timeouts + 1
                expected_targets = s["totalHits"] + corrected_timeouts

                if s["totalTargets"] != expected_targets:
                    sanity_violations.append(f"{player_folder}: Level {s['levelId']}")

                row = {
                    'player_id': player_folder,
                    'difficulty': s['difficultyLabel'],
                    'frustration_score': s['frustrationScore'],

                    # Features
                    'total_hits': s['totalHits'],
                    'total_misses': s['totalMisses'],
                    'timeouts': corrected_timeouts,
                    'max_miss_streak': s['maxMissStreak'],
                    'avg_velocity': agg.get('avgMeanVelocity'),
                    'avg_min_dist': agg.get('avgMinDistance'),
                    'avg_shots': agg.get('avgShotsPerTarget')
                }
                all_records.append(row)

        except Exception as e:
            print(f"Error reading {file_name}: {e}")

# Create DataFrame
df = pd.DataFrame(all_records)

print(f"\nSuccessfully loaded {len(df)} levels from {df['player_id'].nunique()} players.")
if sanity_violations:
    print(f"⚠️ Warning: {len(sanity_violations)} data consistency issues detected.")

if df.empty:
    print("No data found! Check folder structure.")
    exit()


# Encode Difficulty
diff_map = {'easy': 0, 'medium': 1, 'hard': 2}
df['difficulty_encoded'] = df['difficulty'].map(diff_map).fillna(1)

feature_cols = [
    'difficulty_encoded', 'total_hits', 'total_misses',
    'timeouts', 'max_miss_streak', 'avg_velocity',
    'avg_min_dist', 'avg_shots'
]

# Drop missing data
df_clean = df.dropna(subset=feature_cols + ['frustration_score'])

X = df_clean[feature_cols]
y = df_clean['frustration_score']
groups = df_clean['player_id']

models = [
    ("Random Forest", Pipeline([
        ('scaler', StandardScaler()),
        ('model', RandomForestRegressor(n_estimators=100, random_state=42))
    ])),
    ("Gradient Boosting", Pipeline([
        ('scaler', StandardScaler()),
        ('model', GradientBoostingRegressor(n_estimators=100, random_state=42))
    ])),
    ("Linear Regression", Pipeline([
        ('scaler', StandardScaler()),
        ('model', LinearRegression())
    ]))
]

# Validation Strategy
if df_clean['player_id'].nunique() > 1:
    cv = LeaveOneGroupOut()
    print("Validation: Leave-One-Group-Out (Robust)")
else:
    cv = KFold(n_splits=min(3, len(df_clean)), shuffle=True, random_state=42)
    print("Validation: K-Fold (Debug Mode)")

results = []
best_model_name = ""
best_mse = float("inf")
best_preds = []

print("\n--- Training Results ---")

for name, pipeline in models:
    try:
        preds = cross_val_predict(pipeline, X, y, groups=groups, cv=cv)

        mse = mean_squared_error(y, preds)
        r2 = r2_score(y, preds)

        results.append({"Model": name, "MSE": mse, "R2": r2})

        # Keep track of winner for plotting
        if mse < best_mse:
            best_mse = mse
            best_model_name = name
            best_preds = preds

    except ValueError as e:
        print(f"Skipping {name}: {e}")

results_df = pd.DataFrame(results).sort_values(by="MSE", ascending=True)
print(results_df)

if results_df.empty:
    exit()

print(f"\n The best model: {best_model_name}")


print("\nGenerating Plots...")

plt.figure(figsize=(8, 5))
sns.barplot(x="MSE", y="Model", data=results_df, palette="viridis", hue="Model", legend=False)
plt.title("Model Comparison (Lower MSE is Better)")
plt.xlabel("Mean Squared Error")
plt.tight_layout()
plt.show()

plt.figure(figsize=(6, 6))
plt.scatter(y, best_preds, alpha=0.6, color='blue')
plt.plot([y.min(), y.max()], [y.min(), y.max()], 'r--', lw=2)  # Perfect prediction line
plt.xlabel("Actual Frustration Score")
plt.ylabel(f"Predicted Score ({best_model_name})")
plt.title(f"AI Performance: Actual vs Predicted")
plt.tight_layout()
plt.show()

# Feature Importance
winner_pipeline = [m for n, m in models if n == best_model_name][0]
winner_pipeline.fit(X, y)

# Check if the best is a tree model or Linear model
if hasattr(winner_pipeline.named_steps['model'], 'feature_importances_'):
    importances = winner_pipeline.named_steps['model'].feature_importances_
    feat_df = pd.DataFrame({'Feature': feature_cols, 'Importance': importances})
    feat_df = feat_df.sort_values(by='Importance', ascending=False)

    plt.figure(figsize=(10, 6))
    sns.barplot(x="Importance", y="Feature", data=feat_df, palette="magma", hue="Feature", legend=False)
    plt.title(f"What drives Frustration? ({best_model_name})")
    plt.tight_layout()
    plt.show()

elif hasattr(winner_pipeline.named_steps['model'], 'coef_'):
    importances = winner_pipeline.named_steps['model'].coef_
    feat_df = pd.DataFrame({'Feature': feature_cols, 'Coefficient': importances})
    feat_df = feat_df.sort_values(by='Coefficient', key=abs, ascending=False)

    plt.figure(figsize=(10, 6))
    sns.barplot(x="Coefficient", y="Feature", data=feat_df, palette="coolwarm", hue="Feature", legend=False)
    plt.title(f"Feature Coefficients ({best_model_name})")
    plt.axvline(0, color='black', linewidth=0.8)
    plt.tight_layout()
    plt.show()