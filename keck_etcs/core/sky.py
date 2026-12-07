"""Sky emission lookup and per-pixel sky rates (design 5.3.8, D14, N6).

The Gemini background ``B(lam; X, PWV)`` is in photons/s/arcsec^2/nm/m^2 as
seen from the ground, so the atmospheric transmission is never applied to it
(N6). The thermal term of the telescope and dome (D60) is in the same units.
"""
import numpy as np

from keck_etcs.core.atmosphere import interp_grid


def sky_background(sky_grid, grid_airmass, grid_pwv, airmass, pwv_mm, sky_scale=1.0, excess=None, thermal=None):
    """Sky background ``sky_scale * [B(lam; X, PWV) + E(lam)] + B_th(lam)`` on the grid's wavelengths.

    ``excess`` (D61, 5.3.8) is the band's additive continuum excess over the
    Gemini model, already on the grid's wavelengths and in the same units;
    None or zero without a measured curve. ``thermal`` (D60) is the thermal
    term (:func:`thermal_background`) on the same grid, outside the
    ``sky_scale`` bracket; None for none.

    Returns:
        tuple: ``(B, warnings)``, B in photons/s/arcsec^2/nm/m^2.
    """
    b, warnings = interp_grid(sky_grid, grid_airmass, grid_pwv, airmass, pwv_mm)
    b = np.clip(b, 0.0, None)
    if excess is not None:
        b = b + np.clip(np.asarray(excess, float), 0.0, None)
    b = sky_scale * b
    if thermal is not None:
        b = b + np.asarray(thermal, float)
    return b, warnings


def planck_photons(wave_A, T_K):
    """Black-body photon radiance ``P_ph(lam, T)`` in Gemini units [photons/s/arcsec^2/nm/m^2].

    ``P_ph = 2 c / lam^4 / (exp(h c / (lam k T)) - 1) * (arcsec^2 in sr) * 1e-9`` (design 9.5, P13).
    """
    h, c, k = 6.62607015e-34, 2.99792458e8, 1.380649e-23
    lam = np.asarray(wave_A, float) * 1e-10
    b = 2 * c / lam ** 4 / np.expm1(h * c / (lam * k * float(T_K)))      # photons/s/m^2/sr/m
    return b * (np.pi / 180 / 3600) ** 2 * 1e-9


def thermal_background(wave_A, eps_eff, T_K):
    """Thermal emission of the telescope and dome, ``B_th = eps_eff * P_ph(lam, T)`` (D60, 5.3.8).

    A grey body referred to above the telescope (``eps_eff`` absorbs the
    mirrors' transmission), in the units of the Gemini background
    [photons/s/arcsec^2/nm/m^2]. Like the sky it is not attenuated by the
    atmosphere (N6); unlike the sky it is outside the ``sky_scale`` bracket.
    """
    return float(eps_eff) * planck_photons(wave_A, T_K)


def sky_rate_per_pixel(B_nm, area_m2, T_sys, slit_width_arcsec, platescale, dlam):
    """Sky electrons per second per (spatial pixel, spectral pixel), b(lam) of 5.3.8.

    ``b = B / 10 [per A] * A_m2 * T_sys * w * p * dlam``.

    Args:
        B_nm (array): Sky (already scaled and LSF-convolved) on the pixel
            grid [photons/s/arcsec^2/nm/m^2].
        area_m2 (float): Effective collecting area [m^2].
        T_sys (array): System throughput on the pixel grid.
        slit_width_arcsec (float): Slit width w [arcsec].
        platescale (float): Spatial plate scale p [arcsec/pix].
        dlam (float or array): Dispersion [A/pix].

    Returns:
        numpy.ndarray: e-/s per spatial pixel per spectral pixel.
    """
    return np.asarray(B_nm, float) / 10.0 * area_m2 * np.asarray(T_sys, float) \
        * slit_width_arcsec * platescale * dlam


def sky_in_aperture(b, n_spat, exptime):
    """Sky electrons per spectral pixel per frame in the aperture, B_ap = b n_spat t."""
    return np.asarray(b, float) * n_spat * exptime
