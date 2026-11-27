"""Shape modelling for patient-specific geometry.

* ``ssm``   statistical shape models: Procrustes alignment, PCA of corresponded points,
            MAP fitting to sparse or partial clinical data (e.g. bone landmarks or bone surfaces
            from CT) with prediction of unobserved structures (e.g. cartilage) and their
            uncertainty.
* ``morph`` radial-basis-function morphing of a template FE mesh onto a fitted shape.

Denver work using this route: statistical shape-and-alignment model of the knee from MR
images with point correspondence and PCA, used to generate FE models of virtual subjects
(Rao et al., Med Eng Phys 2013, doi:10.1016/j.medengphy.2013.03.021; SimTK ssm_knee,
50 subjects). Their model files can be loaded with ``SSM.from_arrays`` once exported to
mean / modes / variances arrays.
"""
