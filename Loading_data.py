import json
import os
import pandas as pd

RAW_DATA_DIR = "data/raw"
OUTPUT_PATH = "data/processed/level_data.csv"

rows = []
sanity_violations = []

for player_id in os.listdir(RAW_DATA_DIR):
    player_path = os.path.join(RAW_DATA_DIR, player_id)
    if not os.path.isdir(player_path):
        continue

    for file_name in os.listdir(player_path):
        if not file_name.endswith(".json"):
            continue

        file_path = os.path.join(player_path, file_name)

        with open(file_path, "r") as f:
            data = json.load(f)

        for level in data.get("levels", []):
            
            summary = level["levelSummary"]
            agg = summary.get("aggregatedStats", {})
            raw_timeouts = summary["targetTimeouts"]
            corrected_timeouts = raw_timeouts + 1

            # --- Sanity check ---
            if summary["totalTargets"] != summary["totalHits"] + corrected_timeouts:
                sanity_violations.append({
                    "player": player_id,
                    "file": file_name,
                    "levelId": summary["levelId"],
                    "totalTargets": summary["totalTargets"],
                    "hits_plus_timeouts": summary["totalHits"] + summary["targetTimeouts"]
                })


            row = {
                # Identifiers
                "player_id": player_id,
                "file_id": file_name,
                "levelId": summary["levelId"],
                "difficulty": summary["difficultyLabel"],

                # Target
                "frustrationScore": summary["frustrationScore"],

                # Core stats
                "targetLifespanConfig": summary["targetLifespanConfig"],
                "totalTime": summary["totalTime"],
                "totalTargets": summary["totalTargets"],
                "totalHits": summary["totalHits"],
                "totalMisses": summary["totalMisses"],
                "targetTimeouts":corrected_timeouts,
                "maxHitStreak": summary["maxHitStreak"],
                "maxMissStreak": summary["maxMissStreak"],
             
                # Aggregated stats
                "avgShotsPerTarget": agg.get("avgShotsPerTarget"),
                "maxShotsPerTarget": agg.get("maxShotsPerTarget"),
                "stdShotsPerTarget": agg.get("stdShotsPerTarget"),
                "avgMinDistance": agg.get("avgMinDistance"),
                "avgMeanVelocity": agg.get("avgMeanVelocity"),
                "avgMeanDistance": agg.get("avgMeanDistance"),
            }
            rows.append(row)

# --- Create DataFrame ---
df = pd.DataFrame(rows)

# --- Save ---
os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
df.to_csv(OUTPUT_PATH, index=False)

# --- Report sanity issues ---
print(f"Saved {len(df)} rows to {OUTPUT_PATH}")

if sanity_violations:
    print("\n⚠️ Sanity check violations (targets != hits + timeouts):")
    for v in sanity_violations:
        print(v)
else:
    print("\n✅ No sanity violations found.")
