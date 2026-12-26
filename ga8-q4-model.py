from ortools.sat.python import cp_model

INSTANCE = "FG-6FAB2F3CC3"
machines = ["M1","M2","M3","M4","M5","M6"]
tier = {m:i+1 for i,m in enumerate(machines)}  # M1=1 ... M6=6

cost = {
"J1":{"M1":10,"M2":7,"M3":10,"M4":1,"M5":11,"M6":12},
"J2":{"M1":3,"M2":7,"M3":10,"M4":11,"M5":12,"M6":12},
"J3":{"M1":10,"M2":11,"M3":12,"M4":10,"M5":7,"M6":3},
"J4":{"M1":10,"M2":7,"M3":7,"M4":1,"M5":9,"M6":8},
"J5":{"M1":7,"M2":10,"M3":11,"M4":1,"M5":13,"M6":13},
"J6":{"M1":11,"M2":13,"M3":1,"M4":7,"M5":10,"M6":7},
"J7":{"M1":11,"M2":9,"M3":7,"M4":10,"M5":2,"M6":11},
"J8":{"M1":11,"M2":10,"M3":12,"M4":1,"M5":7,"M6":11},
"J9":{"M1":8,"M2":2,"M3":11,"M4":10,"M5":9,"M6":13},
"J10":{"M1":7,"M2":1,"M3":7,"M4":12,"M5":8,"M6":11},
"J11":{"M1":7,"M2":9,"M3":9,"M4":12,"M5":12,"M6":1},
"J12":{"M1":3,"M2":7,"M3":11,"M4":11,"M5":11,"M6":9},
"J13":{"M1":8,"M2":12,"M3":12,"M4":12,"M5":2,"M6":12},
"J14":{"M1":1,"M2":10,"M3":12,"M4":13,"M5":10,"M6":11},
"J15":{"M1":8,"M2":8,"M3":2,"M4":10,"M5":12,"M6":12},
"J16":{"M1":10,"M2":2,"M3":10,"M4":1,"M5":12,"M6":10},
"J17":{"M1":13,"M2":12,"M3":9,"M4":12,"M5":3,"M6":10},
"J18":{"M1":8,"M2":13,"M3":1,"M4":13,"M5":8,"M6":12},
}

# Section B eligibility, with J1 M4 RESTORED per Section G (governing exemption waives Section F bar)
elig = {
"J1":["M4","M5","M6"],
"J2":["M1","M2","M3","M5"],
"J3":["M3","M6"],
"J4":["M2","M3","M4","M6"],
"J5":["M1","M3","M4","M5"],
"J6":["M2","M3","M4","M5"],
"J7":["M1","M2","M3","M5"],
"J8":["M3","M4","M6"],
"J9":["M1","M2","M4","M5"],
"J10":["M2","M4"],
"J11":["M3","M4","M5","M6"],
"J12":["M1","M2","M5"],
"J13":["M5","M6"],
"J14":["M1","M2"],
"J15":["M1","M2","M3","M6"],
"J16":["M2","M4","M5"],
"J17":["M1","M2","M3","M5"],
"J18":["M1","M2","M3","M4"],
}

jobs = ["J%d"%i for i in range(1,19)]
conflicts = [("J2","J9"),("J2","J6"),("J14","J5"),("J3","J7"),("J15","J2")]
precedence = [("J4","J11"),("J4","J17"),("J18","J5"),("J5","J13")]  # first strictly higher priority = lower tier number

m = cp_model.CpModel()
x = {}  # (job,machine)->bool
for j in jobs:
    for mm in machines:
        x[j,mm] = m.NewBoolVar(f"x_{j}_{mm}")
# eligibility: only eligible can be 1; each job exactly one eligible line
for j in jobs:
    for mm in machines:
        if mm not in elig[j]:
            m.Add(x[j,mm]==0)
    m.Add(sum(x[j,mm] for mm in elig[j])==1)
# capacity <=4
for mm in machines:
    m.Add(sum(x[j,mm] for j in jobs)<=4)
# M1 exactly 3
m.Add(sum(x[j,"M1"] for j in jobs)==3)
# tier var per job
t = {}
for j in jobs:
    t[j] = m.NewIntVar(1,6,f"t_{j}")
    m.Add(t[j]==sum(tier[mm]*x[j,mm] for mm in machines))
# conflicts: not same line
for a,b in conflicts:
    for mm in machines:
        m.Add(x[a,mm]+x[b,mm]<=1)
# precedence: tier[a] strictly < tier[b]
for a,b in precedence:
    m.Add(t[a] < t[b])
# objective
total = sum(cost[j][mm]*x[j,mm] for j in jobs for mm in machines)
m.Minimize(total)

solver = cp_model.CpSolver()
solver.parameters.max_time_in_seconds = 30
st = solver.Solve(m)
import json
print("status", solver.StatusName(st))
if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
    assign = {}
    for j in jobs:
        for mm in machines:
            if solver.Value(x[j,mm])==1:
                assign[j]=mm
    obj = int(solver.ObjectiveValue())
    print("objective", obj)
    print("M1 count", sum(1 for j in jobs if assign[j]=="M1"))
    print(json.dumps(assign))
    # verify constraints
    ok=True
    for a,b in conflicts:
        if assign[a]==assign[b]: ok=False; print("CONFLICT VIOL",a,b)
    for a,b in precedence:
        if tier[assign[a]]>=tier[assign[b]]: ok=False; print("PREC VIOL",a,b)
    for j in jobs:
        if assign[j] not in elig[j]: ok=False; print("ELIG VIOL",j)
    from collections import Counter
    c=Counter(assign.values())
    for mm in machines:
        if c[mm]>4: ok=False; print("CAP VIOL",mm,c[mm])
    print("all_ok", ok, "<= target 31:", obj<=31)
    json.dump({"assignment":assign,"objective":obj}, open("result.json","w"))
