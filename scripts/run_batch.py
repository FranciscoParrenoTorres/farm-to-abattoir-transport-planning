import subprocess
import json
import time
import re
import os

# Run from the repository root:  python scripts/run_batch.py
# Requires Pyomo and the solvers listed in SOLVERS (CPLEX and/or CBC) on the PATH.
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS_DIR = os.path.join(ROOT, "models")
INSTANCES_DIR = os.path.join(ROOT, "data", "instances")
OUTPUT_DIR = os.path.join(ROOT, "results", "batch_output")
os.makedirs(OUTPUT_DIR, exist_ok=True)
# Lista de instancias
instancias_v1 = [
    "SheetData_sm07_v5.dat",
    "SheetData_sm08.dat",
    "SheetData_sm10_v1.dat",
    "SheetData_sm12_v1.dat",
    "SheetData_sm19.dat",
    "SheetData_sm20.dat",
    "SheetData_sm21.dat",
    "SheetData_sm31.dat",
    "SheetData_sm33.dat",
    "SheetData_sm35.dat",
    "SheetData_sm36.dat",
    "SheetData_Sm37.dat",
    "SheetData_sm37_150.dat",
    "SheetData_sm38.dat",
    "SheetData_sm39.dat"
]
instancias = [
    "SheetData_sm07_v5.dat",
    "SheetData_sm38_v1.dat",
    "SheetData_sm38_v2.dat",
    "SheetData_sm38_v3.dat",
    "SheetData_sm10_v1.dat",
    "SheetData_sm38_v4.dat",
    "SheetData_sm38_v5.dat",
    "SheetData_sm38_v6.dat",
    "SheetData_sm12_v1.dat",
    "SheetData_sm38_v7.dat",
    "SheetData_sm38_v8.dat",
    "SheetData_sm38_v9.dat",
    "SheetData_sm31.dat",
    "SheetData_sm38_v10.dat",
    "SheetData_sm38.dat",
    "SheetData_sm39.dat"
]

instancias_temp = [
    "SheetData_sm38_v1.dat",
    "SheetData_sm38_v2.dat",
    "SheetData_sm38_v3.dat",
    "SheetData_sm38_v4.dat",
    "SheetData_sm38_v5.dat",
    "SheetData_sm38_v6.dat",
    "SheetData_sm38_v7.dat",
    "SheetData_sm38_v8.dat",
    "SheetData_sm38_v9.dat",
    "SheetData_sm38_v10.dat"
] 
# Instances solved: the 15 real weeks plus the 10 scenarios built on week 38
instancias = instancias_v1 + instancias_temp
salida_txt = os.path.join(OUTPUT_DIR, "salida_batch.txt")

import re

import re

def extraer_estadisticas(path):
    stats = {
        "numero_proveedores": 0,
        "numero_transportistas": 0,
        "sum_muylargos": 0,
        "noche_0": 0, "noche_1": 0, "noche_2": 0,
        "muylargos": 0,
        "fijos_T": 0, "fijos_M": 0, "fijos_rest": 0,
        "cargas_dia_sum": 0, "cargas_dia_99": 0,
        "demandas_tipo": {1:0,2:0,3:0},
        "demandas_M": 0, "demandas_T": 0,
        "dias_con_carga_tipo": {1:set(),2:set(),3:set()},
        "dias_con_carga_M": set(), "dias_con_carga_T": set(),
        "cargas_fijas_dia": 0, "cargas_fijas_noche": 0,
        "proveedores_dia": 0, "proveedores_noche": 0,

        # Ya lo tenías:
        "cargas_prov45": 0, "cargas_prov47": 0, "cargas_prov48": 0,
        "num_municipio_1": 0,
        "arranques_T": 0, "arranques_M": 0,

        # NUEVO:
        "cargas_totales_todos": 0,
        "cargas_totales_fijos": 0,
    }

    # Flags de bloques
    inside_cargas_dia = inside_demandas = inside_noche = False
    inside_idprov = inside_municipio = inside_prov_arr = False
    inside_cargas_param = False
    inside_fijos = False  # <-- NUEVO: proveedores_fijos

    # Acumuladores
    cargas_por_proveedor = {}   # de cargas_dia (para clasificar día/noche)
    cargas_param = {}           # <-- NUEVO: param cargas := (proveedor -> nº cargas)
    noche_valores = {}          # proveedor -> 0/1/2
    idprov = {}                 # proveedor -> provincia
    municipio = {}              # proveedor -> 0/1
    fijos_tar_ids, fijos_mer_ids = set(), set()  # <-- NUEVO: IDs de fijos

    with open(path, encoding="utf-8") as f:
        for line in f:
            l = line.strip()
            if not l:
                continue

            # --- Detectar inicios/fin de bloques ---
            if l.startswith("param cargas_dia"):
                inside_cargas_dia = True;  inside_demandas = inside_noche = False
                continue
            if inside_cargas_dia and l.startswith(";"):
                inside_cargas_dia = False
                continue

            if l.startswith("param demandas_tipo_md"):
                inside_demandas = True;  inside_cargas_dia = inside_noche = False
                continue
            if inside_demandas and l.startswith(";"):
                inside_demandas = False
                continue

            if l.startswith("param noche"):
                inside_noche = True
                continue
            if inside_noche and l.startswith(";"):
                inside_noche = False
                continue

            # NUEVO: bloque param cargas :=
            if re.match(r"^param\s+cargas\b", l):
                inside_cargas_param = True
                continue
            if inside_cargas_param and l.startswith(";"):
                inside_cargas_param = False
                continue

            # provincias_arranques (3 columnas)
            if l.startswith("param provincias_arranques"):
                inside_prov_arr = True
                continue
            if inside_prov_arr and l.startswith(";"):
                inside_prov_arr = False
                continue

            # provincias de proveedores
            if l.startswith("param proveedores_provincias"):
                inside_idprov = True
                continue
            if inside_idprov and l.startswith(";"):
                inside_idprov = False
                continue

            # proveedor_municipio
            if l.lower().startswith("param proveedor_municipio"):
                inside_municipio = True
                continue
            if inside_municipio and l.startswith(";"):
                inside_municipio = False
                continue

            # NUEVO: proveedores_fijos
            if l.lower().startswith("param proveedores_fijos"):
                inside_fijos = True
                continue
            if inside_fijos and l.startswith(";"):
                inside_fijos = False
                continue

            # --- Parámetros sueltos ---
            if l.startswith("param numero_proveedores"):
                val = l.split()[-1].strip(";")
                if val.isdigit(): stats["numero_proveedores"] = int(val)
                continue
            if l.startswith("param numero_transportistas"):
                val = l.split()[-1].strip(";")
                if val.isdigit(): stats["numero_transportistas"] = int(val)
                continue
            if l.startswith("param sum_muylargos"):
                val = l.split()[-1].strip(";")
                if val.isdigit(): stats["sum_muylargos"] = int(val)
                continue

            # --- Bloque noche ---
            if inside_noche and l and l[0].isdigit():
                prov, val = l.split()[:2]
                if val != ".":
                    prov = int(prov); val = int(val)
                    noche_valores[prov] = val
                continue

            # --- muylargos sueltos ---
            if l.startswith("muylargos") and not l.startswith("param"):
                val = l.split()[-1]
                if val.isdigit() and int(val) == 1:
                    stats["muylargos"] += 1
                continue

            # --- proveedores fijos (del bloque explícito) ---
            if inside_fijos and (l[0].isdigit() or l[0] == "'"):
                m = re.match(r"'?(\d+)'?\s+'?(M|T)'?", l, re.IGNORECASE)
                if m:
                    pid = int(m.group(1)); tag = m.group(2).upper()
                    if tag == "M":
                        fijos_mer_ids.add(pid); stats["fijos_M"] += 1
                    elif tag == "T":
                        fijos_tar_ids.add(pid); stats["fijos_T"] += 1
                continue

            # --- proveedores fijos (heurístico fuera de bloques; lo dejas si quieres) ---
            if not (inside_cargas_dia or inside_demandas or inside_idprov or inside_municipio or inside_prov_arr or inside_cargas_param or inside_fijos):
                # (the fixed-destination codes only appear inside the proveedores_fijos block)
                if re.search(r"[A-Za-z]", l):
                    stats["fijos_rest"] += 1

            # --- Bloque cargas_dia ---
            if inside_cargas_dia and l and (l[0].isdigit() or l[0] == "'"):
                m = re.match(r"(\d+)\s+'?([0-6DLMXJVS])'?\s+(\d+|99|\.)", l)
                if m:
                    prov = int(m.group(1)); val = m.group(3)
                    if val != ".":
                        v = int(val)
                        if v == 99:
                            stats["cargas_dia_99"] += 1
                        else:
                            stats["cargas_dia_sum"] += v
                            cargas_por_proveedor[prov] = cargas_por_proveedor.get(prov, 0) + v
                else:
                    parts = l.split()
                    if len(parts) == 3 and parts[2] != ".":
                        prov = int(parts[0]); v = int(parts[2])
                        if v == 99:
                            stats["cargas_dia_99"] += 1
                        else:
                            stats["cargas_dia_sum"] += v
                            cargas_por_proveedor[prov] = cargas_por_proveedor.get(prov, 0) + v
                continue

            # --- Bloque demandas_tipo_md ---
            if inside_demandas and l and (l[0].isdigit() or l[0] == "'"):
                match = re.match(r"(\d+)\s+'([MT])_([0-6DLMXJVS])'\s+(\d+|\.)", l)
                if match:
                    tipo = int(match.group(1))
                    MT = match.group(2)
                    dia = match.group(3)
                    val = match.group(4)
                    if val != ".":
                        v = int(val)
                        stats["demandas_tipo"][tipo] += v
                        if MT == "M":
                            stats["demandas_M"] += v
                            if v > 0: stats["dias_con_carga_M"].add(dia)
                        else:
                            stats["demandas_T"] += v
                            if v > 0: stats["dias_con_carga_T"].add(dia)
                        if v > 0:
                            stats["dias_con_carga_tipo"][tipo].add(dia)
                continue

            # --- Bloque proveedores_provincias ---
            if inside_idprov and l and (l[0].isdigit() or l[0] == "'"):
                parts = l.replace("'", "").split()
                if len(parts) >= 2 and parts[1] != ".":
                    idprov[int(parts[0])] = int(parts[1])
                continue

            # --- Bloque proveedor_municipio ---
            if inside_municipio and l and (l[0].isdigit() or l[0] == "'"):
                parts = l.replace("'", "").split()
                if len(parts) >= 2 and parts[1] != ".":
                    municipio[int(parts[0])] = int(parts[1])
                continue

            # --- Bloque param cargas :=  (proveedor  num|.) ---
            if inside_cargas_param and l and (l[0].isdigit() or l[0] == "'"):
                parts = l.replace("'", "").split()
                if len(parts) >= 2 and parts[1] != ".":
                    cargas_param[int(parts[0])] = int(parts[1])
                continue

            # --- Bloque provincias_arranques (prov  'M|T'  num|.) ---
            if inside_prov_arr and l and (l[0].isdigit() or l[0] == "'"):
                m = re.match(r"'?(\d+)'?\s+'?([MT])'?\s+(\d+|\.)", l, re.IGNORECASE)
                if m and m.group(3) != ".":
                    sigla = m.group(2).upper(); v = int(m.group(3))
                    if sigla == "M": stats["arranques_M"] += v
                    elif sigla == "T": stats["arranques_T"] += v
                continue

    # Cargas fijas día/noche (desde cargas_dia + noche)
    for prov, val in cargas_por_proveedor.items():
        if prov in noche_valores:
            if noche_valores[prov] == 1:
                stats["cargas_fijas_dia"] += val
            elif noche_valores[prov] == 2:
                stats["cargas_fijas_noche"] += val

    # Cargas por provincia {45,47,48} usando param cargas
    for prov, num_cargas in cargas_param.items():
        provi = idprov.get(prov)
        if   provi == 45: stats["cargas_prov45"] += num_cargas
        elif provi == 47: stats["cargas_prov47"] += num_cargas
        elif provi == 48: stats["cargas_prov48"] += num_cargas

    # Nº proveedores con municipio == 1
    stats["num_municipio_1"] = sum(1 for _, v in municipio.items() if v == 1)

    # NUEVO: cargas totales (todos) y cargas totales (fijos)
    stats["cargas_totales_todos"] = sum(cargas_param.values())
    stats["cargas_totales_fijos"] = sum(
        cargas_param.get(p, 0) for p in (fijos_tar_ids | fijos_mer_ids)
    )
    # --- Sumar oferta (cargas_param) por turno de noche 1 y 2 ---
    stats["noche_0"] = 0
    stats["noche_1"] = 0
    stats["noche_2"] = 0
    stats["proveedores_dia"] = 0
    stats["proveedores_noche"] = 0

    for prov, turno in noche_valores.items():
        cargas = cargas_param.get(prov, 0)
        if turno == 0:
            stats["noche_0"] += cargas
        elif turno == 1:
            stats["noche_1"] += cargas
            stats["proveedores_dia"] += 1
        elif turno == 2:
            stats["noche_2"] += cargas
            stats["proveedores_noche"] += 1
            
    return stats


with open(salida_txt, "a", encoding="utf-8") as out:
    out.write(";".join([
        "Solver","Modelo","Instancia","Lowerbound","Upperbound","Objective","Gap","Status","Usertime",
        "Numconstraints","Numnonzeros","Numvariables",
        "Numproveedores","Numtransportistas","Summuylargos",
        "Noche0","Noche1","Noche2",
        "Cargasfijasdia","Cargasfijasnoche","Proveedoresdia","Proveedoresnoche",
        "Muylargos","FijosT","FijosM","Fijosresto",
        "Cargasdiasuma","Cargasdia99",
        "DemandasTipo1","DemandasTipo2","DemandasTipo3",
        "DemandasM","DemandasT",
        "DiasabiertosTipo1","DiasabiertosTipo2","DiasabiertosTipo3",
        "DiasabiertosM","DiasabiertosT",
        "CargasProv45","CargasProv47","CargasProv48",
        "NumMunicipio1","ArranquesT","ArranquesM",
        "CargasTotalesTodos","CargasTotalesFijos"
    ]) + "\n")

# Solvers and options used in the experiments (CPLEX and CBC, 30 s, optimality gap 0 or 1 %)
SOLVERS = [
    ("cplex", 'mip_tolerances_mipgap=0 timelimit=30 threads=8', "0"),
    ("cbc",   'seconds=30 ratioGap=0', "0"),      # ratioGap=0 -> optimal
    ("cbc",   'seconds=30 ratioGap=0.01', "0_1"), # 1 % gap
]
# Model variants (each one removes one or more groups of constraints from model.py)
models = [
    "model.py",
    "model_sin_fijos.py",
    "model_sin_pref_proveedores.py",
    "model_sin_pref_proveedores_sin_noche.py",
    "model_sin_pref_proveedores_sin_noche_sin_fijos.py",
    "model_sin_pref_proveedores_sin_noche_sin_fijos_sinTTS_sinArranque_SinMunicipio.py",
    "model_sinTTS_SinArranques_SinMunicipio.py",
    "model_sinTTS_SinArranques.py",
    "model_sinTTS.py",
    "model_sin_noche.py",
    "model_sin_arranques.py",
    "model_sin_municipio.py",
]
for solver_name, solver_opts, solver_ratio in SOLVERS:
    # Solo usa todos los modelos si es cplex
    modelos_a_usar = models if solver_name == "cplex" else [models[0]]  # o elige otro modelo base

    for modelo in modelos_a_usar:
        for instancia in instancias:
            # Aquí va el código para resolver la instancia con el modelo y solver dado
            print(f"Resolviendo {instancia} con {modelo} usando {solver_name} (opts: {solver_opts})")


            inicio = time.time()

            try:
                results_json = os.path.join(OUTPUT_DIR, f"results_{solver_name}_{instancia}_{modelo}_{solver_ratio}.json")

                #results_json = f"results_{solver_name}_{instancia}_{modelo}_{solver_ratio}.json"
                # Ejecutar Pyomo con el solver correspondiente
                cmd = [
                    "pyomo", "solve",
                    "--solver", solver_name,
                    "--solver-options", solver_opts,
                    "--json", "--save-results", results_json,
                    os.path.join(MODELS_DIR, modelo), os.path.join(INSTANCES_DIR, instancia),
                    "--stream-solver"
                ]
                subprocess.run(cmd, check=True)

                user_time = time.time() - inicio

                # Leer resultados
                with open(results_json, encoding="utf-8") as f:
                    data = json.load(f)

                problem = data.get("Problem", [{}])[0]
                # En algunos casos Solution puede venir como [meta, valores] o solo un dict
                sol_entries = data.get("Solution", [])
                solution = sol_entries[1] if len(sol_entries) > 1 else (sol_entries[0] if sol_entries else {})

                lower = problem.get("Lower bound", "")
                upper = problem.get("Upper bound", "")
                obj = (
                    solution.get("Objective", {})
                            .get("SolverResult", {})
                            .get("Value", "")
                )
                gap = solution.get("Gap", "")
                status = solution.get("Status", "")
                solver = data.get("Solver", [{}])[0]
                Tiempo = solver.get("Time", "")
                num_constraints = problem.get("Number of constraints", "")
                num_nonzeros = problem.get("Number of nonzeros", "")
                num_variables = problem.get("Number of variables", "")

                # Tus estadísticas del .dat
                stats = extraer_estadisticas(os.path.join(INSTANCES_DIR, instancia))

                # Escribir línea en salida: añadimos el solver como primera columna
                with open(salida_txt, "a", encoding="utf-8") as out:
                    out.write(";".join([
                        solver_name, modelo, instancia, str(lower), str(upper), str(obj), str(gap),
                        str(status), str(round(Tiempo,2)),
                        str(num_constraints), str(num_nonzeros), str(num_variables),
                        str(stats["numero_proveedores"]), str(stats["numero_transportistas"]), str(stats["sum_muylargos"]),
                        str(stats["noche_0"]), str(stats["noche_1"]), str(stats["noche_2"]),
                        str(stats["cargas_fijas_dia"]), str(stats["cargas_fijas_noche"]),
                        str(stats["proveedores_dia"]), str(stats["proveedores_noche"]),
                        str(stats["muylargos"]), str(stats["fijos_T"]), str(stats["fijos_M"]), str(stats["fijos_rest"]),
                        str(stats["cargas_dia_sum"]), str(stats["cargas_dia_99"]),
                        str(stats["demandas_tipo"][1]), str(stats["demandas_tipo"][2]), str(stats["demandas_tipo"][3]),
                        str(stats["demandas_M"]), str(stats["demandas_T"]),
                        str(len(stats["dias_con_carga_tipo"][1])), str(len(stats["dias_con_carga_tipo"][2])), str(len(stats["dias_con_carga_tipo"][3])),
                        str(len(stats["dias_con_carga_M"])), str(len(stats["dias_con_carga_T"])),str(stats["cargas_prov45"]), str(stats["cargas_prov47"]), str(stats["cargas_prov48"]),
                        str(stats["num_municipio_1"]),
                        str(stats["arranques_T"]), str(stats["arranques_M"]),
                        str(stats["cargas_totales_todos"]), str(stats["cargas_totales_fijos"])
                    ]) + "\n")

                print(f"✔ {instancia} con {solver_name} OK. Obj: {obj}")

            except Exception as e:
                with open(salida_txt, "a", encoding="utf-8") as out:
                    out.write(";".join([
                        solver_name, instancia, "ERROR","ERROR","ERROR","ERROR","ERROR","0",
                        "","","", "","","", "","","","", "","","",
                        "","","", "","","", "","","","", "",""
                    ]) + "\n")
                print(f"[ERROR] {instancia} con {solver_name}: {e}")
                continue

