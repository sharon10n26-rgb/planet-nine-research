"""Persistent numerical tests use deterministic inputs, never a calibration p-value."""
from pathlib import Path
import os
from zipfile import ZipFile

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal

from calibrate import infer, summarize
from independent_survey import hits, kepler_bisection, orbits, select
from g2_g3 import shared_trial
from shared import FROZEN


def geometry(nu, longitude):
    a=np.full(len(nu),250.)
    e=np.full(len(nu),.8)
    radius=a*(1-e*e)/(1+e*np.cos(nu))
    return a,e,radius,longitude,nu,(longitude-nu)%(2*np.pi)


def test_cartesian_sign_wrap_probability_and_mirrors():
    nu=np.array([-.9,.9,-.4,.4,1.1,-1.1])
    lon=np.array([.02,6.27,.03,6.26,2.,2.])
    phi,p,y,d,err,_=infer(*geometry(nu,lon))
    pos=np.exp(np.cos(lon+abs(nu)))
    neg=np.exp(np.cos(lon-abs(nu)))
    assert_array_equal(y,[1,0,1,0,0,1])
    assert_allclose(phi,abs(nu),rtol=0,atol=3e-15)
    assert_allclose(p,pos/(pos+neg),rtol=0,atol=4e-15)
    assert_allclose(d[:,0],-2*np.sin(lon)*np.sin(phi),atol=4e-15,rtol=0)
    assert max(err)<4e-15


def test_calibration_identity_with_exact_binary_frequencies():
    p=np.tile(np.r_[np.repeat(.25,4),np.repeat(.75,4)],20)
    y=np.tile([1,0,0,0,0,1,1,1],20)
    group=np.repeat(np.arange(20),8)
    # Permuting labels across groups below gives nonzero clustered variance.
    y[0],y[9]=y[9],y[0]
    y[4],y[21]=y[21],y[4]
    result=summarize(p,y,np.column_stack((p,1-p)),group)
    assert_allclose(result["coefficients"],[0,1],rtol=0,atol=2e-13)
    assert_allclose(result["score_total"],0,rtol=0,atol=1e-14)


def test_independent_kepler_geometry():
    a=np.full(5,250.)
    q=np.full(5,50.)
    mean=np.array([0.,.00001,.7,np.pi,2*np.pi-.01])
    e=1.-q/a
    E=kepler_bisection(mean,e)
    assert_allclose(E-e*np.sin(E),mean,atol=3e-14,rtol=0)
    result=orbits(a,q,mean,np.array([.2,0.,6.27,.1,2.]))
    assert_allclose(result.r,a*(1-e*np.cos(E)),atol=2e-13,rtol=0)
    assert_allclose(np.exp(1j*result.lam),np.exp(1j*(result.varpi+result.nu)),
                    atol=2e-15,rtol=0)


def test_independent_window_union_and_selection():
    lon=np.deg2rad([0.,2.,355.,12.,13.01,45.,0.])
    radius=np.array([50.,50.,50.,50.,50.,50.,100.])
    centers=np.deg2rad([357.,3.])
    mask=hits(lon,radius,centers)
    assert_array_equal(mask,[1,1,1,1,0,0,0])
    idx=select(mask,3,np.random.default_rng(55))
    assert len(set(idx))==3 and np.all(mask[idx])
    assert len(select(mask,5,np.random.default_rng(55)))==0


def test_common_input_comparison_uses_production_entry_points():
    record=shared_trial(0)
    assert record["max_differences"]["radius_au"]<2e-10
    assert record["max_differences"]["nu_rad"]<2e-11


def test_frozen_inputs_match_checkpoint_archive():
    fallback=FROZEN.parent.parent/"output/PHYS1002_Checkpoint_3.zip"
    archive=Path(os.environ.get("PLANET_NINE_FROZEN_ZIP",fallback))
    with ZipFile(archive) as z:
        for n in ("survey_2d.py","fit_2d.py","planet_nine_2d.py",
                  "results/smoke/generation.jsonl","results/smoke/fits.jsonl","results/smoke/survey_samples.npz"):
            assert (FROZEN/n).read_bytes()==z.read(n)
