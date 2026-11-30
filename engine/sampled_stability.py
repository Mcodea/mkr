"""Stabilité EXACTE d'une boucle échantillonnée : procédé LTI K N(s)/D(s) exp(-theta s) (espace d'états, maintien d'ordre zéro EXACT, retard fractionnaire) + régulateur discret PID complet.

Méthode (Åström & Wittenmark, Computer-Controlled Systems, 3e éd., 1997, § 3.3 : échantillonnage avec retard) : pour theta = m h + f (0 <= f < h) et une commande constante par morceau,
  x[k+1] = Phi x[k] + Gamma_a u[k-m-1] + Gamma_b u[k-m],  Phi = exp(A h),  Gamma_a = Int_{h-f}^{h} exp(A r) B dr,  Gamma_b = Int_0^{h-f} exp(A r) B dr.
Le régulateur est le PID discret du moteur (`sampled_loop.controller_response`) : intégrale en Euler avant (u = kp e + I[k], I[k+1] = I[k] + kp h/ti e[k]) ou arrière (I[k] = I[k-1] + kp h/ti e[k]),
dérivée filtrée en Euler arrière (D[k] = tf/(tf+h) D[k-1] + kp td/(tf+h) (e[k] - e[k-1]) ; tf = 0 : kp td/h (e[k] - e[k-1])). La boucle fermée est un système linéaire d'état fini : elle est stable
si et seulement si TOUTES les valeurs propres sont de module < 1 (aucune simulation de durée finie, aucune hypothèse sur la stabilité du procédé en boucle ouverte : les pôles à l'origine sont permis).
Un module de valeur propre dans [1 - EPSILON, 1 + EPSILON] est déclaré NON stable (marginal), jamais stable."""
import math

import numpy as np
from scipy import linalg, signal

VERSION = "1.0.0"
EPSILON = 1e-9
SCHEMES = ("forward_euler_integral", "backward_euler_integral")


def _state_space(numerator, denominator):
    a, b, c, d = signal.tf2ss(np.atleast_1d(np.asarray(numerator, float)), np.asarray(denominator, float))
    if np.any(np.abs(d) > 0):
        raise ValueError("sampled_stability_proper")             # un procédé à transfert direct n'est pas pris en charge
    return np.atleast_2d(a), np.atleast_2d(b), np.atleast_2d(c)


def _gamma(a, b, upper):
    """Int_0^upper exp(A r) B dr par l'exponentielle de la matrice augmentée."""
    n = a.shape[0]
    block = np.zeros((n + 1, n + 1))
    block[:n, :n], block[:n, n:] = a, b
    return linalg.expm(block * upper)[:n, n:]


def closed_loop_matrix(numerator, denominator, delay, h, kp, ti, td=0.0, tf=0.0, scheme="backward_euler_integral"):
    """Matrice d'état de la boucle fermée (régulation, consigne nulle). `ti` = math.inf : pas d'action intégrale."""
    if not (h > 0 and delay >= 0 and math.isfinite(kp) and td >= 0 and tf >= 0 and scheme in SCHEMES and (ti > 0)):
        raise ValueError("sampled_stability_input")
    a, b, c = _state_space(numerator, denominator)
    n = a.shape[0]
    m = int(math.floor(delay / h + 1e-12))
    f = max(delay - m * h, 0.0)
    if f < 1e-12 * h:
        f = 0.0
    phi = linalg.expm(a * h)
    gamma_b = _gamma(a, b, h - f)
    gamma_a = _gamma(a, b, h) - gamma_b if f > 0 else np.zeros_like(gamma_b)
    integral = 0.0 if math.isinf(ti) else kp * h / ti
    has_d = td > 0
    # état : [x (n), i_prev (1), d_prev (1), e_prev (1), u[k-1] ... u[k-m-1]  (m+1 valeurs)]
    size = n + 3 + (m + 1)
    ix, ii, idd, ie, iu = 0, n, n + 1, n + 2, n + 3

    def step(z):
        x, i_prev, d_prev, e_prev = z[ix:ix + n], z[ii], z[idd], z[ie]
        history = z[iu:iu + m + 1]                              # history[j] = u[k-1-j]
        e = -float((c @ x).item())
        if integral == 0.0:                                     # pas d'action intégrale : aucun état d'intégrale (sinon valeur propre parasite égale à 1)
            i_now = i_next = 0.0
        elif scheme == "forward_euler_integral":
            i_now = i_prev                                      # I[k] ; la mise à jour intègre e[k] pour k+1
            i_next = i_prev + integral * e
        else:
            i_now = i_prev + integral * e
            i_next = i_now
        if has_d:
            d_now = (tf / (tf + h)) * d_prev + (kp * td / (tf + h)) * (e - e_prev) if tf > 0 else kp * td * (e - e_prev) / h
        else:
            d_now = 0.0
        u = kp * e + i_now + d_now
        u_delayed = u if m == 0 else history[m - 1]             # u[k-m]
        u_older = history[m] if m + 1 <= len(history) - 0 and m < len(history) else 0.0   # u[k-m-1]
        x_next = phi @ x + gamma_a[:, 0] * u_older + gamma_b[:, 0] * u_delayed
        z_next = np.empty(size)
        z_next[ix:ix + n] = x_next
        z_next[ii], z_next[idd], z_next[ie] = i_next, d_now, e
        z_next[iu] = u
        z_next[iu + 1:iu + m + 1] = history[:m]                 # décalage : u[k-1] -> u[k-2] ...
        return z_next

    matrix = np.empty((size, size))
    basis = np.eye(size)
    for j in range(size):
        matrix[:, j] = step(basis[j])
    return matrix


def spectral_radius(numerator, denominator, delay, h, kp, ti, td=0.0, tf=0.0, scheme="backward_euler_integral"):
    return float(np.max(np.abs(np.linalg.eigvals(closed_loop_matrix(numerator, denominator, delay, h, kp, ti, td, tf, scheme)))))


def analyze(numerator, denominator, delay, h, controller):
    """Stabilité sous les DEUX schémas d'intégrale (le bloc du constructeur est inconnu) : stable seulement si les deux le sont. `controller` : kp, tiSeconds, tdSeconds, filterSeconds."""
    kp, ti = controller["kp"], controller["tiSeconds"]
    td, tf = controller.get("tdSeconds", 0.0) or 0.0, controller.get("filterSeconds", 0.0) or 0.0
    radii = {scheme: spectral_radius(numerator, denominator, delay, h, kp, ti, td, tf, scheme) for scheme in SCHEMES}
    return dict(algorithmVersion=VERSION, stable=all(r < 1.0 - EPSILON for r in radii.values()), spectralRadius=max(radii.values()), radii=radii)


def sensitivity_peak(numerator, denominator, delay, h, controller, scheme, points=6000):
    """Ms de la boucle ÉCHANTILLONNÉE d'un procédé LTI quelconque (y compris intégrateur) : max |1 / (1 + C(z) G(z))| sur le cercle unité, G(z) = C (zI - Phi)^-1 (Gamma_b z^-m + Gamma_a z^-(m+1))
    (même discrétisation exacte que la stabilité ; régulateur de `sampled_loop.controller_response`). Pour un FOPDT il coïncide avec `sampled_loop.peak_sensitivity` (test)."""
    from sampled_loop import controller_response
    a, b, c = _state_space(numerator, denominator)
    n = a.shape[0]
    m = int(math.floor(delay / h + 1e-12))
    f = max(delay - m * h, 0.0)
    if f < 1e-12 * h:
        f = 0.0
    phi = linalg.expm(a * h)
    gamma_b = _gamma(a, b, h - f)[:, 0]
    gamma_a = (_gamma(a, b, h)[:, 0] - gamma_b) if f > 0 else np.zeros(n)
    w = np.linspace(math.pi / h / points, math.pi / h, points)
    z = np.exp(1j * w * h)
    resolvent = np.linalg.solve(z[:, None, None] * np.eye(n)[None, :, :] - phi[None, :, :], np.broadcast_to(np.ones((1, n, 1)), (points, n, 1)))   # (zI - Phi)^-1 · 1
    # (zI - Phi)^-1 (v) pour v = gamma_b z^-m + gamma_a z^-(m+1) : résolution directe point par point (n est petit)
    vector = (gamma_b[None, :] * z[:, None] ** (-m) + gamma_a[None, :] * z[:, None] ** (-(m + 1)))[:, :, None]
    plant = (c[None, :, :] @ np.linalg.solve(z[:, None, None] * np.eye(n)[None, :, :] - phi[None, :, :], vector))[:, 0, 0]
    del resolvent
    td, tf = controller.get("tdSeconds", 0.0) or 0.0, controller.get("filterSeconds", 0.0) or 0.0
    loop = controller_response(controller["kp"], controller["tiSeconds"], td, tf, h, z, scheme) * plant
    return float(np.max(1.0 / np.abs(1.0 + loop)))
