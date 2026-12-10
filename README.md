# Farm-to-abattoir transport planning: model, anonymized instances and code

Supplementary material for the paper *A Prescriptive Analytics Framework for Farm-to-Abattoir Transport Planning in Livestock Supply Chains*.

The repository contains the mixed-integer programming model (Pyomo), the model variants used in the scenario analysis, the anonymized weekly instances built from the real operation of a Spanish pork producer, an anonymized copy of the Excel/SolverStudio workbook used by the planners, and the scripts and results of the computational experiments.

> **Confidentiality.** All names of suppliers, carriers, municipalities, abattoirs and people have been replaced by codes (see [Anonymization](#anonymization)). Quantities, tariffs and distances are the real ones. Check with the company before making this repository public.

## Repository structure

```
models/                  Pyomo abstract models (model.py and its variants)
data/instances/          25 anonymized instances in Pyomo .dat format
data/excel/              Anonymized Excel/SolverStudio workbook for week 38
scripts/solve_instance.py  Solve one instance with any Pyomo solver
scripts/run_batch.py     Batch experiments (all instances x model variants x solvers)
results/batch_results.xlsx Results of the experiments (CPLEX and CBC) and summary tables
```

## Requirements

* Python 3.9 or later and Pyomo (`pip install -r requirements.txt`).
* A MIP solver available to Pyomo. The experiments in the paper used **IBM ILOG CPLEX 22.1.1** and **CBC**; the open-source **HiGHS** solver (`appsi_highs`) also solves the instances to optimality in a few seconds.

## Quick start

Solve the base model on week 38 with HiGHS:

```bash
pip install -r requirements.txt
python scripts/solve_instance.py models/model.py data/instances/SheetData_sm38.dat --solver appsi_highs
```

With CPLEX or CBC on the PATH, use `--solver cplex` or `--solver cbc`. The same instance can also be solved with the Pyomo command-line interface:

```bash
pyomo solve --solver=cplex --solver-options="mip_tolerances_mipgap=0 timelimit=30 threads=8" models/model.py data/instances/SheetData_sm38.dat
```

Reference values for `models/model.py` (optimal; the same values are obtained with HiGHS 1.16.1 and with CPLEX 22.1.1):

| Instance | Objective |
|---|---|
| SheetData_sm07_v5.dat | 175839 |
| SheetData_sm38.dat | 175764 |
| SheetData_sm38_v7.dat | 168333 |

## Reproducing the experiments

```bash
python scripts/run_batch.py
```

The script solves every instance with every model variant and solver listed at the top of the file and appends one line per run to `results/batch_output/salida_batch.txt` (objective, bounds, gap, status, time, model size and descriptive statistics of the instance). Pyomo result files are written to the same folder.

Solver settings used in the paper:

| Solver | Options |
|---|---|
| CPLEX 22.1.1 | `mip_tolerances_mipgap=0 timelimit=30 threads=8` |
| CBC (optimal) | `seconds=30 ratioGap=0` |
| CBC (1 % gap) | `seconds=30 ratioGap=0.01` |

## Model variants

`model.py` is the complete model. Each variant removes one or more groups of constraints (the file name says which, in Spanish):

| Suffix | Constraints removed |
|---|---|
| `sin_fijos` | suppliers with a fixed destination abattoir |
| `sin_pref_proveedores` | supplier preferences per day (minimum loads per day, days not allowed) |
| `sin_noche` | night/morning loading restrictions of suppliers |
| `sinTTS` | homogeneity of night and morning loads in the provinces of Teruel, Toledo and Soria |
| `sin_arranques` / `SinArranques` | minimum start-up loads per province at the beginning of the week |
| `sin_municipio` / `SinMunicipio` | grouping of loads of suppliers in the same municipality |

## Instances

`data/instances/` contains 25 instances in Pyomo data format, exported from the Excel workbook with SolverStudio (`smXX` is the week number):

* 15 weekly instances: `sm07_v5`, `sm08`, `sm10_v1`, `sm12_v1`, `sm19`, `sm20`, `sm21`, `sm31`, `sm33`, `sm35`, `sm36`, `Sm37`, `sm37_150` (variant of week 37), `sm38`, `sm39`.
* 10 scenarios built on week 38: `sm38_v1` to `sm38_v10`.

Main sets and parameters:

| Name | Meaning |
|---|---|
| `proveedores`, `numero_proveedores` | supplier offer lines (a supplier may have several lines) |
| `transportistas`, `numero_transportistas` | carriers |
| `mataderos` | abattoirs, coded `T` and `M` |
| `dias` | days of the week, 0 = Sunday ... 6 = Saturday |
| `horas` | loading period: `N` night, `M` morning |
| `tipo` | supply type: 1 general, 2 fatty pigs, 3 entire males |
| `provincias` | province identifiers (names in sheet `Maestro` of the workbook) |
| `costes[p,m]` | cost of one load from supplier line *p* to abattoir *m* (EUR) |
| `cargas[p]` | loads offered by supplier line *p* in the week |
| `cargas_dia[p,d]` | minimum loads of *p* on day *d*; 99 means no loading allowed that day |
| `demandas_tipo_md[k,m_d]` | loads of type *k* required at abattoir *m* on day *d* |
| `cargas_noche[m_d]` | night loads required at abattoir *m* on day *d* |
| `proveedores_fijos[p]` | fixed destination: `T`, `M` or `Cualquiera` (any) |
| `proveedores_agrupacion[p]` | supply type of *p* |
| `noche[p]` | 0 free, 1 night loading only, 2 morning loading only |
| `arranque[p]`, `provincias_arranques[a,m]` | suppliers valid for start-up loads and minimum start-up loads per province and abattoir |
| `long_viaje[p,m]`, `muylargos[p]`, `sum_muylargos` | trip length class (`CORTO`, `LARGO`, `MUY LARGO`) and very-long-trip rules |
| `proveedor_municipio[p]`, `max_cargas_semana[p]` | municipality grouping flag and maximum loading periods per week |
| `transportistas_mataderos[t]`, `max/min_transportistas[t]`, `max/min_transportistas_horas[t,h]` | abattoir served and daily limits of each carrier |
| `fijostp[t]`, `transportistas_provincia1/2[t]`, `proveedores_transportista` | supplier fixed to a carrier, provinces served and allowed supplier-carrier pairs |

## Excel workbook

`data/excel/week38_solverstudio_anonymized.xlsx` is the planning workbook for week 38 with all names replaced by codes. It keeps the formulas, the data sheets (`DemandaMataderos`, `OfertaProveedores`, `Maestro`, `Transporte`), the solution sheets and the Pyomo model embedded with the SolverStudio add-in for Excel. With SolverStudio installed, the model can be run from Excel; without it, the workbook can be opened as a normal spreadsheet.

## Anonymization

* Suppliers, carriers and municipalities are replaced by `Proveedor_NN`, `Transportista_NN` and `Municipio_NN` (the same name always gets the same code).
* The two abattoirs are called `T` and `M` (in the original files the fixed-destination codes had other values).
* Names of people and file authors have been removed.
* Provinces, quantities, tariffs and trip lengths are unchanged.

The anonymized instances give exactly the same optimal values as the original ones, and the anonymized workbook gives the same numerical results (all numeric cells compared after full recalculation).

## How to cite

Please cite the paper when using this material (reference to be added after publication).
