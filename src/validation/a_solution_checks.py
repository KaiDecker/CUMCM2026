"""Independent references, convergence and controlled comparisons for A drying."""

import csv
import json
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp, trapezoid
from scipy.optimize import brentq
from scipy.special import j0, j1
from scipy.sparse import lil_matrix

from common.config import configured_path, load_config
from common.results import write_json
from models.a_drying import Inputs, solve


def cylinder_heat_reference(r_normalized, times, *, radius=0.02, h=25, k=0.36,
                            rho=820, cp=2600, initial=28, ambient=50):
    biot = h * radius / k
    def characteristic(x):
        return x*j1(x) - biot*j0(x)
    roots = []
    scan = np.linspace(1e-8, 220, 4401)
    for a,b in zip(scan,scan[1:]):
        if characteristic(a)*characteristic(b) < 0:
            roots.append(brentq(characteristic, a, b, xtol=1e-13))
    eigenvalues = np.asarray(roots)
    amplitudes = 2*j1(eigenvalues)/(eigenvalues*(j0(eigenvalues)**2+j1(eigenvalues)**2))
    spatial = j0(np.outer(eigenvalues, r_normalized))
    temporal = np.exp(-np.outer(times, eigenvalues**2)*k/(rho*cp*radius**2))
    return ambient + (initial-ambient)*(temporal*amplitudes)@spatial


def independent_q1_difference(inputs, settings, n=160):
    """Expanded differential operator plus Robin ghost nodes; no FV operator reused."""
    m=n+1
    R=0.02
    dr=R/n
    r=np.linspace(0,R,m)
    def rhs(t,y):
        T,X=y[:m],y[m:]
        Ta,Xa=inputs.ambient(t)
        D=7e-9*np.exp(-0.89/X)
        dT=np.empty(m)
        dX=np.empty(m)
        dT[1:-1]=0.36/(820*2600)*((T[2:]-2*T[1:-1]+T[:-2])/dr**2
                                                 +(T[2:]-T[:-2])/(2*dr*r[1:-1]))
        gradient=(X[2:]-X[:-2])/(2*dr)
        dX[1:-1]=D[1:-1]*((X[2:]-2*X[1:-1]+X[:-2])/dr**2+gradient/r[1:-1])
        dX[1:-1]+=(D[2:]-D[:-2])/(2*dr)*gradient
        dT[0]=4*0.36/(820*2600)*(T[1]-T[0])/dr**2
        dX[0]=4*D[0]*(X[1]-X[0])/dr**2
        gradient_T=-25/0.36*(T[-1]-Ta)
        gradient_X=-8e-7/D[-1]*(X[-1]-Xa)
        dT[-1]=0.36/(820*2600)*(2*(T[-2]-T[-1])/dr**2+2*gradient_T/dr+gradient_T/R)
        dX[-1]=D[-1]*(2*(X[-2]-X[-1])/dr**2+2*gradient_X/dr+gradient_X/R)
        dX[-1]+=(3*D[-1]-4*D[-2]+D[-3])/(2*dr)*gradient_X
        return np.r_[dT,dX]
    sparsity=lil_matrix((2*m,2*m),dtype=int)
    for offset in (0,m):
        for i in range(m):
            sparsity[offset+i,offset+max(0,i-2):offset+min(m,i+2)]=1
    result=solve_ivp(rhs,(0,1800),np.r_[np.full(m,28.0),np.full(m,2.55)],
                     method="Radau",rtol=1e-8,atol=1e-10,max_step=30,
                     jac_sparsity=sparsity.tocsr(),dense_output=True)
    if not result.success:
        raise RuntimeError(result.message)
    return r, result


def run_checks():
    config=load_config()
    results=configured_path(config,"results")
    settings=config["drying"]
    inputs=Inputs.load(results)
    grid_sizes=[80,160,320]
    grid_runs={}
    convergence=[]
    for n in grid_sizes:
        for p in (1,3,4):
            sol=solve(p,inputs,settings,intervals=n)
            grid_runs[n,p]=sol
            convergence.append(sol.diagnostics())
            print(f"validation grid={n}, Q{p}: {sol.end_s/3600:.9f} h",flush=True)
    finest={p:grid_runs[320,p] for p in (1,3,4)}
    differences=[]
    for coarse,fine in ((80,160),(160,320)):
        for p in (1,3,4):
            a,b=grid_runs[coarse,p],grid_runs[fine,p]
            times=([100,300,600,900,1200,1500,1800] if p==1
                   else [1800,3600,7200,10800,21600,43200,86400,129600])
            common_end=min(a.end_s,b.end_s)
            times=np.array([t for t in times if t<common_end])
            Ta,Xa=a.sample(times,[0,0.5,1,1.5,2])
            Tb,Xb=b.sample(times,[0,0.5,1,1.5,2])
            differences.append({"problem":p,"coarse":coarse,"fine":fine,
                                "completion_time_difference_h":abs(a.end_s-b.end_s)/3600,
                                "max_temperature_difference_C":float(np.nanmax(abs(Ta-Tb))),
                                "max_moisture_difference":float(np.nanmax(abs(Xa-Xb)))})
    tight_settings={**settings,"relative_tolerance":1e-9,"absolute_temperature_tolerance":1e-9,
                    "absolute_moisture_tolerance":1e-11,"max_time_step_s":30.0}
    time_checks=[]
    for p in (1,3,4):
        tight=solve(p,inputs,tight_settings,intervals=160)
        regular=grid_runs[160,p]
        t=min(tight.end_s,regular.end_s)
        T0,X0=regular.sample([t],[0,0.5,1])
        T1,X1=tight.sample([t],[0,0.5,1])
        time_checks.append({"problem":p,"completion_time_difference_h":abs(tight.end_s-regular.end_s)/3600,
                            "final_temperature_difference_C":float(abs(T0-T1).max()),
                            "final_moisture_difference":float(abs(X0-X1).max())})
    constant=solve(1,inputs,tight_settings,intervals=160,ambient_override=(50.0,0.05))
    analytic_times=np.array([100,300,600,900,1800])
    numeric_T=constant.integration.sol(analytic_times)[:161].T
    exact=cylinder_heat_reference(constant.grid,analytic_times)
    analytic_error=float(abs(numeric_T-exact).max())
    r_fd,fd=independent_q1_difference(inputs,settings)
    times=np.array([100,300,600,900,1200,1500,1800])
    q1=grid_runs[160,1]
    yfd=fd.sol(times)
    yfv=q1.integration.sol(times)
    fd_errors={"max_temperature_error_C":float(abs(yfd[:161]-yfv[:161]).max()),
               "max_moisture_error":float(abs(yfd[161:]-yfv[161:322]).max()),
               "method":"independent expanded finite differences, Robin ghosts, Radau; N=160"}

    sensitivity=[]
    for p in (3,4):
        base=grid_runs[160,p].end_s/3600
        for parameter,factor in (("mass_transfer_m_s",0.9),("mass_transfer_m_s",1.1)):
            sol=solve(p,inputs,{**settings,parameter:settings[parameter]*factor},intervals=160)
            sensitivity.append({"problem":p,"case":f"{parameter} times {factor}",
                                "completion_h":sol.end_s/3600,"change_percent":100*(sol.end_s/3600/base-1)})
        sol=solve(p,inputs,{**settings,"environment_extension":"last_value"},intervals=160)
        sensitivity.append({"problem":p,"case":"after 4h retain last observed temperature and ratio",
                            "completion_h":sol.end_s/3600,"change_percent":100*(sol.end_s/3600/base-1)})
    q4_fixed=solve(4,inputs,settings,intervals=160,shrink=False)
    sensitivity.append({"problem":4,"case":"Q4 properties, fixed radius (isolate shrinkage)",
                        "completion_h":q4_fixed.end_s/3600,
                        "change_percent":100*(q4_fixed.end_s/grid_runs[160,4].end_s-1)})
    # Reintegrate exported flux without using the solver's cumulative state.
    balances=[]
    for p in (3,4):
        sol=grid_runs[160,p]
        times=np.r_[np.arange(0,sol.end_s,10.0),sol.end_s]
        state=sol.integration.sol(times)
        mean=2*sol.weights@state[len(sol.grid):2*len(sol.grid)]
        boundary=state[2*len(sol.grid)-1]
        ambient=np.array([inputs.ambient(t,settings["environment_extension"])[1] for t in times])
        radius=np.array([sol.radius(t) for t in times])
        flux=2*settings["mass_transfer_m_s"]/radius*(boundary-ambient)
        residual=float(mean[-1]-mean[0]+trapezoid(flux,times))
        balances.append({"problem":p,"independent_10s_flux_integral_residual":residual,
                         "relative_to_removed_water":abs(residual)/float(mean[0]-mean[-1]),
                         "minimum_outward_loss_rate":float(flux.min())})
    spatial_pass = all(x["completion_time_difference_h"] < 0.02
                       and x["max_moisture_difference"] < 0.001
                       and x["max_temperature_difference_C"] < 0.002
                       for x in differences if x["fine"] == 320)
    passed=(spatial_pass and analytic_error<0.002 and fd_errors["max_temperature_error_C"]<0.002
            and fd_errors["max_moisture_error"]<0.002
            and all(x["relative_to_removed_water"]<1e-4 for x in balances)
            and all(x["max_mass_balance_residual_dry_basis"]<1e-9 for x in convergence)
            and all(x["min_moisture_over_solver_nodes"]>0 for x in convergence)
            and all(x["max_moisture_over_solver_nodes"]<2.550001 for x in convergence)
            and all(x["completion_time_difference_h"]<0.001 for x in time_checks))
    record={"passed":bool(passed),"spatial_pass":spatial_pass,
            "scope":"numerical verification under the selected model, not physical calibration",
            "grid_runs":convergence,"grid_differences":differences,"time_tolerance_checks":time_checks,
            "constant_coefficient_heat_reference_max_error_C":analytic_error,
            "independent_q1_spatial_solver":fd_errors,"independent_water_balance":balances,
            "sensitivity":sensitivity,
            "length":"axially uniform radial model; uniform axial length changes cancel; unknown L(t) not fitted"}
    write_json(results/"a_validation.json",record)
    print(json.dumps(record,ensure_ascii=False,indent=2),flush=True)
    if not passed:
        raise RuntimeError("A numerical acceptance failed; inspect a_validation.json")


if __name__=="__main__":
    run_checks()
