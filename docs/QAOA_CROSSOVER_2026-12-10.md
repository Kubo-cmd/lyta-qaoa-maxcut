# QAOA crossover — 2026-12-10

Local only. Script `qaoa_crossover.py`, seed 7, 24.78s, exit 0. No IBM job. `advantage_claim` is false.

Instances are seeded simple 3-regular MaxCut graphs. n=4 is K4. They are not an operational LYTA schedule. Statevector stopped at 16 qubits because this Mac was already swapping.

The results JSON is gitignored. Every number quoted below is from that run. Do not treat the JSON as the tracked source.

## What was measured

Quality: exact MaxCut, a tuned simulated-annealing baseline, and QAOA at p=1 and p=2. QAOA expectations are statevector Pauli expectations, not shot counts. Annealing uses three schedules and keeps the best: (400 steps, 8 restarts), (2000, 16), (8000, 8). On every instance the lightest schedule already found the exact cut, in about 0.18–0.21s.

QAOA uses COBYLA. p=1 gets 6 starts and maxiter 40 (it stopped early: 196–227 evaluations). p=2 gets 4 starts and maxiter 40, and hit that cap on every instance (exactly 160 evaluations). The p=2 cuts are the best found under that budget, not a fully optimized landscape.

| n | edges | exact | SA | p=1 E[cut] | p=1 ratio | p=2 E[cut] | p=2 ratio | beats SA |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 4 | 6 | 4 | 4 | 3.6975160932 | 0.924379 | 3.9995852217 | 0.999896 | no |
| 8 | 12 | 10 | 10 | 8.0069211962 | 0.800692 | 8.7840123350 | 0.878401 | no |
| 10 | 15 | 13 | 13 | 10.0783177205 | 0.775255 | 10.8652308359 | 0.835787 | no |
| 12 | 18 | 16 | 16 | 12.3027196284 | 0.768920 | 13.4725024873 | 0.842031 | no |
| 14 | 21 | 18 | 18 | 14.0813711725 | 0.782298 | 15.3163023295 | 0.850906 | no |
| 16 | 24 | 21 | 21 | 16.4561110121 | 0.783624 | 17.8460715564 | 0.849813 | no |

K4 p=1 expected cut 3.6975160932 matches the earlier noiseless figure (3.6975). That is a regression check, not a new hardware result.

On the optimized circuits, MPS at bond 128 matched statevector through n=16. The largest gap was −2.991e-6 at n=14, p=2. That is agreement, not a quality failure.

Timing uses fixed angles (gamma=0.4, beta=0.3), not the optimized angles above. Those cuts are a wall-clock probe only.

| n | method | bond | seconds | E[cut] |
|---|---|---:|---:|---:|
| 8 | statevector | — | 0.0007 | 3.813845 |
| 8 | MPS | 32 | 0.0010 | 3.813845 |
| 8 | MPS | 128 | 0.0012 | 3.813845 |
| 12 | statevector | — | 0.0013 | 5.959680 |
| 12 | MPS | 32 | 0.0038 | 5.959680 |
| 12 | MPS | 128 | 0.0040 | 5.959680 |
| 16 | statevector | — | 0.0077 | 7.986058 |
| 16 | MPS | 32 | 0.0109 | 7.986058 |
| 16 | MPS | 128 | 0.0106 | 7.986058 |
| 20 | MPS | 32 | 0.1146 | 9.950534 |
| 20 | MPS | 64 | 0.2065 | 9.892981 |
| 20 | MPS | 128 | 0.2212 | 9.892981 |
| 24 | MPS | 32 | 0.1208 | 12.099470 |
| 24 | MPS | 64 | 0.3874 | 11.986189 |
| 24 | MPS | 128 | 1.2417 | 11.919359 |
| 32 | MPS | 32 | 0.3004 | 16.912274 |
| 32 | MPS | 64 | 1.6022 | 16.664184 |
| 32 | MPS | 128 | 10.3508 | 16.454116 |

## What this does not say

- No advantage claim. Annealing found the exact cut on every quality instance. The QAOA expected cut never beat it.
- That is a budget result, not a theorem. p=2 hit its iteration cap everywhere. More depth or more iterations might raise the expectation. On K4 it cannot beat annealing: p=2 is already 3.9995852217 of a maximum of 4, and annealing found 4.
- No speed crossover inside the statevector band. At n=8, 12, and 16, statevector was faster than MPS, and the cuts agreed.
- Past 16 qubits, MPS still runs, but the cut is not verified. At n=20, bond 64 and bond 128 agree (9.892981) and bond 32 is high by about 0.058. At n=24 and n=32 the cut keeps falling as the bond opens (n=32: 16.912 → 16.664 → 16.454). A tight bond can inflate the cut. Do not quote those wider numbers as exact optima.
- Not measured: any IBM job, statevector above 16 qubits, an ensemble of graphs, Gurobi or MQLib, p>2, or timing at the optimized angles.

## Still open

IBM hardware and the threshold run still need an explicit go-ahead in this conversation, plus `LYTA_IBM_ALLOW_REAL=1`. A stronger classical solver is not required to reject an advantage claim here, because annealing already hit the exact cut.
