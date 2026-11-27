"""Uncertainty quantification and sensitivity analysis.

Follows the probabilistic approach used by the University of Denver group (SimTK
"Probabilistic Tool"; Myers et al., Ann Biomed Eng 2015, doi:10.1007/s10439-014-1181-7, for uncertainty
propagation through OpenSim IK, ID and muscle-force stages), implemented here in Python:

* parameters with explicit distributions and sources (``Param``)
* Monte Carlo and Latin hypercube sampling; Saltelli design for variance-based indices
* 5-95 % confidence bounds, rank-correlation sensitivity, Sobol first-order and total indices

The advanced mean value (AMV) method of the Denver tool is not implemented; sampling with
a surrogate is the planned route when single evaluations are expensive (FE).
"""
