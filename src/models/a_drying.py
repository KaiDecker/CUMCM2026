"""Radial finite-volume drying with an affine normalized radial coordinate."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import time

import numpy as np
from scipy.integrate import solve_ivp
from scipy.interpolate import PchipInterpolator
from functools import cached_property
from scipy.special import expi
from scipy.sparse import bmat, coo_matrix, diags, csr_matrix

from common.config import configured_path, load_config
from common.results import write_json


@dataclass
class Inputs:
    environment: np.ndarray
    radii: np.ndarray
    plateau: np.ndarray

    @classmethod
    def load(cls, results: Path) -> "Inputs":
        audit = json.loads((results / "a_data_audit.json").read_text(encoding="utf-8"))
        environment = np.asarray(audit["environment"]["rows"], dtype=float)
        radii = np.asarray(audit["radius"]["rows"], dtype=float)
        radii[:, 1] /= 100.0
        plateau = environment[environment[:, 0] >= 10800, 1:].mean(axis=0)
        return cls(environment, radii, plateau)

    @cached_property
    def environment_pchip(self):
        return PchipInterpolator(self.environment[:, 0], self.environment[:, 1:], axis=0,
                                 extrapolate=False)

    def ambient(self, t: float, extension: str = "last_hour_mean",
                interpolation: str = "linear") -> tuple[float, float]:
        if extension not in ("last_hour_mean", "last_value"):
            raise ValueError(f"Unknown environment extension: {extension}")
        if interpolation not in ("linear", "pchip"):
            raise ValueError(f"Unknown environment interpolation: {interpolation}")
        if t > self.environment[-1, 0]:
            values = self.plateau if extension == "last_hour_mean" else self.environment[-1, 1:]
            return float(values[0]), float(values[1])
        if interpolation == "pchip":
            return tuple(float(v) for v in self.environment_pchip(t))
        return tuple(float(np.interp(t, self.environment[:, 0], self.environment[:, j]))
                     for j in (1, 2))

    def radius(self, t: float) -> float:
        return float(np.interp(t, self.radii[:, 0], self.radii[:, 1]))


def properties(T: np.ndarray, X: np.ndarray, problem: int) -> tuple:
    if np.any(X <= 0) or np.any(T <= -273.15):
        raise ValueError("Integrator left the physical temperature/moisture domain")
    if problem == 1:
        return np.full_like(X, 820 * 2600.0), np.full_like(X, 0.36), 7e-9 * np.exp(-0.89 / X)
    if problem in (2, 3):
        rho_eff = 650 + 128 * X
        cp = 1450 + 2736 * X / (X + 1)
        k = 0.21 + 0.38 * X / (X + 1)
        D = 2.4e-3 * np.exp(-0.45 / X - 3850 / (T + 273.15))
    elif problem == 4:
        rho_eff = 760 + 90 * X
        cp = 1850 + 2150 * X / (X + 1)
        k = 0.12 + 0.20 * X / (X + 1)
        D = 4.2e-4 * np.exp(-0.30 / X - 3850 / (T + 273.15))
    else:
        raise ValueError(problem)
    return rho_eff * cp, k, D


def radial_grid(intervals: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    s = np.linspace(0, 1, intervals + 1)
    faces = np.r_[0, (s[:-1] + s[1:]) / 2, 1]
    weights = np.diff(faces ** 2) / 2
    return s, faces, weights


def diffusion_divergence(u, coefficient, radius, transfer, ambient, faces, weights):
    harmonic = 2 * coefficient[:-1] * coefficient[1:] / (coefficient[:-1] + coefficient[1:])
    flux = np.zeros(len(u) + 1)
    flux[1:-1] = -faces[1:-1] * harmonic * np.diff(u) * (len(u) - 1)
    flux[-1] = radius * transfer * (u[-1] - ambient)
    return -np.diff(flux) / (radius ** 2 * weights)


def diffusion_jacobians(u, coefficient, radius, transfer, faces, weights):
    """Return derivatives of divergence with respect to u and nodal coefficients."""
    m = len(u)
    i = np.arange(m-1)
    scale = faces[1:-1] * (m-1)
    total = coefficient[:-1] + coefficient[1:]
    conductance = scale * 2 * coefficient[:-1] * coefficient[1:] / total
    left = 1 / (radius ** 2 * weights[:-1])
    right = 1 / (radius ** 2 * weights[1:])
    rows = np.r_[i, i, i+1, i+1, m-1]
    cols = np.r_[i, i+1, i, i+1, m-1]
    linear = coo_matrix((np.r_[-conductance*left, conductance*left,
                               conductance*right, -conductance*right,
                               -transfer/(radius*weights[-1])], (rows, cols)), shape=(m,m)).tocsr()
    delta = np.diff(u)
    dflux_left = -scale * 2 * coefficient[1:]**2 / total**2 * delta
    dflux_right = -scale * 2 * coefficient[:-1]**2 / total**2 * delta
    coefficient_jac = coo_matrix((np.r_[-left*dflux_left, -left*dflux_right,
                                        right*dflux_left, right*dflux_right],
                                   (rows[:-1], cols[:-1])), shape=(m,m)).tocsr()
    return linear, coefficient_jac


def moisture_operator(T, X, problem, radius, transfer, ambient, faces, weights, *, jac=False):
    """Kirchhoff face flux resolves the exponential low-moisture resistance."""
    m = len(X)
    b = .89 if problem == 1 else (.45 if problem in (2, 3) else .30)
    A = (np.full(m, 7e-9) if problem == 1 else
         (2.4e-3 if problem in (2, 3) else 4.2e-4)*np.exp(-3850/(T+273.15)))
    dA = np.zeros(m) if problem == 1 else A*3850/(T+273.15)**2
    potential = X*np.exp(-b/X) + b*expi(-b/X)
    delta = np.diff(potential)
    small = abs(np.diff(X)) < 1e-7*np.maximum(X[:-1], X[1:])
    delta[small] = (np.diff(X)*np.exp(-b/((X[:-1]+X[1:])/2)))[small]
    scale = faces[1:-1]*(m-1)
    average = (A[:-1]+A[1:])/2
    flux = np.r_[0, -scale*average*delta, radius*transfer*(X[-1]-ambient)]
    if not jac:
        return -np.diff(flux)/(radius**2*weights)
    i = np.arange(m-1)
    rows, cols = np.r_[i,i,i+1,i+1], np.r_[i,i+1,i,i+1]
    left, right = 1/(radius**2*weights[:-1]), 1/(radius**2*weights[1:])
    def assemble(a, b):
        return coo_matrix((np.r_[-left*a,-left*b,right*a,right*b],(rows,cols)),shape=(m,m)).tocsr()
    XX = assemble(scale*average*np.exp(-b/X[:-1]), -scale*average*np.exp(-b/X[1:]))
    XX += diags(np.r_[np.zeros(m-1), -transfer/(radius*weights[-1])])
    XT = assemble(-scale*delta*dA[:-1]/2, -scale*delta*dA[1:]/2)
    return XT, XX


@dataclass
class DryingSolution:
    problem: int
    grid: np.ndarray
    weights: np.ndarray
    integration: object
    inputs: Inputs
    settings: dict
    runtime_s: float
    shrink: bool

    @property
    def end_s(self):
        return float(self.integration.t[-1])

    @property
    def crossing_s(self):
        events = self.integration.t_events
        return float(events[0][0]) if events is not None and len(events[0]) else None

    def radius(self, t):
        return self.inputs.radius(t) if self.shrink else self.settings["initial_radius_m"]

    def sample(self, times, distances_cm):
        times = np.asarray(times, dtype=float)
        if np.any(times < -1e-8) or np.any(times > self.end_s + 1e-6):
            raise ValueError("Refusing to extrapolate a time outside the computed solution")
        values = self.integration.sol(times)
        m = len(self.grid)
        temperatures, moistures = [], []
        for i, t in enumerate(times):
            physical_grid = self.grid * self.radius(t) * 100
            distances = np.asarray(distances_cm, dtype=float)
            temperatures.append(np.interp(distances, physical_grid, values[:m, i], right=np.nan))
            moistures.append(np.interp(distances, physical_grid, values[m:2*m, i], right=np.nan))
        return np.asarray(temperatures), np.asarray(moistures)

    def diagnostics(self):
        m = len(self.grid)
        y = self.integration.y
        mean_X = 2 * self.weights @ y[m:2*m]
        residual = mean_X + y[-1] - self.settings["initial_moisture_dry_basis"]
        return {
            "problem": self.problem, "radial_intervals": m - 1,
            "computed_until_h": self.end_s / 3600,
            "threshold_crossing_h": self.crossing_s / 3600 if self.crossing_s is not None else None,
            "radius_at_end_cm": self.radius(self.end_s) * 100,
            "center_temperature_end_C": float(y[0, -1]),
            "surface_temperature_end_C": float(y[m-1, -1]),
            "center_moisture_end": float(y[m, -1]),
            "surface_moisture_end": float(y[2*m-1, -1]),
            "max_moisture_end": float(y[m:2*m, -1].max()),
            "min_moisture_over_solver_nodes": float(y[m:2*m].min()),
            "max_moisture_over_solver_nodes": float(y[m:2*m].max()),
            "max_mass_balance_residual_dry_basis": float(np.max(np.abs(residual))),
            "max_outward_moisture_increase": float(np.diff(y[m:2*m], axis=0).max()),
            "max_moisture_minus_center_over_solver_nodes": float((y[m:2*m].max(axis=0)-y[m]).max()),
            "runtime_s": self.runtime_s, "rhs_evaluations": self.integration.nfev,
            "time_nodes": len(self.integration.t), "length_m": self.settings["length_m"],
            "radius_extended_after_72h": bool(self.shrink and self.end_s > self.inputs.radii[-1, 0]),
        }


def solve(problem: int, inputs: Inputs, settings: dict, *, intervals=None, end_s=None,
          stop_at_target=None, shrink=None, ambient_override=None, method="BDF") -> DryingSolution:
    n = intervals or settings["radial_intervals"]
    s, faces, weights = radial_grid(n)
    m = n + 1
    shrink = (problem == 4) if shrink is None else shrink
    if end_s is None:
        end_s = 1800.0 if problem == 1 else settings["maximum_duration_h"] * 3600
    if stop_at_target is None:
        stop_at_target = problem in (3, 4)
    initial = np.r_[np.full(m, settings["initial_temperature_C"]),
                    np.full(m, settings["initial_moisture_dry_basis"]), 0.0]

    def rhs(t, y):
        T, X = y[:m], y[m:2*m]
        capacity, conductivity, diffusion = properties(T, X, problem)
        R = inputs.radius(t) if shrink else settings["initial_radius_m"]
        ambient_T, ambient_X = (ambient_override if ambient_override is not None
                               else inputs.ambient(t, settings["environment_extension"],
                                                   settings.get("environment_interpolation", "linear")))
        dT = diffusion_divergence(T, conductivity, R, settings["heat_transfer_W_m2_K"],
                                  ambient_T, faces, weights) / capacity
        dX = moisture_operator(T, X, problem, R, settings["mass_transfer_m_s"],
                               ambient_X, faces, weights)
        loss_rate = 2 * settings["mass_transfer_m_s"] / R * (X[-1] - ambient_X)
        return np.r_[dT, dX, loss_rate]

    def target(t, y):
        return float(np.max(y[m:2*m]) - settings["target_moisture_dry_basis"])

    target.terminal = True
    target.direction = -1
    def jacobian(t, y):
        T, X = y[:m], y[m:2*m]
        capacity, k, D = properties(T, X, problem)
        R = inputs.radius(t) if shrink else settings["initial_radius_m"]
        ambient_T, _ = (ambient_override if ambient_override is not None
                       else inputs.ambient(t, settings["environment_extension"],
                                           settings.get("environment_interpolation", "linear")))
        LT, KT = diffusion_jacobians(T, k, R, settings["heat_transfer_W_m2_K"], faces, weights)
        if problem == 1:
            dk = np.zeros(m)
            dcapacity = np.zeros(m)
            dDX, dDT = D * 0.89 / X**2, np.zeros(m)
        else:
            a, b, c, d, e, f = ((650,128,1450,2736,0.38,0.45) if problem in (2,3)
                                 else (760,90,1850,2150,0.20,0.30))
            dk = e / (1+X)**2
            dcapacity = b*(c+d*X/(1+X)) + (a+b*X)*d/(1+X)**2
            dDX, dDT = D*f/X**2, D*3850/(T+273.15)**2
        heat = diffusion_divergence(T, k, R, settings["heat_transfer_W_m2_K"],
                                    ambient_T, faces, weights)
        TT = diags(1/capacity) @ LT
        TX = diags(1/capacity) @ KT @ diags(dk) - diags(heat*dcapacity/capacity**2)
        XT, XX = moisture_operator(T, X, problem, R, settings["mass_transfer_m_s"],
                                   0, faces, weights, jac=True)
        loss = csr_matrix(([2*settings["mass_transfer_m_s"]/R], ([0], [m-1])), shape=(1,m))
        return bmat([[TT, TX, csr_matrix((m,1))],
                     [XT, XX, csr_matrix((m,1))],
                     [csr_matrix((1,m)), loss, csr_matrix((1,1))]], format="csc")
    atol = np.r_[np.full(m, settings["absolute_temperature_tolerance"]),
                  np.full(m+1, settings["absolute_moisture_tolerance"])]
    start = time.perf_counter()
    solution = solve_ivp(rhs, (0, end_s), initial, method=method, dense_output=True,
                         rtol=settings["relative_tolerance"], atol=atol,
                         max_step=settings["max_time_step_s"], jac=jacobian,
                         events=target if stop_at_target else None)
    if not solution.success:
        raise RuntimeError(solution.message)
    if stop_at_target and not len(solution.t_events[0]):
        raise RuntimeError(f"Q{problem} has not dried by {end_s/3600:g} h; extend the horizon")
    return DryingSolution(problem, s, weights, solution, inputs, dict(settings),
                          time.perf_counter() - start, shrink)


def write_field_csv(solution: DryingSolution, path: Path, times, *, temperature=True):
    import csv
    distances = np.round(np.arange(0, 2.001, 0.1), 8)
    # Empty cells denote positions outside the shrinking material, never zero moisture.
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["time_s", "radius_cm", "surface_temperature_C", "surface_moisture"]
                        + ([f"T_r{r:.1f}_cm" for r in distances] if temperature else [])
                        + [f"X_r{r:.1f}_cm" for r in distances])
        m = len(solution.grid)
        for start in range(0, len(times), 3600):
            batch = times[start:start+3600]
            T, X = solution.sample(batch, distances)
            surface = solution.integration.sol(batch)
            for i, t in enumerate(batch):
                fields = np.r_[T[i], X[i]] if temperature else X[i]
                writer.writerow([f"{t:.9f}", f"{solution.radius(t)*100:.12g}",
                                 f"{surface[m-1,i]:.12g}", f"{surface[2*m-1,i]:.12g}"]
                                + ["" if not np.isfinite(v) else f"{v:.12g}" for v in fields])


def run_pipeline():
    config = load_config()
    results = configured_path(config, "results")
    inputs = Inputs.load(results)
    settings = config["drying"]
    solutions = {}
    for problem in (1, 3, 4):
        problem_settings = {**settings, **config.get("drying_q1", {})} if problem == 1 else settings
        solutions[problem] = solve(problem, inputs, problem_settings)
        print(f"Q{problem}: {solutions[problem].diagnostics()}", flush=True)
    # Q2 and Q3 use identical equations and initial/boundary data.
    q1, q3, q4 = (solutions[p] for p in (1, 3, 4))
    write_field_csv(q1, results / "a_q1_fields.csv", np.arange(1, 1801))
    write_field_csv(q3, results / "a_q2_fields.csv", np.r_[np.arange(1, q3.end_s), q3.end_s])
    for problem, sol in ((3, q3), (4, q4)):
        times = np.arange(60, sol.end_s, 60)
        times = np.r_[times, sol.end_s]
        write_field_csv(sol, results / f"a_q{problem}_fields.csv", times, temperature=False)
    paper = {}
    for name, sol, times in (
        ("q1", q1, np.array([100, 300, 600, 900, 1200, 1500, 1800])),
        ("q2", q3, np.arange(1800, 10801, 1800)),
        ("q3", q3, np.r_[np.arange(21600, q3.end_s, 21600), q3.end_s]),
        ("q4", q4, np.r_[np.arange(21600, q4.end_s, 21600), q4.end_s]),
    ):
        T, X = sol.sample(times, [0, 0.5, 1, 1.5, 2])
        surface = sol.integration.sol(times)
        m = len(sol.grid)
        paper[name] = [{"time_s": float(t), "radius_cm": sol.radius(t)*100,
                        "temperature_C": [float(v) if np.isfinite(v) else None for v in T[i]],
                        "moisture": [float(v) if np.isfinite(v) else None for v in X[i]],
                        "surface_temperature_C": float(surface[m-1,i]),
                        "surface_moisture": float(surface[2*m-1,i])}
                       for i,t in enumerate(times)]
    write_json(results / "a_paper_tables.json", {"distances_cm": [0, 0.5, 1, 1.5, 2], **paper})
    write_json(results / "a_solution_summary.json", {
        "status": "first numerical solution under documented effective-boundary assumptions",
        "settings": settings, "environment_plateau": inputs.plateau.tolist(),
        "q1_settings": q1.settings,
        "q1": q1.diagnostics(), "q3": q3.diagnostics(), "q4": q4.diagnostics(),
        "q2_export": "entire process at 1 s through the Q3 threshold, plus fractional terminal time",
        "excel_export": "scheduled rows only through last grid point at/before threshold; exact events remain in internal CSV/JSON, paper and a_threshold_times.csv",
        "threshold": "max X=0.15 crossing; strict inequality holds just after this event",
        "length": "0.25 m is initial length metadata; axial uniformity and no end flux remove uniform L(t) from the radial equations; L(t) is not fitted",
        "density": "rho_eff only enters effective volumetric heat capacity; distinct from conserved dry-solid rho_d, including Q1 rho_eff=820",
        "sorption": "chamber ratio supplies X_infinity_eff, an effective external moisture state, not an identified thermodynamic equilibrium moisture",
        "energy_scope": "effective conduction in normalized radial coordinates; latent heat, water-carried enthalpy and deformation work are not explicit",
    })
    return solutions
