"""
FINAL ASSIGNMENT : Schedule Search
Auteur : Jasdeep Singh - IPSA, April 2026
"""

import time
import random
import math
import itertools
from math import gcd
from functools import reduce


# PARTIE 1 : Mesure du WCET de τ1


def task_tau1():
    """Multiplie deux grands nombres aléatoires"""
    a = random.getrandbits(10000)
    b = random.getrandbits(10000)
    return a * b

def measure_wcet(n_runs=1000):
    """Mesure Min, Max, Q1, Q2, Q3 et WCET sur n_runs exécutions."""
    times = []
    for _ in range(n_runs):
        start = time.perf_counter()
        task_tau1()
        end = time.perf_counter()
        times.append((end - start) * 1e6)  # en microsecondes

    times.sort()
    n = len(times)
    wcet = times[-1]

    def percentile(data, p):
        idx = (len(data) - 1) * p / 100
        lo, hi = int(idx), min(int(idx) + 1, len(data) - 1)
        return data[lo] + (data[hi] - data[lo]) * (idx - lo)

    stats = {
        "Min":  times[0],
        "Q1":   percentile(times, 25),
        "Q2":   percentile(times, 50),
        "Q3":   percentile(times, 75),
        "Max":  times[-1],
        "WCET": wcet,
    }
    return stats



# PARTIE 2 : Définition des tâches

def build_tasks(C1):
    """
    Retourne la liste des tâches sous forme de dicts.
    Chaque tâche : { 'name', 'C' (WCET), 'T' (période = deadline) }
    """
    return [
        {"name": "τ1", "C": C1, "T": 10},
        {"name": "τ2", "C": 3,  "T": 10},
        {"name": "τ3", "C": 2,  "T": 20},
        {"name": "τ4", "C": 2,  "T": 20},
        {"name": "τ5", "C": 2,  "T": 40},
        {"name": "τ6", "C": 2,  "T": 40},
        {"name": "τ7", "C": 3,  "T": 80},
    ]


# PARTIE 3 : Vérification de la schedulabilité


def lcm(a, b):
    return a * b // gcd(a, b)

def hyperperiod(tasks):
    return reduce(lcm, [t["T"] for t in tasks])

def utilization(tasks):
    return sum(t["C"] / t["T"] for t in tasks)

def check_schedulability(tasks):
    """
    Test d'utilisation : U ≤ 1.
    Pour du non-préemptif, on vérifie aussi U ≤ 1 (condition nécessaire).
    """
    U = utilization(tasks)
    print(f"\n{'='*55}")
    print("VERIFICATION OF SCHEDULABILITY")
    
    for t in tasks:
        print(f"  {t['name']} : C={t['C']}, T={t['T']}, U={t['C']/t['T']:.4f}")
    print(f" U = {U:.4f}")
    if U <= 1.0:
        print(f" Schedulable (U={U:.4f} ≤ 1)")
    else:
        print(f"  Non schedulable (U={U:.4f} > 1)")
    return U <= 1.0



# PARTIE 4 : Génération des jobs sur l'hyperpériode


def generate_jobs(tasks, H):
    """
    Génère tous les jobs sur l'hyperpériode H.
    Chaque job : { 'task', 'release', 'deadline', 'C', 'name' }
    """
    jobs = []
    for t in tasks:
        for k in range(H // t["T"]):
            jobs.append({
                "task":     t["name"],
                "release":  k * t["T"],
                "deadline": (k + 1) * t["T"],
                "C":        t["C"],
                "name":     f"{t['name']}_j{k+1}",
            })
    return jobs


# PARTIE 5 : Scheduler non-préemptif (EDF-like)


def schedule_nonpreemptive(jobs, allow_miss_tau5=False):
    
    # Trier par date de release, puis deadline
    pending = sorted(jobs, key=lambda j: (j["release"], j["deadline"]))
    schedule = []    # liste de (start, end, job)
    waiting  = []    # jobs en attente d'exécution

    current_time = 0
    completed    = []
    remaining    = list(pending)

    while remaining or waiting:
        # Ajouter les jobs dont le release ≤ current_time
        newly_released = [j for j in remaining if j["release"] <= current_time]
        for j in newly_released:
            waiting.append(j)
            remaining.remove(j)

        if not waiting:
            # CPU idle : avancer jusqu'au prochain release
            next_release = min(j["release"] for j in remaining)
            current_time = next_release
            continue

        # Choisir le job : EDF non-préemptif
        # Si allow_miss_tau5, τ5 est déprioritisé (grande deadline fictive)
        def key(j):
            if allow_miss_tau5 and j["task"] == "τ5":
                return (1, j["deadline"])   # déprioritisé
            return (0, j["deadline"])

        chosen = min(waiting, key=key)
        waiting.remove(chosen)

        start = current_time
        end   = start + chosen["C"]
        wait  = start - chosen["release"]

        schedule.append({
            "job":      chosen["name"],
            "task":     chosen["task"],
            "start":    start,
            "end":      end,
            "release":  chosen["release"],
            "deadline": chosen["deadline"],
            "wait":     wait,
            "missed":   end > chosen["deadline"],
        })
        current_time = end

    return schedule



# PARTIE 6 : Calcul des Response Times


def compute_response_times(schedule):
    """
    Calcule le response time de chaque job avec la formule de l'énoncé.
    R_ij^n = C_ij^n + max(R_ij^{n-1} - (a_ij^n - a_ij^{n-1}), 0)

    """
    # Grouper par tâche
    by_task = {}
    for entry in schedule:
        by_task.setdefault(entry["task"], []).append(entry)

    response_times = {}
    for task, jobs_list in by_task.items():
        # Trier par ordre d'exécution
        jobs_list.sort(key=lambda j: j["start"])
        prev_R = 0
        prev_a = None
        for j in jobs_list:
            a_n = j["release"]
            C_n = j["end"] - j["start"]  # = WCET du job
            if prev_a is None:
                R_n = C_n
            else:
                R_n = C_n + max(prev_R - (a_n - prev_a), 0)
            j["response_time"] = R_n
            prev_R = R_n
            prev_a = a_n

    return schedule



# PARTIE 7 : Affichage des résultats


def print_schedule(schedule, title="SCHEDULE"):
    print(f"\n{'='*70}")
    print(f"{title}")
    print(f"{'='*70}")
    print(f"{'Job':<12} {'Release':>7} {'Start':>6} {'End':>5} {'Deadline':>9} "
          f"{'Wait':>5} {'RT':>5} {'Miss?':>6}")
    print("-" * 70)

    total_wait    = 0
    total_idle    = 0
    missed_count  = 0
    prev_end      = 0

    for entry in schedule:
        idle = entry["start"] - prev_end
        total_idle += max(idle, 0)
        total_wait += entry["wait"]
        miss_str    = " YES" if entry["missed"] else "NO"
        rt = entry.get("response_time", "-")
        rt_str = f"{rt}" if isinstance(rt, (int, float)) else rt
        if entry["missed"]:
            missed_count += 1
        print(f"{entry['job']:<12} {entry['release']:>7} {entry['start']:>6} "
              f"{entry['end']:>5} {entry['deadline']:>9} {entry['wait']:>5} "
              f"{rt_str:>5} {miss_str:>6}")
        prev_end = entry["end"]

    print("-" * 70)
    print(f"  Total wait time  : {total_wait}")
    print(f"  Total idle  time    : {total_idle}")
    print(f"  Deadlines missed    : {missed_count}")
    if missed_count == 0:
        print("  no deadline missed !")
    else:
        print(f"  {missed_count} deadline missed")

    
    print(f"\n  → Temps d'attente total ({total_wait}) + Idle ({total_idle}) "
          f"= {total_wait + total_idle} (constant pour un hyperperiod donné)")


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

if __name__ == "__main__":

    # ── Étape 1 : WCET de τ1 ──────────────────
    print("Mesure du WCET de τ1 (1000 runs)...")
    stats = measure_wcet(1000)
    print("STATISTIQUES OF EXÉCUTION OF τ1 (en µs)")
    for k, v in stats.items():
        print(f"  {k:5s} : {v:.3f} µs")

  
    C1 = 3  # unités de temps (ex : ms). 
    print(f"\n   WCET used for simulation : C1 = {C1} units")

    # ── Étape 2 : Schedulabilité ───────────────
    tasks = build_tasks(C1)
    schedulable = check_schedulability(tasks)
    if not schedulable:
        print("\nSystem non schedulable. Stopping.")
        exit(1)

    H = hyperperiod(tasks)
    print(f"\n  Hyperpériode H = {H}")
    print(f"  Number total of jobs = {sum(H // t['T'] for t in tasks)}")

    # ── Étape 3 : Schedule normal (toutes deadlines respectées) ──
    jobs = generate_jobs(tasks, H)
    sched = schedule_nonpreemptive(jobs, allow_miss_tau5=False)
    sched = compute_response_times(sched)
    print_schedule(sched, "SCHEDULE NON-PRÉEMPTIF (EDF)")

    # ── Étape 4 : Schedule avec τ5 autorisée à rater ──
    print("SCHEDULE with τ5 authorized to miss its deadline")
    jobs2  = generate_jobs(tasks, H)
    sched2 = schedule_nonpreemptive(jobs2, allow_miss_tau5=True)
    sched2 = compute_response_times(sched2)
    print_schedule(sched2, "SCHEDULE — τ5 can miss")

    # ── Comparaison finale ─────────────────────
    wait1 = sum(e["wait"] for e in sched)
    wait2 = sum(e["wait"] for e in sched2)
    print("COMPARAISON")
    print(f"  Total Wait (schedule normal)    : {wait1}")
    print(f"  Total Wait (τ5 can miss)      : {wait2}")
    delta = wait1 - wait2
    if delta > 0:
        print(f"  Gain in allowing τ5 to miss    : -{delta} units of wait time")
    elif delta < 0:
        print(f"   The normal schedule is better by {-delta} units")
    else:
        print(f"   Same wait time in both cases")