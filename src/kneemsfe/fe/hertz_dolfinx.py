"""Hertz line-contact verification in DOLFINx (H1a, Gate K1).

Quarter of a 2-D elastic disk (plane strain) of radius R, centre (0, R), resting on the
rigid plane y = 0. Symmetry u_x = 0 on x = 0; prescribed u_y = -delta on the horizontal
diameter y = R. Frictionless contact with the rigid plane is enforced with a penalty
term on the arc. The FE contact half-width and peak pressure are compared with the Hertz
solution for the FE contact force (Johnson 1985); this isolates contact, quadrature and
mesh effects before two-body contact (dolfinx-contact) is introduced.

Written against DOLFINx 0.10 (SNES-based NonlinearProblem) with a fallback to the
0.8/0.9 NewtonSolver API. Run in the knee-fe environment.
"""
from __future__ import annotations

import inspect
from dataclasses import asdict, dataclass

import numpy as np

from .hertz import line_contact, line_pressure

TAG_SYM, TAG_TOP, TAG_ARC = 1, 2, 3


@dataclass
class HertzCase:
    R: float = 10.0            # mm
    E: float = 10.0            # MPa
    nu: float = 0.3
    target_a: float = 1.0      # mm, sets the expected load level (a/R = 0.1)
    h_contact: float = 0.02    # mm, element size within the contact refinement zone
    h_far: float = 0.5         # mm
    refine_radius: float = 2.5 # mm, around the initial contact point
    penalty_alpha: float = 100.0   # kappa = alpha * E / h_contact  [MPa/mm]
    n_steps: int = 8
    degree: int = 1


def _mesh(case: HertzCase, comm):
    import gmsh
    try:
        from dolfinx.io import gmsh as gmshio          # DOLFINx >= 0.10
    except ImportError:                                # pragma: no cover
        from dolfinx.io import gmshio                  # DOLFINx 0.8/0.9

    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("quarter_disk")
    if comm.rank == 0:
        occ = gmsh.model.occ
        disk = occ.addDisk(0.0, case.R, 0.0, case.R, case.R)
        box = occ.addRectangle(0.0, 0.0, 0.0, case.R, case.R)
        occ.intersect([(2, disk)], [(2, box)])
        occ.synchronize()
        surf = gmsh.model.getEntities(2)
        gmsh.model.addPhysicalGroup(2, [s[1] for s in surf], 1)
        tags = {TAG_SYM: [], TAG_TOP: [], TAG_ARC: []}
        for dim, tag in gmsh.model.getEntities(1):
            cx, cy, _ = gmsh.model.occ.getCenterOfMass(dim, tag)
            if abs(cx) < 1e-8 * case.R:
                tags[TAG_SYM].append(tag)
            elif abs(cy - case.R) < 1e-8 * case.R:
                tags[TAG_TOP].append(tag)
            else:
                tags[TAG_ARC].append(tag)
        for k, v in tags.items():
            if len(v) != 1:
                raise RuntimeError(f"boundary identification failed for tag {k}: {v}")
            gmsh.model.addPhysicalGroup(1, v, k)
        pt = [t for d, t in gmsh.model.getEntities(0)
              if np.allclose(gmsh.model.getValue(0, t, []), [0.0, 0.0, 0.0], atol=1e-9)]
        f_dist = gmsh.model.mesh.field.add("Distance")
        gmsh.model.mesh.field.setNumbers(f_dist, "PointsList", pt)
        f_thr = gmsh.model.mesh.field.add("Threshold")
        gmsh.model.mesh.field.setNumber(f_thr, "InField", f_dist)
        gmsh.model.mesh.field.setNumber(f_thr, "SizeMin", case.h_contact)
        gmsh.model.mesh.field.setNumber(f_thr, "SizeMax", case.h_far)
        gmsh.model.mesh.field.setNumber(f_thr, "DistMin", case.refine_radius)
        gmsh.model.mesh.field.setNumber(f_thr, "DistMax", 3.0 * case.refine_radius)
        gmsh.model.mesh.field.setAsBackgroundMesh(f_thr)
        for opt in ("Mesh.MeshSizeExtendFromBoundary", "Mesh.MeshSizeFromPoints", "Mesh.MeshSizeFromCurvature"):
            gmsh.option.setNumber(opt, 0)
        gmsh.model.mesh.generate(2)
    res = gmshio.model_to_mesh(gmsh.model, comm, 0, gdim=2)
    gmsh.finalize()
    if hasattr(res, "mesh"):
        return res.mesh, res.facet_tags
    msh, _, ft = res
    return msh, ft


def _solve(F, u, bcs, J, prefix="hertz_"):
    from dolfinx.fem.petsc import NonlinearProblem

    opts = {"snes_type": "newtonls", "snes_linesearch_type": "basic", "snes_rtol": 1e-9,
            "snes_atol": 1e-10, "snes_max_it": 50, "ksp_type": "preonly", "pc_type": "lu"}
    params = inspect.signature(NonlinearProblem.__init__).parameters
    if "petsc_options_prefix" in params:               # DOLFINx 0.10 (PETSc SNES)
        problem = NonlinearProblem(F, u, bcs=bcs, J=J, petsc_options_prefix=prefix, petsc_options=opts)
        problem.solve()
        snes = problem.solver
        reason, its = snes.getConvergedReason(), snes.getIterationNumber()
        u.x.scatter_forward()
        if reason <= 0:
            raise RuntimeError(f"SNES did not converge (reason {reason})")
        return its
    from dolfinx.nls.petsc import NewtonSolver         # pragma: no cover (0.8/0.9)
    problem = NonlinearProblem(F, u, bcs=bcs, J=J)
    solver = NewtonSolver(u.function_space.mesh.comm, problem)
    solver.convergence_criterion = "residual"
    solver.rtol, solver.atol, solver.max_it = 1e-9, 1e-10, 50
    ksp = solver.krylov_solver
    ksp.setType("preonly")
    ksp.getPC().setType("lu")
    its, conv = solver.solve(u)
    if not conv:
        raise RuntimeError("Newton solver did not converge")
    return its


def run(case: HertzCase = HertzCase(), comm=None) -> list[dict]:
    """Load-stepped solve; returns one dict per step with FE and Hertz quantities."""
    import ufl
    from mpi4py import MPI
    from dolfinx import default_scalar_type, fem

    comm = comm or MPI.COMM_WORLD
    msh, ft = _mesh(case, comm)
    fdim = msh.topology.dim - 1
    V = fem.functionspace(msh, ("Lagrange", case.degree, (2,)))
    u = fem.Function(V, name="u")
    v = ufl.TestFunction(V)

    E, nu = case.E, case.nu
    mu = E / (2.0 * (1.0 + nu))
    lmbda = E * nu / ((1.0 + nu) * (1.0 - 2.0 * nu))   # plane strain

    def eps(w):
        return ufl.sym(ufl.grad(w))

    def sigma(w):
        return lmbda * ufl.tr(eps(w)) * ufl.Identity(2) + 2.0 * mu * eps(w)

    x = ufl.SpatialCoordinate(msh)
    kappa = fem.Constant(msh, case.penalty_alpha * E / case.h_contact)
    pen = ufl.max_value(0.0, -(x[1] + u[1]))            # penetration into y < 0
    ds_c = ufl.Measure("ds", domain=msh, subdomain_data=ft, subdomain_id=TAG_ARC,
                       metadata={"quadrature_degree": 2 * case.degree + 2})
    F = ufl.inner(sigma(u), eps(v)) * ufl.dx - kappa * pen * v[1] * ds_c
    J = ufl.derivative(F, u)

    delta = fem.Constant(msh, 0.0)
    bc_sym = fem.dirichletbc(default_scalar_type(0.0), fem.locate_dofs_topological(V.sub(0), fdim, ft.find(TAG_SYM)), V.sub(0))
    bc_top = fem.dirichletbc(delta, fem.locate_dofs_topological(V.sub(1), fdim, ft.find(TAG_TOP)), V.sub(1))
    force_form = fem.form(kappa * pen * ds_c)

    # nodes on the contact arc (block indices of the vector space)
    arc_nodes = fem.locate_dofs_topological(V, fdim, ft.find(TAG_ARC))
    xy = V.tabulate_dof_coordinates()[arc_nodes, :2]

    # approach for the target half-width (plane-strain line contact estimate, used only
    # to size the load steps): delta ~ P(1-nu^2)/(pi E) * (2 ln(4R/a) - 1)
    P_target = np.pi * (E / (1 - nu ** 2)) * case.target_a ** 2 / (4 * case.R)
    d_max = P_target * (1 - nu ** 2) / (np.pi * E) * (2 * np.log(4 * case.R / case.target_a) - 1)

    out = []
    for k in range(1, case.n_steps + 1):
        delta.value = -d_max * k / case.n_steps
        its = _solve(F, u, [bc_sym, bc_top], J)
        P_half = comm.allreduce(fem.assemble_scalar(force_form), op=MPI.SUM)
        P = 2.0 * P_half                                  # full cylinder, per unit length
        uy = u.x.array.reshape(-1, 2)[arc_nodes, 1]
        gap = xy[:, 1] + uy
        p = case.penalty_alpha * E / case.h_contact * np.maximum(0.0, -gap)
        allx = np.concatenate(comm.allgather(xy[:, 0]))
        allg = np.concatenate(comm.allgather(gap))
        allp = np.concatenate(comm.allgather(p))
        order = np.argsort(allx)
        allx, allg, allp = allx[order], allg[order], allp[order]
        incontact = np.flatnonzero(allg < 0)
        if len(incontact) == 0 or P <= 0:
            out.append({"step": k, "delta": float(-delta.value), "P": float(P), "contact": False, "newton_its": its})
            continue
        i = incontact.max()
        if i + 1 < len(allx):                             # zero crossing of the gap
            a_fe = allx[i] + (allx[i + 1] - allx[i]) * (-allg[i]) / (allg[i + 1] - allg[i])
        else:
            a_fe = allx[i]
        ref = line_contact(P, case.R, E, nu)
        inside = allx < 0.95 * ref["a"]
        prof_err = np.sqrt(np.mean((allp[inside] - line_pressure(allx[inside], ref["a"], ref["p0"])) ** 2)) / ref["p0"]
        out.append({
            "step": k, "delta": float(-delta.value), "P": float(P), "contact": True, "newton_its": its,
            "a_fe": float(a_fe), "p0_fe": float(allp.max()), "a_ref": ref["a"], "p0_ref": ref["p0"],
            "a_rel_err": float((a_fe - ref["a"]) / ref["a"]),
            "p0_rel_err": float((allp.max() - ref["p0"]) / ref["p0"]),
            "profile_rms_rel": float(prof_err), "a_over_R": float(a_fe / case.R),
            "max_penetration": float(-allg.min()), "n_cells": int(msh.topology.index_map(2).size_global),
            "case": asdict(case),
        })
    return out
