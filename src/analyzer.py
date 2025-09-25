import csv, statistics, os, sys
from datetime import datetime

# Convert safely to float
def to_float(x):
    try:
        return float(str(x).strip())
    except:
        return None

# Format seconds into M:SS.mmm
def format_time(seconds: float) -> str:
    if seconds is None:
        return "N/A"
    minutes = int(seconds // 60)
    secs = seconds % 60
    return f"{minutes}:{secs:06.3f}"

# Load CSV
def load_rows(path):
    with open(path, newline='') as f:
        return list(csv.DictReader(f))

# Validate data
def validate(rows):
    errs = []
    for i, r in enumerate(rows, start=1):
        for k in ['lap', 's1', 's2', 's3', 'lap_time']:
            if r.get(k) is None or to_float(r[k]) is None:
                errs.append(f"Row {i}: bad {k} -> {r.get(k)}")
    return (len(errs) == 0, errs)

# Compute metrics
def compute(rows):
    laps = [to_float(r['lap_time']) for r in rows if to_float(r['lap_time']) is not None]
    if not laps:
        return None

    best = min(laps)
    avg = statistics.mean(laps)
    consistency = 1 - (statistics.pstdev(laps) / avg if avg > 0 else 0)
    theo_best = sum(min(to_float(r[s]) for r in rows if to_float(r[s]) is not None) for s in ['s1', 's2', 's3'])
    outliers = [l for l in laps if abs(l - avg) > 2 * statistics.pstdev(laps)]

    return {
        "best": best,
        "avg": avg,
        "consistency": consistency,
        "theo_best": theo_best,
        "outliers": outliers,
        "laps": laps
    }

# Generate report
def report(path, track, car):
    rows = load_rows(path)
    ok, errs = validate(rows)
    if not ok:
        return f"Errors:\n" + "\n".join(errs)

    m = compute(rows)
    if not m:
        return "No valid laps found."

    # Format outlier laps as readable times
    outlier_times = [format_time(x) for x in m['outliers']]

    out = f"""
Session report ({track} – {car})
Best lap: {format_time(m['best'])}
Average: {format_time(m['avg'])}
Consistency: {m['consistency']*100:.1f}%
Theoretical best: {format_time(m['theo_best'])}
Outlier laps: {outlier_times}
"""

    # Save with timestamp in filename
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = f"reports/{track}_{car}_{timestamp}.txt"
    with open(filename, "w") as f:
        f.write(out)

    return out

# Main
if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python3 src/analyzer.py <track> <car>")
        sys.exit(1)

    track = sys.argv[1]
    car = sys.argv[2]
    path_csv = f"data/{track}/{car}.csv"

    if not os.path.exists(path_csv):
        print(f"No data found for {track}/{car}")
        sys.exit(1)

    print(report(path_csv, track, car))
    