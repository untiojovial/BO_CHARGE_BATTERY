"""Degradation variants of the DFN cell used in phase 3.

okane          OKane2022 as in phase 2 (irreversible plating, solvent-diffusion
               limited SEI).
slowplating    plating kinetic rate constant divided by 10: less plating, the
               damage of one charge is 5-10 times smaller.
steepplating   as slowplating and plating transfer coefficient 0.9 instead of
               0.65: the damage depends much more on the current (about 9x from
               0.5C to 5C at 10 C, against about 2x in okane).
"""

from __future__ import annotations

from fase2 import dfn

VARIANTS = {
    "okane": {},
    "slowplating": {"Lithium plating kinetic rate constant [m.s-1]": 1e-10},
    "steepplating": {"Lithium plating kinetic rate constant [m.s-1]": 1e-10,
                     "Lithium plating transfer coefficient": 0.9},
}


def make_cell(temp_c: float, variant: str = "okane", max_rate: float = dfn.MAX_RATE) -> dfn.Cell:
    cell = dfn.Cell(temp_c, "isothermal", max_rate)
    cell.pv.update(VARIANTS[variant])
    return cell
