"""ppa_booster strategies — the knowledge base you can teach.

Edit this file to add new heuristics.  Copy it into a workdir with
  ppa_booster init <wd> --strategies CONFIG/ppa_strategies.py
or reference it at init time; ppa_booster copies it into the workdir so
each exploration is self-contained.

STRATEGY FORMAT

Each strategy is a plain dict:

  {
    "name":        str,       unique key (used in trial records and rules output)
    "description": str,       what it does and why (the WHY matters for learning)
    "stage":       str,       synth | fp | hier | place | feedback
    "trigger":     callable,  f(state) -> bool
    "action":      dict,      parameters to add or change in the run config
    "objective":   str,       timing | power | area
  }

TRIGGER STATE KEYS

  synth:    rtl_arith_bits, rtl_pmux_bits, rtl_reg_bits, rtl_mux_bits,
            rtl_in_bits, rtl_out_bits, map_cells, map_area
  fp:       cell_funcs       list of {name, function, category}
            macro_count      number of hard macros
            block_connectivity  {(blockA, blockB): net_count}
  hier:     block_names, hpwl, overlap_pct
  place:    max_pin_density_tile, max_demand_supply, wirelength_um
  feedback: wns_ns, tns_ns, failing_endpoints, power_mw, area_um2,
            critical_modules  list of {module, tns, cells, dem_own}

ADDING A NEW TRICK

1.  Observe what analysis state tells you a strategy should fire.
2.  Write a trigger lambda that tests that state.
3.  Write an action dict that says what to change.
4.  Add a "description" that says WHY — not just what.
    The description feeds into `ppa_booster rules` and into future prompts.
5.  Record what happened with `ppa_booster teach <wd> --strategy <name> --note "..."`.

ACTION TYPES

  synth_param:      {"type": "synth_param", "flatten_below": [500, 2000, 5000]}
  synth_method:     {"type": "synth_method", "method": "area+pmux+areamap"}
  floorplan_shape:  {"type": "floorplan_shape",
                     "aspect_ratios": [0.8, 1.0, 1.5],
                     "utilizations":  [0.60, 0.70]}
                    Use aspect_ratios: ["same"] to vary only utilization.
  hier_arrangement: {"type": "hier_arrangement", "hint": "share_edge"}
                    Hint values: share_edge, anchor_E, anchor_W, anchor_N, anchor_S
  anchor_placement: {"type": "anchor_placement", "side": "E"}
  placement_flag:   {"type": "placement_flag", "flag": "--pin_spread"}
  block_growth:     {"type": "block_growth", "growth_pct": 10}
  hier_dissolve:    {"type": "hier_dissolve",
                     "command": "plan_place try {workdir} ungroup {parent} {child}"}

WHAT NOT TO PUT HERE

Nothing that names a customer design or a foundry library.  What the thing IS
("a module with >500 one-hot mux bits") is more useful than what it is called,
and it generalises to any design that shares the structure.
"""

# ---------------------------------------------------------------------------
# Helper predicates — use these in trigger lambdas
# ---------------------------------------------------------------------------

def has_macro(func_type):
    """Return a trigger: fires when at least one macro of the given function type is present."""
    def _trigger(state):
        return any(c.get("function") == func_type
                   for c in state.get("cell_funcs", []))
    return _trigger


def any_hot_pair(min_nets):
    """Return a trigger: fires when any two blocks share more than min_nets nets."""
    def _trigger(state):
        return any(v > min_nets
                   for v in state.get("block_connectivity", {}).values())
    return _trigger


def module_on_failing_path(state):
    """True if at least one module is on a failing timing path."""
    return any(m.get("tns", 0.0) < 0.0
               for m in state.get("critical_modules", []))


def thin_wrapper_on_failing_path(state):
    """Thin wrapper: many pins, few cells, on a failing path."""
    for m in state.get("critical_modules", []):
        cells = m.get("cells", 1)
        pins  = m.get("rtl_in_bits", 0) + m.get("rtl_out_bits", 0)
        if m.get("tns", 0.0) < 0.0 and cells < 500 and pins / max(cells, 1) > 0.3:
            return True
    return False


def congested_on_failing_path(state):
    """High demand/supply in a module that is on a failing path."""
    for m in state.get("critical_modules", []):
        if m.get("tns", 0.0) < 0.0 and m.get("dem_own", 0.0) > 0.90:
            return True
    return False


# ---------------------------------------------------------------------------
# Built-in strategies
# ---------------------------------------------------------------------------

STRATEGIES = [

    # --- Synthesis ---------------------------------------------------------

    {
        "name":        "flatten_arithmetic",
        "description": (
            "Arithmetic-heavy modules (adders, multipliers) often synthesise better "
            "when their small sub-modules are absorbed into them: abc cannot optimise "
            "across a module boundary, so a carry chain split across two modules will "
            "not be mapped to a carry-chain cell.  Try three flatten thresholds and "
            "keep the one that gives fewer cells and better estimated timing."
        ),
        "stage":     "synth",
        "trigger":   lambda s: s.get("rtl_arith_bits", 0) > 200,
        "action":    {"type": "synth_param", "flatten_below": [500, 2000, 5000]},
        "objective": "timing",
    },

    {
        "name":        "pmux_reduction",
        "description": (
            "Large one-hot select (pmux) counts indicate priority encoders or "
            "arbiters.  The area+pmux+areamap method adds alumacc and share passes "
            "that reduce them significantly — typically 10-20% fewer cells.  "
            "Measured on a 7-module benchmark: saves cells without hurting timing."
        ),
        "stage":     "synth",
        "trigger":   lambda s: s.get("rtl_pmux_bits", 0) > 500,
        "action":    {"type": "synth_method", "method": "area+pmux+areamap"},
        "objective": "timing",
    },

    {
        "name":        "flatten_register_heavy",
        "description": (
            "Modules that are predominantly registers (pipeline stages, FIFOs) with "
            "little combinational logic are cheaply absorbed: abc has nothing to "
            "optimise across the boundary anyway, and removing the boundary lets "
            "retiming see the full pipeline."
        ),
        "stage":     "synth",
        "trigger":   lambda s: (
            s.get("rtl_reg_bits", 0) > 1000 and
            s.get("rtl_reg_bits", 0) > 3 * s.get("rtl_logic_bits", 1)
        ),
        "action":    {"type": "synth_param", "flatten_below": [500, 1000]},
        "objective": "timing",
    },

    # --- Floorplan ---------------------------------------------------------

    {
        "name":        "square_floorplan_timing",
        "description": (
            "A square (aspect ~1.0) floorplan minimises the worst-case wire length "
            "for logic without a preferred data-flow direction.  Good default for "
            "control-dominated modules.  The utilization axis matters more than "
            "aspect for most designs — start at 0.65-0.75."
        ),
        "stage":     "fp",
        "trigger":   lambda s: not has_macro("MEMORY")(s),
        "action":    {
            "type":          "floorplan_shape",
            "aspect_ratios": [0.8, 1.0, 1.2],
            "utilizations":  [0.65, 0.70, 0.75],
        },
        "objective": "timing",
    },

    {
        "name":        "tall_for_memory_macros",
        "description": (
            "Memory macros are wider than tall.  A taller floorplan (aspect > 1.5) "
            "lets them stack vertically and leaves the standard-cell rows in a "
            "contiguous block beside them, rather than fragmenting the placement "
            "area into two narrow strips above and below."
        ),
        "stage":     "fp",
        "trigger":   has_macro("MEMORY"),
        "action":    {
            "type":          "floorplan_shape",
            "aspect_ratios": [1.5, 2.0, 2.5],
            "utilizations":  [0.60, 0.65],
        },
        "objective": "timing",
    },

    {
        "name":        "wide_for_datapath",
        "description": (
            "Datapath blocks (high arithmetic bit-width, row-structured layout) "
            "tend to have shorter critical paths in a wide, shallow floorplan "
            "(aspect < 0.7) because the data flow is horizontal and the bitslices "
            "can be placed in rows that match the RTL structure."
        ),
        "stage":     "fp",
        "trigger":   lambda s: (
            s.get("rtl_arith_bits", 0) + s.get("rtl_mul_bits", 0) >
            0.5 * s.get("rtl_reg_bits", 1)
        ),
        "action":    {
            "type":          "floorplan_shape",
            "aspect_ratios": [0.4, 0.5, 0.6],
            "utilizations":  [0.65, 0.70],
        },
        "objective": "timing",
    },

    # --- Hierarchical arrangement ------------------------------------------

    {
        "name":        "adjacent_hot_pair",
        "description": (
            "A pair of blocks exchanging more than 200 nets are a 'hot pair': "
            "placing them with a shared edge cuts their average wire length by "
            "roughly 30% compared with a random arrangement.  "
            "Trigger is conservative — 200 nets is enough to dominate wirelength."
        ),
        "stage":     "hier",
        "trigger":   any_hot_pair(200),
        "action":    {"type": "hier_arrangement", "hint": "share_edge"},
        "objective": "timing",
    },

    {
        "name":        "anchor_datapath_east",
        "description": (
            "Datapath tiles placed on the east side of the die consistently "
            "see shorter critical paths in this flow.  Heuristic origin: the "
            "clock tree starts from the top-left and the router's cost function "
            "favours shorter horizontal runs from the clock spine.  Override "
            "with anchor_placement per module if the actual critical path "
            "disagrees."
        ),
        "stage":     "hier",
        "trigger":   lambda s: (
            s.get("rtl_arith_bits", 0) > 100 or s.get("rtl_mul_bits", 0) > 0
        ),
        "action":    {"type": "anchor_placement", "side": "E"},
        "objective": "timing",
    },

    # --- Flat placement ----------------------------------------------------

    {
        "name":        "pin_spread_congested",
        "description": (
            "When the worst placement tile exceeds 80 signal pins, --pin_spread "
            "adds padding to cells in those tiles before Abacus legalises, opening "
            "real gaps the router can use.  It costs about 3-5% wirelength and "
            "cuts the worst tile's pin density by ~15%.  Turn it on only when "
            "congestion is the problem, not legality."
        ),
        "stage":     "place",
        "trigger":   lambda s: s.get("max_pin_density_tile", 0) > 80,
        "action":    {"type": "placement_flag", "flag": "--pin_spread"},
        "objective": "timing",
    },

    {
        "name":        "raise_util_low_congestion",
        "description": (
            "If the initial placement has low demand/supply (<0.70 everywhere) "
            "and poor timing, the cells are too spread out and wire lengths are "
            "longer than necessary.  Raise utilization to 0.75-0.80 to shorten "
            "them.  Do not raise past 0.80 without checking legalization time — "
            "Abacus slows nonlinearly above ~0.82."
        ),
        "stage":     "place",
        "trigger":   lambda s: s.get("max_demand_supply", 1.0) < 0.70,
        "action":    {
            "type":          "floorplan_shape",
            "aspect_ratios": ["same"],
            "utilizations":  [0.75, 0.80],
        },
        "objective": "timing",
    },

    # --- Timing-driven feedback -------------------------------------------

    {
        "name":        "dissolve_thin_wrapper",
        "description": (
            "A child module with many pins relative to its cell count is a "
            "'thin wrapper': its boundary prevents abc from seeing the full "
            "combinational cone that drives its outputs.  Dissolving it into "
            "the parent (plan_place try ungroup) lets abc optimise the cone.  "
            "Safety condition: cells < 500 AND pins_per_cell > 0.3 AND on a "
            "failing path.  Source: synth_trials data on a 235k-cell block — "
            "ungroup of a 180-cell wrapper on the critical path saved 0.4ns."
        ),
        "stage":     "feedback",
        "trigger":   thin_wrapper_on_failing_path,
        "action":    {
            "type":    "hier_dissolve",
            "command": "plan_place try {workdir} ungroup {parent} {child}",
        },
        "objective": "timing",
    },

    {
        "name":        "grow_congested_failing_block",
        "description": (
            "A block with demand/supply > 0.90 on a failing timing path has both "
            "a placement problem and a timing problem that are likely the same "
            "problem: cells are packed too tightly to route the critical nets.  "
            "Growing the block by 10% and re-placing it in isolation (-only) "
            "gives Abacus room to spread the critical cone.  "
            "plan_place explore --target 0.85 is the right lever here."
        ),
        "stage":     "feedback",
        "trigger":   congested_on_failing_path,
        "action":    {
            "type":       "block_growth",
            "growth_pct": 10,
            "command":    "plan_place explore {workdir} --target 0.85",
        },
        "objective": "timing",
    },

    {
        "name":        "power_opt_low_activity",
        "description": (
            "Modules with high register count and low output fan-out are "
            "candidates for power optimisation: clock gating (ICG insertion) "
            "and operand isolation can cut switching activity 20-40%.  "
            "This strategy does not change placement but flags the module "
            "for a power-opt synthesis pass in the next iteration."
        ),
        "stage":     "feedback",
        "trigger":   lambda s: (
            s.get("power_mw", 0.0) > 0.0 and
            any(m.get("function") == "ICG" for m in s.get("cell_funcs", []))
        ),
        "action":    {"type": "synth_method", "method": "power+clockgate"},
        "objective": "power",
    },

]
