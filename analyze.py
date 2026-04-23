import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

DB = "sauktiniai_clean.db"

conn = sqlite3.connect(DB)

# join readable names
df = pd.read_sql_query("""
SELECT p.*, d.name AS type_name
FROM people p
LEFT JOIN descriptions d ON p.type = d.type
""", conn)

sns.set_theme(style="whitegrid")

def saveplot(name):
    path = f"graphs/{name}"
    plt.tight_layout()
    plt.savefig(path, dpi=140)
    plt.legend(loc="center left", bbox_to_anchor=(1.02, 0.5), borderaxespad=0)
    plt.close()
    


# 1. STATUS DISTRIBUTION (PIE)
plt.figure(figsize=(8,4))

counts = df["type_name"].value_counts()
percent = counts / counts.sum() * 100

labels = [f"{name} ({p:.1f}%)" for name, p in zip(counts.index, percent)]

plt.pie(counts, labels=None, startangle=90)
plt.legend(labels, loc="center left", bbox_to_anchor=(1.02, 0.5))

plt.title("Nurodymų pasiskirstymas")

# reserve space for legend
plt.subplots_adjust(right=0.72)

saveplot("01_type_distribution.png")




# 2. BIRTH YEAR DISTRIBUTION
plt.figure(figsize=(12,6))

birth_counts = df["birth_year"].value_counts().sort_index()

ax = birth_counts.plot(kind="bar")

ax.set_xticklabels(
    [str(int(y)) for y in birth_counts.index],
    rotation=0
)

plt.title("Karo prievolininkų pasiskirstymas pagal gimimo metus")
plt.xlabel("Gimimo metai")
plt.ylabel("Žmonių skaičius")

saveplot("02_birth_year_distribution.png")



# 3. DEADLINE TIMELINE (WEEKLY SMOOTHED)
timeline = df.dropna(subset=["date"]).copy()
timeline["date"] = pd.to_datetime(timeline["date"], errors="coerce")
timeline = timeline.dropna(subset=["date"])

# only provide_data
timeline = timeline[timeline["type"] == "provide_data"]

# align to ISO week start (Monday)
timeline["week_start"] = timeline["date"].dt.to_period("W-MON").dt.start_time

weekly_counts = timeline.groupby("week_start").size().sort_index()

plt.figure(figsize=(14,6))
ax = weekly_counts.plot(kind="bar")

# label each bar with YYYY-MM-DD of week start
ax.set_xticklabels(
    [d.strftime("%m-%d") for d in weekly_counts.index],
    rotation=80,
    ha="right"
)

plt.title("Duomenų pateikimo terminų pasiskirstymas pagal savaites")
plt.xlabel("Savaitės pradžia (MM-DD)")
plt.ylabel("Žmonių skaičius")

saveplot("03_timeline.png")


# 4. weekly timelines per region (normalized + shared timeline)

timeline = df.dropna(subset=["date"]).copy()
timeline["date"] = pd.to_datetime(timeline["date"], errors="coerce")
timeline = timeline.dropna(subset=["date"])

timeline = timeline[timeline["type"] == "provide_data"]
timeline["week_start"] = timeline["date"].dt.to_period("W-MON").dt.start_time

regions = sorted(df["region"].unique())

# ---- GLOBAL WEEK INDEX ----
all_weeks = (
    timeline["week_start"]
    .drop_duplicates()
    .sort_values()
)

# full matrix region x week
weekly_matrix = (
    timeline
    .groupby(["region","week_start"])
    .size()
    .unstack(fill_value=0)
    .reindex(index=regions, columns=all_weeks, fill_value=0)
)

# normalize by region population
region_sizes = df.groupby("region").size()
weekly_norm = weekly_matrix.div(region_sizes, axis=0)

# same y scale
global_max = weekly_norm.values.max()

# ---- PLOT ----
fig, axes = plt.subplots(3, 2, figsize=(16, 12))
axes = axes.flatten()

x = range(len(all_weeks))
labels = [d.strftime("%m-%d") for d in all_weeks]

for ax, region in zip(axes, regions):
    values = weekly_norm.loc[region]

    ax.bar(x, values)

    ax.set_title(region)
    ax.set_xlabel("Savaitės pradžia (MM-DD)")
    ax.set_ylabel("Santykinė dalis")
    ax.set_ylim(0, global_max)

    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=80, ha="right")

plt.suptitle("Duomenų pateikimo datų pasiskirstymas pagal regionus (normalizuota pagal regiono dydį ir suskirsta pagal savaites)")
plt.tight_layout(rect=[0,0,1,0.97])
plt.savefig("graphs/04_timeline_regions.png", dpi=140)
plt.close()


# 5. REGIONS PER SELECTED TYPE (normalized, readable titles)

selected_types = [
    "medical_check",
    "provide_data",
    "procedures",
    "postponed",
]

regions = sorted(df["region"].unique())

# map type -> human readable name
type_labels = (
    df[["type", "type_name"]]
    .drop_duplicates()
    .set_index("type")["type_name"]
    .to_dict()
)

# counts per region + type
type_matrix = (
    df.groupby(["region", "type"])
    .size()
    .unstack(fill_value=0)
)

# normalize by region population
region_sizes = df.groupby("region").size()
type_norm = type_matrix.div(region_sizes, axis=0)

for t in selected_types:
    if t not in type_norm.columns:
        continue

    values = type_norm[t].reindex(regions, fill_value=0)
    title = type_labels.get(t, t)

    plt.figure(figsize=(10,5))
    x = range(len(regions))

    plt.bar(x, values)

    plt.xticks(x, regions, rotation=45, ha="right")
    plt.ylabel("Santykinė dalis")
    plt.title(f"Regionų palyginimas — {title}")

    plt.tight_layout()
    plt.savefig(f"graphs/05_regions_{t}.png", dpi=140)
    plt.close()

