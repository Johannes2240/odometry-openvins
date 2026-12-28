"""Builds Odometry_Report.pdf from the text in this folder and the results in part3_odometry and part6_odometry (Windows, needs Edge).
usage: python build.py --name "Full Name" --id "ID" --repo "https://github.com/..." """
import argparse, csv, os, re, statistics as st, subprocess, tempfile, pathlib
os.chdir(pathlib.Path(__file__).parent); a = argparse.ArgumentParser()
todo = lambda t: f'<mark>[{t}]</mark>'
a.add_argument("--name", default=todo("YOUR NAME")); a.add_argument("--id", default=todo("YOUR ID")); a.add_argument("--repo", default=todo("REPOSITORY LINK")); a.add_argument("--date", default="28 December 2026")
a = a.parse_args(); rd = lambda f: open(f, encoding="utf8").read()
R = list(csv.DictReader(open("../part3_odometry/results/part3_runs.csv")))
v = lambda m, k, f=1: sorted(float(r[k]) * f for r in R if r["mode"] == m)
def pm(m, k, f, d=1):
    x = v(m, k, f); return f"{st.mean(x):.{d}f} &plusmn; {st.stdev(x):.{d}f}" if st.stdev(x) > 1e-9 else f"{x[0]:.{d}f} (all)"
K = [("ate_m", 100, 1), ("ate_deg", 1, 2), ("rpe1_m", 100, 1), ("rpe8_m", 100, 1), ("rpe8_deg", 1, 2)]
def med(k, f, d):
    y = sorted(float(q[k]) * f for q in R if q["mode"] == "live" and float(q["ate_m"]) < 10)
    return f"{st.median(v('live', k, f)):.{d}f} ({y[0]:.{d}f}&ndash;{y[-1]:.{d}f})"
row = lambda c, cls="": f"<tr{cls}>" + "".join(f"<td>{x}</td>" for x in c) + "</tr>"
T2 = row(["Released node*", 10] + [med(*k) for k in K])
for m, n in (("variant_queue", "Longer IMU queue"), ("serial", "Serial reader"), ("set2020feb", "Serial, February 2020 settings"), ("set2020jun", "Serial, June 2020 settings")):
    T2 += row([n, len(v(m, "ate_m"))] + [pm(m, *k) for k in K])
T3 = ""
for m, n in (("base", "Released behaviour"), ("copy", "Thread fixed"), ("queue", "Longer queue"), ("both", "Both fixed")):
    l, x = v("variant_" + m, "imu_lost"), v("variant_" + m, "ate_m", 100)
    T3 += row([n, f"{l[0]:.0f}&ndash;{l[-1]:.0f}" + (f" ({l[0]/291.2:.0f}&ndash;{l[-1]/291.2:.0f}%)" if l[-1] > 100 else ""), f"{x[0]:.1f}&ndash;{x[-1]:.1f}" if x[-1] - x[0] > .05 else f"{x[0]:.1f} (all)"])
T4 = row(["This work, released node, median of 10 runs", "OpenVINS", f"{st.median(v('live','ate4_m',100)):.1f}", f"{st.median(v('live','ate4_deg')):.2f}"])
for m, n in (("variant_queue", "longer IMU queue"), ("serial", "serial reader, mean of 7 runs")):
    T4 += row(["This work, " + n, "OpenVINS", f"{st.mean(v(m,'ate4_m',100)):.1f}", f"{st.mean(v(m,'ate4_deg')):.2f}"])
L, S = v("live", "ate_m", 100), v("live_solo", "ate_m", 100)
Q = {int(r["num_pts"]): r for r in csv.DictReader(open("../part6_odometry/results/summary.csv"))}
p6 = lambda r, k: f"{float(r[k]):.2f} &plusmn; {float(r[k+'_sd']):.2f}"
ROWS = "".join(f"<tr{' class=d' if n==200 else ''}><td>{n}{' (default)' if n==200 else ''}{'*' if n==20 else ''}</td><td>{float(r['tracked_left']):.0f} / {float(r['tracked_right']):.0f}</td>"
  f"<td>{p6(r,'ate_cm')}</td><td>{p6(r,'ate_deg')}</td><td>{p6(r,'rpe1_cm')}</td><td>{p6(r,'rpe8_cm')}</td><td>{float(r['total_ms']):.1f} ({float(r['total_min']):.1f}&ndash;{float(r['total_max']):.1f})</td></tr>" for n, r in Q.items())
D = dict(NAME=a.name, ID=a.id, REPO=a.repo, DATE=a.date, T2=T2, T3=T3, T4=T4, ROWS=ROWS, LMIN=f"{L[0]:.1f}", LMAX=f"{L[-2]:.1f}", SOLO=f"{S[0]:.1f}, {S[1]:.1f} and {S[2]:.1f}",
  Q=f"{v('variant_queue','ate_m',100)[0]:.1f}", LR=f"{st.median(v('live','ate4_m',100))/6.1:.1f}", FEB=f"{st.mean(v('set2020feb','ate4_m',100)):.1f}", JUN=f"{st.mean(v('set2020jun','ate4_m',100)):.1f}",
  R8=f"{st.mean(v('serial','rpe8_m',100)):.1f}", R8D=f"{st.mean(v('serial','rpe8_deg')):.2f}")
T = rd("front.html") + rd("part3.html") + rd("compare.html") + rd("conclusion.html") + "<h1>References</h1><ol class='ref'>{{REFS}}</ol>" + rd("appendix_b.html")
for k, x in D.items(): T = T.replace("{{%s}}" % k, x)
refs = dict(l.split("|", 1) for l in rd("references.txt").strip().splitlines()); order = []   # IEEE: numbered in order of first citation
def cite(m):
    if m[1] not in order: order.append(m[1])
    return f"[{order.index(m[1]) + 1}]"
T = re.sub(r"\{\{c:(\w+)\}\}", cite, T); assert set(order) == set(refs), set(refs) ^ set(order)
T = T.replace("{{REFS}}", "".join(f"<li>[{i+1}] {refs[k]}</li>" for i, k in enumerate(order))); assert "{{" not in T
open("report.html", "w", encoding="utf8", newline="\n").write('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Odometry from Papers to Real Data</title><style>' + rd("style.css") + "</style></head><body>" + T + "</body></html>")
edge = next(p for p in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe") if os.path.exists(p))
out = pathlib.Path("../Odometry_Report.pdf").resolve()
subprocess.run([edge, "--headless", "--disable-gpu", "--no-pdf-header-footer", "--user-data-dir=" + tempfile.gettempdir() + r"\edgepdf", f"--print-to-pdf={out}", pathlib.Path("report.html").resolve().as_uri()], check=True, capture_output=True)
print("written", out)
