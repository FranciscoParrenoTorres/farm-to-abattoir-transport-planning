"""Solve one instance with one model variant using any Pyomo-supported solver.

Usage (from the repository root):
    python scripts/solve_instance.py models/model.py data/instances/SheetData_sm38.dat --solver appsi_highs --timelimit 300

Prints the objective value, the termination condition and the solving time.
"""
import argparse
import importlib.util
import time

from pyomo.environ import SolverFactory, value


def load_abstract_model(path):
    spec = importlib.util.spec_from_file_location("transport_model", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.model


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("model", help="Pyomo model file, e.g. models/model.py")
    parser.add_argument("instance", help="Pyomo .dat instance, e.g. data/instances/SheetData_sm38.dat")
    parser.add_argument("--solver", default="appsi_highs",
                        help="Pyomo solver name: cplex, cbc, gurobi, appsi_highs, glpk... (default: appsi_highs)")
    parser.add_argument("--timelimit", type=float, default=300, help="Time limit in seconds (default: 300)")
    args = parser.parse_args()

    abstract = load_abstract_model(args.model)
    instance = abstract.create_instance(args.instance)

    opt = SolverFactory(args.solver)
    if args.solver.startswith("appsi_"):
        opt.config.time_limit = args.timelimit
        opt.config.mip_gap = 0.0
    elif args.solver == "cplex":
        opt.options["timelimit"] = args.timelimit
        opt.options["mip_tolerances_mipgap"] = 0
    elif args.solver == "cbc":
        opt.options["seconds"] = args.timelimit
        opt.options["ratioGap"] = 0
    elif args.solver == "gurobi":
        opt.options["TimeLimit"] = args.timelimit
        opt.options["MIPGap"] = 0

    start = time.time()
    results = opt.solve(instance, load_solutions=True)
    elapsed = time.time() - start

    print(f"instance:    {args.instance}")
    print(f"model:       {args.model}")
    print(f"solver:      {args.solver}")
    print(f"termination: {results.solver.termination_condition}")
    print(f"objective:   {value(instance.SolverResult):.2f}")
    print(f"time (s):    {elapsed:.2f}")


if __name__ == "__main__":
    main()
