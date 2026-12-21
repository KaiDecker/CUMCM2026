import unittest

import numpy as np
from scipy.integrate import quad

from common.config import configured_path, load_config
from common.a_tables import on_output_grid
from validation.a_supplement_checks import dimensionless
from validation.a_stopping_and_biot_checks import radial_area_mean
from models.a_drying import Inputs, diffusion_divergence, diffusion_jacobians, moisture_operator, radial_grid, solve


class DryingTests(unittest.TestCase):
    def test_radial_area_mean_is_exact_for_constant_field(self):
        _, _, weights = radial_grid(32)
        self.assertAlmostEqual(radial_area_mean(weights, np.full(33, 0.37)), 0.37)

    def test_output_grid_excludes_fractional_events(self):
        self.assertTrue(on_output_grid(1800, 60))
        self.assertTrue(on_output_grid(206907, 1))
        self.assertFalse(on_output_grid(206907.045121, 1))
        self.assertFalse(on_output_grid(206907.045121, 60))
        self.assertFalse(on_output_grid(0, 60))

    def test_dimensionless_relations(self):
        d = dimensionless(load_config()["drying"])
        self.assertAlmostEqual(d["Fo_T_1800s"]/d["Fo_X0_1800s"], d["Le0"])
        self.assertAlmostEqual(d["alpha_m2_s"], .36/(820*2600), places=15)
        self.assertGreater(d["Bi_T_R"], 1)
        self.assertGreater(d["Bi_X0_R"], 1)

    def test_pchip_nodes_and_interval_bounds(self):
        config=load_config()
        inputs=Inputs.load(configured_path(config,"results"))
        for i in range(len(inputs.environment)-1):
            a,b=inputs.environment[i:i+2]
            np.testing.assert_allclose(inputs.ambient(a[0],interpolation="pchip"),a[1:],atol=1e-12)
            v=np.array(inputs.ambient((a[0]+b[0])/2,interpolation="pchip"))
            self.assertTrue(np.all(v>=np.minimum(a[1:],b[1:])-1e-12))
            self.assertTrue(np.all(v<=np.maximum(a[1:],b[1:])+1e-12))
        np.testing.assert_allclose(inputs.ambient(20000,interpolation="pchip"),inputs.plateau)

    def test_threshold_event_uses_all_radial_nodes(self):
        from unittest.mock import patch
        captured = {}
        class FakeIntegration:
            success=True
            t_events=[np.array([1.0])]
        def fake_integrate(rhs, span, initial, **kwargs):
            event=kwargs["events"]
            m=(len(initial)-1)//2
            initial[m:2*m]=.1
            initial[m+2]=.2
            captured["value"]=event(0,initial)
            return FakeIntegration()
        config=load_config()
        inputs=Inputs.load(configured_path(config,"results"))
        with patch("models.a_drying.solve_ivp",side_effect=fake_integrate):
            solve(4,inputs,config["drying"],intervals=4)
        self.assertAlmostEqual(captured["value"],.05)

    def test_kirchhoff_face_against_quadrature(self):
        _,f,w=radial_grid(1)
        T=np.array([50.,50.])
        X=np.array([.6,.05])
        R=.02
        for p,b,A in ((1,.89,7e-9),(3,.45,2.4e-3*np.exp(-3850/323.15)),
                      (4,.30,4.2e-4*np.exp(-3850/323.15))):
            rate=moisture_operator(T,X,p,R,0,0,f,w)
            face=-rate[0]*R**2*w[0]
            reference=f[1]*A*quad(lambda x: np.exp(-b/x), X[1], X[0], epsabs=1e-13)[0]
            self.assertAlmostEqual(face/reference,1,places=11)

    def test_nonlinear_moisture_jacobian(self):
        s,f,w=radial_grid(12)
        T=30+20*s
        X=2.55-2.50*s
        dT=np.cos(s)
        dX=.01*np.sin(2+s)
        for p in (1,3,4):
            JT,JX=moisture_operator(T,X,p,.02,8e-7,.05,f,w,jac=True)
            eps=1e-5
            plus=moisture_operator(T+eps*dT,X+eps*dX,p,.02,8e-7,.05,f,w)
            minus=moisture_operator(T-eps*dT,X-eps*dX,p,.02,8e-7,.05,f,w)
            np.testing.assert_allclose((plus-minus)/(2*eps),JT@dT+JX@dX,rtol=1e-5,atol=1e-10)
            rate=moisture_operator(T,X,p,.02,8e-7,.05,f,w)
            self.assertAlmostEqual(2*w@rate,-2*8e-7/.02*(X[-1]-.05),places=14)

    def test_weighted_flux_balance(self):
        s,faces,w=radial_grid(12)
        u=2-s**2
        coefficient=1e-9*(1+s)
        rate=diffusion_divergence(u,coefficient,.02,8e-7,.05,faces,w)
        self.assertAlmostEqual(2*w@rate,-2*8e-7/.02*(u[-1]-.05),places=14)

    def test_flux_jacobian_direction(self):
        s,faces,w=radial_grid(8)
        u=28+2*s+s**2
        coefficient=.2+.1*s
        Lu,Lk=diffusion_jacobians(u,coefficient,.02,25,faces,w)
        du=np.cos(s*3)
        dk=.01*np.sin(s*4)
        epsilon=1e-5
        numerical=(diffusion_divergence(u+epsilon*du,coefficient+epsilon*dk,.02,25,50,faces,w)
                   -diffusion_divergence(u-epsilon*du,coefficient-epsilon*dk,.02,25,50,faces,w))/(2*epsilon)
        np.testing.assert_allclose(numerical,Lu@du+Lk@dk,rtol=2e-6,atol=1e-3)

    def test_equilibrium_with_shrinkage(self):
        config=load_config()
        inputs=Inputs.load(configured_path(config,"results"))
        settings={**config["drying"],"initial_temperature_C":40,"initial_moisture_dry_basis":.2}
        sol=solve(4,inputs,settings,intervals=12,end_s=3600,stop_at_target=False,
                  ambient_override=(40,.2))
        np.testing.assert_allclose(sol.integration.y[:13,-1],40,atol=1e-10)
        np.testing.assert_allclose(sol.integration.y[13:26,-1],.2,atol=1e-10)

    def test_effective_boundary_allows_absorption(self):
        config=load_config()
        inputs=Inputs.load(configured_path(config,"results"))
        settings={**config["drying"],"initial_moisture_dry_basis":.2}
        sol=solve(1,inputs,settings,intervals=12,end_s=100,stop_at_target=False,
                  ambient_override=(28,.4))
        self.assertGreater(sol.integration.y[25,-1],.2)
        self.assertLess(sol.integration.y[-1,-1],0)


if __name__=="__main__":
    unittest.main()
