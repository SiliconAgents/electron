ELECTRON = $(abspath ..)
include $(ELECTRON)/INSTALL/sparksta.mk

# pysparkpp is pysparkplusbuild plus qrouter.  Build it with
#   cd $(ELECTRON)/INSTALL/podman && make sparkpp
PPSIF    ?= $(if $(PROJ_DATA_DIR),$(PROJ_DATA_DIR)/pysparkpp.sif,$(ELECTRON)/INSTALL/podman/pysparkpp.sif)

clean:
	rm -rf placement.*
	rm -rf *.def ;
	rm -rf *.log* electron.cmd* ;
	rm -rf all.lef
	rm -rf route.tcl
	rm -rf workarea

# Flat place and route on Nangate45, using only what is in this repository.
#
# Start the container first -- "make app" -- then "make nangate_flat" at its
# prompt.  Nothing here launches apptainer, so this behaves the same whether
# you want the GUI or not.
#
# The egrep is required, not tidying.  rtls/vedic/vedic.vg is raw yosys output
# with 103 (* src = ... *) attributes, and read_verilog cannot parse them: it
# reports "something is wrong with the verilog file" and elaborates nothing.
#
# PATH is prepended because the container shell sources the host ~/.bashrc,
# which puts a miniconda ahead of /usr/bin.  Only python3 is shadowed, and
# that miniconda has no scipy, so place_flat_design dies with "No module named
# scipy" in an image that has scipy 1.15.3.
#
# Results land in TESTS/workarea/:
#   vedic_16x16.placed.def   after the flat placer
#   vedic_16x16.legal.def    after legalisation
#   vedic_16x16.routed.def   after routing, read back into the database
#   route/route.log          qrouter's own log
#   route/failed.nets        the nets it could not finish
nangate_flat:
	mkdir -p workarea
	egrep -v "\(\*" rtls/vedic/vedic.vg > workarea/vedic_filter.vg
	cd workarea ; PATH=/usr/bin:$$PATH $(ELECTRON)/electron --nogui --cleanlog --nolog -f ../nangate_flat.tcl

# Same run with the GUI up.  Needs DISPLAY.  The script ends in "exit";
# comment that line out if you want the GUI to stay open at the end.
nangate_flat-gui:
	mkdir -p workarea
	egrep -v "\(\*" rtls/vedic/vedic.vg > workarea/vedic_filter.vg
	cd workarea ; PATH=/usr/bin:$$PATH $(ELECTRON)/electron --cleanlog --nolog -f ../nangate_flat.tcl

# Stop after legalisation, for looking at placement without waiting on the
# router.
nangate_flat-place:
	mkdir -p workarea
	egrep -v "\(\*" rtls/vedic/vedic.vg > workarea/vedic_filter.vg
	cd workarea ; sed '/^qroute/,$$d' ../nangate_flat.tcl > place_only.tcl ; echo exit >> place_only.tcl
	cd workarea ; PATH=/usr/bin:$$PATH $(ELECTRON)/electron --nogui --cleanlog --nolog -f place_only.tcl

# Hierarchical placement of the same design: edit_module, hier_place,
# commit_module, hier2flat.  Needs electron_hier, not electron -- the pseudo
# model and these commands live in the hier tool.
#
# hier_place runs with -batch, so no window opens and nothing waits for a
# click.  It still needs PyQt5, which the container has; it does not need a
# display.
nangate_hier:
	mkdir -p workarea
	egrep -v "\(\*" rtls/vedic/vedic.vg > workarea/vedic_filter.vg
	cd workarea ; PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../nangate_hier.tcl

# The same design placed all the way down instead of one level deep:
# hier_place_all walks the eleven modules of the tree, placing and committing
# each one, then flattens and legalises.  This is the target that produces a
# fully placed DEF from the hierarchical flow; nangate_hier stops after the
# top's seven blocks.
nangate_recurse:
	mkdir -p workarea
	egrep -v "\(\*" rtls/vedic/vedic.vg > workarea/vedic_filter.vg
	cd workarea ; PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../nangate_recurse.tcl

# nangate_recurse with the analytic cell pass (3RDBIN/hier_place_qp), the flops
# placed with the logic, and identical sibling blocks laid out on a grid.  Fails
# unless the new placer ran for all eleven modules, they were all placed, and
# legalize_flat got through.  ELECTRON_HOME is set because the container image
# bakes in the main checkout's, and -cells_placer qp resolves the placer from
# it: a branch would otherwise be tested against master's 3RDBIN.
QP_EXPECT = grep -q "$(1)" workarea/recurse_qp.log || { echo "nangate_recurse_qp: expected \"$(1)\" in workarea/recurse_qp.log"; exit 1; }
nangate_recurse_qp:
	mkdir -p workarea
	egrep -v "\(\*" rtls/vedic/vedic.vg > workarea/vedic_filter.vg
	cd workarea ; PATH=/usr/bin:$$PATH ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../nangate_recurse_qp.tcl > recurse_qp.log 2>&1
	test `grep -c "^hier_place_qp: \(wrote\|no movable\)" workarea/recurse_qp.log` -eq 11 || { echo "nangate_recurse_qp: hier_place_qp did not run for all 11 modules"; exit 1; }
	$(call QP_EXPECT,HR_PL_ALL : 016 : 11 module(s) placed)
	$(call QP_EXPECT,INFO-ALG-LEGAL : 018 : legalized)
	@echo "nangate_recurse_qp: all expected results"

# The top of a placed hierarchy placed again, alone, from a floorplan spec with
# --keep_shapes -- the step a fast floorplan loop repeats in one session.  Fails
# unless every child moved as one rigid piece (its internal placement survived
# the top's commit and hier2flat), no two children overlap, every kept shape fit
# the spec, and the result legalizes.
KS_EXPECT = grep -q "$(1)" workarea/keep_shapes.log || { echo "nangate_keep_shapes: expected \"$(1)\" in workarea/keep_shapes.log"; exit 1; }
nangate_keep_shapes:
	mkdir -p workarea
	egrep -v "\(\*" rtls/vedic/vedic.vg > workarea/vedic_filter.vg
	cd workarea ; PATH=/usr/bin:$$PATH ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../nangate_keep_shapes.tcl > keep_shapes.log 2>&1
	$(call KS_EXPECT,HR_PL_ALL : 046 : --keep_shapes: 10 module(s))
	$(call KS_EXPECT,vedic_16x16 arranged by the floorplan spec: 7 block(s))
	@! grep -q "did not fit" workarea/keep_shapes.log || { echo "nangate_keep_shapes: a kept shape did not fit the spec"; exit 1; }
	$(call KS_EXPECT,INFO-ALG-LEGAL : 058 : checked: no overlaps)
	$(call KS_EXPECT,INFO-UTS-HIER2FLAT : 009 :)
	python3 check_rigid.py workarea/ks1.def workarea/ks2.def
	grep -h "PLACED\|FIXED" workarea/ks2.def | sort > workarea/ks2.placed ; grep -h "PLACED\|FIXED" workarea/ks3.def | sort > workarea/ks3.placed
	@cmp -s workarea/ks2.placed workarea/ks3.placed || { echo "nangate_keep_shapes: the rigid hier2flat differs from a full one"; exit 1; }
	$(call KS_EXPECT,HR_PL_ALL : 051 : -only vedic_8x8: 4 instance(s))
	$(call KS_EXPECT,vedic_8x8 arranged by the floorplan spec: 7 block(s))
	$(call KS_EXPECT,INFO-SPK-WR_MOVES : 003 :)
	python3 check_rigid.py workarea/ks3.def workarea/ks4.def V9 V10 V11 V12
	grep -h "PLACED\|FIXED" workarea/ks4.def | sort > workarea/ks4.placed ; grep -h "PLACED\|FIXED" workarea/ks5.def | sort > workarea/ks5.placed
	@cmp -s workarea/ks4.placed workarea/ks5.placed || { echo "nangate_keep_shapes: the -only rigid hier2flat differs from a full one"; exit 1; }
	@echo "nangate_keep_shapes: all expected results"

# nangate_legalize_blocks: every module's child blocks laid out by
# --legalize_blocks (3RDBIN/block_legalize) instead of slicing -- reshaped, as
# near their targets as fits -- with the top given -block_targets that no
# slicing can make (adder A3 in the middle of a ring of multipliers), and
# vedic_8x8 a region for its own logic in the middle ("*").  Fails
# unless the top lands with no overlap, A3's cells are centred within a tenth
# of the die of the middle, and the flat result legalizes with no more than
# an ordinary move (slicing on the same design: 0.69 um average).
LB_EXPECT = grep -q "$(1)" workarea/legalize_blocks.log || { echo "nangate_legalize_blocks: expected \"$(1)\" in workarea/legalize_blocks.log"; exit 1; }
nangate_legalize_blocks:
	mkdir -p workarea
	egrep -v "\(\*" rtls/vedic/vedic.vg > workarea/vedic_filter.vg
	cd workarea ; PATH=/usr/bin:$$PATH ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../nangate_legalize_blocks.tcl > legalize_blocks.log 2>&1
	$(call LB_EXPECT,HR_PL_ALL : 058 : block targets for 8 block(s) of 2 module(s))
	$(call LB_EXPECT,vedic_16x16 laid out toward its block targets: .* 0 overlap(s))
	$(call LB_EXPECT,vedic_8x8 laid out toward its block targets: .* kept for its own logic at its target)
	$(call LB_EXPECT,HR_PL_ALL : 016 : 11 module(s) placed)
	$(call LB_EXPECT,INFO-ALG-LEGAL : 058 : checked: no overlaps)
	python3 check_block_target.py workarea/lb.def A3/ 0.5 0.5 0.1
	@grep "INFO-ALG-LEGAL : 018" workarea/legalize_blocks.log | tail -1 | awk '{for (i = 1; i < NF; i++) if ($$i == "move") m = $$(i + 1)} END {if (m + 0 > 1.5) {print "nangate_legalize_blocks: legalize_flat moved cells " m " um on average, more than 1.5"; exit 1}}'
	@echo "nangate_legalize_blocks: all expected results"

# block_legalize_pairs: 3RDBIN/block_legalize with timing (PAIR / PULL lines).
# Four blocks in a row; a heavy pair between the two ends must bring them
# side by side (relations changed, the others go round), a pull must take
# a block to its point, and with no timing lines -- or --pair_weight 0 -- the
# result must be the target-only one, byte for byte (block_pairs/row.expect).
# Seconds, no electron.
BP_DIST = awk -v a=$(2) -v b=$(3) '$$2==a {ax=$$3+$$5/2; ay=$$4+$$6/2} $$2==b {bx=$$3+$$5/2; by=$$4+$$6/2} END {d=(ax>bx?ax-bx:bx-ax)+(ay>by?ay-by:by-ay); if (d > $(4)) {print "block_legalize_pairs: $(2)-$(3) centres " d " um apart in $(1), more than $(4)"; exit 1}}' workarea/block_pairs/$(1)
block_legalize_pairs:
	mkdir -p workarea/block_pairs
	cd block_pairs ; for f in row row_pair row_pull ; do PATH=/usr/bin:$$PATH python3 $(ELECTRON)/3RDBIN/block_legalize $$f.tsv ../workarea/block_pairs/$$f.out > ../workarea/block_pairs/$$f.log 2>&1 || exit 1 ; done
	cd block_pairs ; PATH=/usr/bin:$$PATH python3 $(ELECTRON)/3RDBIN/block_legalize row_pair.tsv ../workarea/block_pairs/row_pair0.out --pair_weight 0 > ../workarea/block_pairs/row_pair0.log 2>&1
	@cmp -s workarea/block_pairs/row.out block_pairs/row.expect || { echo "block_legalize_pairs: no timing lines, but the layout differs from block_pairs/row.expect"; exit 1; }
	@cmp -s workarea/block_pairs/row_pair0.out block_pairs/row.expect || { echo "block_legalize_pairs: --pair_weight 0, but the layout differs from block_pairs/row.expect"; exit 1; }
	@grep -q "timing: 1 pair(s), 0 pull(s), weighted distance 700.0 at the targets" workarea/block_pairs/row_pair.log || { echo "block_legalize_pairs: no timing summary in row_pair.log"; exit 1; }
	@grep -q " 0 overlap(s)" workarea/block_pairs/row_pair.log && grep -q " 0 overlap(s)" workarea/block_pairs/row_pull.log || { echo "block_legalize_pairs: overlaps left"; exit 1; }
	@$(call BP_DIST,row_pair.out,A,D,15)
	@awk '$$2=="B" && $$4+$$6 < 99 {print "block_legalize_pairs: B not pulled to the top edge: " $$0; exit 1}' workarea/block_pairs/row_pull.out
	@echo "block_legalize_pairs: all expected results"

# nangate_block_pairs: hier_place_all -block_pairs on vedic_16x16, against the
# same run without it.  block_pairs/vedic.blockpairs.tsv is a blockpairs table
# in the timing engine's format: a heavy pair between two multipliers on a
# diagonal of the top's 2 x 2 (V9, V11), a port pulling adder A3 to the top
# right, a row inside one block (skipped; kind "through", so INFO 142 splits
# the weight by kind), and V9's own logic pulling its V5
# (vedic_8x8, four instances: only V9's path has a row).  Fails unless the
# table is read, each module's legalizer gets its lines, V9 and V11 end up
# side by side (centres 40 um or less apart; 88 without the table), nothing
# overlaps, and the run without the table has no timing at all.  The same
# table at -pair_weight 0 lays the top out exactly as the run without it.
BPH = cd workarea/block_pairs/$(1) && PATH=/usr/bin:$$PATH PERL_HASH_SEED=0 PERL_PERTURB_KEYS=0 ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../../../block_pairs/hp_$(1).tcl > hp.log 2>&1
BPH_EXPECT = grep -q "$(2)" workarea/block_pairs/$(1)/hp.log || { echo "nangate_block_pairs: expected \"$(2)\" in workarea/block_pairs/$(1)/hp.log"; exit 1; }
nangate_block_pairs:
	mkdir -p workarea/block_pairs/nopairs workarea/block_pairs/pairs
	egrep -v "\(\*" rtls/vedic/vedic.vg > workarea/block_pairs/vedic_filter.vg
	$(call BPH,nopairs)
	$(call BPH,pairs)
	$(call BPH_EXPECT,pairs,INFO-TST-HR_PL_ALL : 142 : -block_pairs: 4 block pair(s) of 2 parent(s)$(COMMA) weight 67.0 (3 regs weight 58.0$(COMMA) 1 through weight 9.0))
	$(call BPH_EXPECT,pairs,blocks of vedic_16x16 legalized: .* 0 overlap(s).*timing: 1 pair(s), 1 pull(s))
	$(call BPH_EXPECT,pairs,blocks of vedic_8x8 legalized: .*timing: 0 pair(s), 1 pull(s))
	$(call BPH_EXPECT,pairs,HR_PL_ALL : 016 : 11 module(s) placed)
	$(call BPH_EXPECT,nopairs,HR_PL_ALL : 016 : 11 module(s) placed)
	@! grep -q "timing:" workarea/block_pairs/nopairs/hp.log || { echo "nangate_block_pairs: timing lines in the run without -block_pairs"; exit 1; }
	@grep -q "^PULL	V5	" workarea/block_pairs/pairs/vedic_8x8.blocks.tsv || { echo "nangate_block_pairs: no pull for V5 in vedic_8x8.blocks.tsv"; exit 1; }
	@$(call BP_DIST,pairs/vedic_16x16.blocks.placed.tsv,V9,V11,40)
	mkdir -p workarea/block_pairs/pw0
	$(call BPH,pw0)
	$(call BPH_EXPECT,pw0,INFO-TST-HR_PL_ALL : 142 : -block_pairs: 4 block pair(s))
	@cmp -s workarea/block_pairs/pw0/vedic_16x16.blocks.placed.tsv workarea/block_pairs/nopairs/vedic_16x16.blocks.placed.tsv || { echo "nangate_block_pairs: -pair_weight 0 laid vedic_16x16 out unlike the run without a table"; exit 1; }
	@echo "nangate_block_pairs: all expected results"

# nangate_batch_refuse: hier_place_all refusing its arguments (ERR 057, a
# -block_targets module not in the design) in a batch run.  With -f and
# --nogui the tool must stop there with exit status 1 and never reach
# legalize_flat -- a tile flow once went on to legalize and time a design with
# nothing placed.  The same script on stdin, as typed at the prompt, must
# still return and go on to legalize_flat and exit 0.  Seconds: nothing places.
BR_EXPECT = grep -q "$(2)" workarea/batch_refuse/$(1).log || { echo "nangate_batch_refuse: expected \"$(2)\" in workarea/batch_refuse/$(1).log"; exit 1; }
nangate_batch_refuse:
	mkdir -p workarea/batch_refuse
	egrep -v "\(\*" rtls/vedic/vedic.vg > workarea/batch_refuse/vedic_filter.vg
	cd workarea/batch_refuse ; PATH=/usr/bin:$$PATH ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../../nangate_batch_refuse.tcl > batch.log 2>&1 ; echo $$? > batch.status
	cd workarea/batch_refuse ; PATH=/usr/bin:$$PATH ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog < ../../nangate_batch_refuse.tcl > prompt.log 2>&1 ; echo $$? > prompt.status
	$(call BR_EXPECT,batch,ERR-TST-HR_PL_ALL : 057 : -block_targets names module(s) not in the design: no_such_module)
	$(call BR_EXPECT,batch,ERR-SRC-BATCH : 001 : hier_place_all refused its arguments)
	@test "`cat workarea/batch_refuse/batch.status`" = 1 || { echo "nangate_batch_refuse: the -f run exited `cat workarea/batch_refuse/batch.status`, not 1"; exit 1; }
	@! grep -q "#<CMD> legalize_flat" workarea/batch_refuse/batch.log || { echo "nangate_batch_refuse: the -f run went on to legalize_flat"; exit 1; }
	$(call BR_EXPECT,prompt,ERR-TST-HR_PL_ALL : 057 : -block_targets names module(s) not in the design: no_such_module)
	$(call BR_EXPECT,prompt,#<CMD> legalize_flat)
	@! grep -q "ERR-SRC-BATCH" workarea/batch_refuse/prompt.log || { echo "nangate_batch_refuse: the prompt run was stopped"; exit 1; }
	@test "`cat workarea/batch_refuse/prompt.status`" = 0 || { echo "nangate_batch_refuse: the prompt run exited `cat workarea/batch_refuse/prompt.status`, not 0"; exit 1; }
	@echo "nangate_batch_refuse: all expected results"

# nangate_hstack_area: vedic_16x16's three adders stacked in one column at the
# left edge, once with hstack (the height shared equally) and once with
# hstack_area (shared by area).  A3 has two thirds the area of A4 and A5, so
# with equal heights it comes out a third narrower than they are (5.89 um
# against 8.74); by area the three widths must agree within 10% (row-pair
# rounding on an 84 um box) and the column still fill the box's height.
HS_RUN = mkdir -p workarea/hs_$(1) && cp workarea/vedic_filter.vg workarea/hs_$(1)/ && cd workarea/hs_$(1) && PATH=/usr/bin:$$PATH ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../../nangate_hstack_$(1).tcl > hstack_$(1).log 2>&1
nangate_hstack_area:
	mkdir -p workarea
	egrep -v "\(\*" rtls/vedic/vedic.vg > workarea/vedic_filter.vg
	$(call HS_RUN,eq)
	$(call HS_RUN,area)
	@for v in eq area; do grep -q "vedic_16x16 laid out toward its block targets" workarea/hs_$$v/hstack_$$v.log || { echo "nangate_hstack_area: $$v: the targets were not used"; exit 1; }; done
	@awk -F'\t' '$$1=="BLOCK" && $$2 ~ /^A[345]$$/ {w[$$2]=$$5} END {r=w["A4"]/w["A3"]; if (r < 1.3) {print "nangate_hstack_area: hstack no longer shares the height equally (A4/A3 width " r ")"; exit 1}}' workarea/hs_eq/hstack_eq.placed.tsv
	@awk -F'\t' '$$1=="BLOCK" && $$2 ~ /^A[345]$$/ {top += $$6; w=$$5; if (w > mx) mx = w; if (mn == "" || w < mn) mn = w} END {if (mx / mn > 1.10) {print "nangate_hstack_area: widths " mn " to " mx ", not aligned"; exit 1}; if (top < 80) {print "nangate_hstack_area: the column does not fill the box (" top " um)"; exit 1}}' workarea/hs_area/hstack_area.placed.tsv
	@echo "nangate_hstack_area: all expected results"

# nangate_block_growth: -block_growth vedic_8x8 1.3 on nangate_legalize_blocks's
# design.  Fails unless the factor is read and reaches the boxes: vedic_8x8's
# block must come out 1.3x what it is without, less what the budget's re-solved
# utilization takes back from everything (u0/u1), within 7% -- the rounding to
# whole sites and row pairs.  (A small block is no test: adder16's 11.6 x 14 um
# is 23% rounding.)
BG_EXPECT = grep -q "$(1)" workarea/block_growth.log || { echo "nangate_block_growth: expected \"$(1)\" in workarea/block_growth.log"; exit 1; }
nangate_block_growth: nangate_legalize_blocks
	cd workarea ; PATH=/usr/bin:$$PATH ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../nangate_block_growth.tcl > block_growth.log 2>&1
	$(call BG_EXPECT,HR_PL_ALL : 073 : -block_growth: 1 module(s) listed in ../block_growth.tsv.* 8 of 11 with what they hand down; factors 1.00 to 1.30)
	$(call BG_EXPECT,INFO-ALG-LEGAL : 058 : checked: no overlaps)
	@python3 -c 'import re,sys; a=lambda f: {m: float(w)*float(h) for m, w, h in re.findall(r"HR_PL_ALL : 013 : \[\d+/\d+\] (\w+), ([\d.]+) x ([\d.]+) um", open(f).read())}; u=lambda f: float(re.search(r"HR_PL_ALL : 030 : -sizing budget: cells at ([\d.]+)%", open(f).read()).group(1)); b, g = "workarea/legalize_blocks.log", "workarea/block_growth.log"; r=(a(g)["vedic_8x8"]/a(b)["vedic_8x8"])*u(g)/u(b); print("nangate_block_growth: vedic_8x8 budgeted at %.3fx, asked 1.3" % r); sys.exit(0 if abs(r / 1.3 - 1) <= 0.07 else 1)'
	@echo "nangate_block_growth: all expected results"

# nangate_unshare: --unshare on two lane modules sharing one vedic_8x8.  The
# multiplier and everything under it (8 modules) get a copy for laneB; fails
# unless the timing graphs before and after hold the same connections, the
# DEFs the same instance names, the copies are placed (20 modules, not 12),
# laneB's blocks -- 4% overlap when its multiplier arrives in laneA's shape --
# legalize with none, and the result legalizes with no overlap.  Then the
# --unshare placement's saved state read back in a new session
# (nangate_unshare_state.tcl): the copies made again, every cell back where it
# was, and one copy re-placed alone with -only.
US_EXPECT = grep -q "$(1)" workarea/unshare.log || { echo "nangate_unshare: expected \"$(1)\" in workarea/unshare.log"; exit 1; }
nangate_unshare:
	mkdir -p workarea
	egrep -v "\(\*" rtls/vedic/vedic.vg > workarea/vedic_filter.vg
	cd workarea ; PATH=/usr/bin:$$PATH ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../nangate_unshare.tcl > unshare.log 2>&1
	$(call US_EXPECT,HR_PL_ALL : 075 : --unshare: 8 module(s) shared by more than one parent module; 8 copie(s) made)
	$(call US_EXPECT,HR_PL_ALL : 016 : 12 module(s) placed)
	$(call US_EXPECT,HR_PL_ALL : 016 : 20 module(s) placed)
	@grep "HR_PL_ALL : 064 : blocks of laneB legalized" workarea/unshare.log | tail -1 | grep -q -- "-> 0.0%" || { echo "nangate_unshare: laneB's blocks still overlap with its own multiplier"; exit 1; }
	$(call US_EXPECT,INFO-ALG-LEGAL : 058 : checked: no overlaps)
	python3 same_netlist.py workarea/us0.sgraph workarea/us1.sgraph
	@for f in us0 us1; do awk '/^COMPONENTS/{c=1;next} /^END COMPONENTS/{c=0} c&&/^- /{print $$2}' workarea/$$f.def | sort > workarea/$$f.comps; done
	@cmp -s workarea/us0.comps workarea/us1.comps || { echo "nangate_unshare: the instance names changed"; exit 1; }
	@grep -q "__us1" workarea/unshare.log || { echo "nangate_unshare: no copy was placed"; exit 1; }
	cd workarea ; PATH=/usr/bin:$$PATH ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../nangate_unshare_state.tcl > unshare_state.log 2>&1
	@grep -q "RD_HR_ST : 010 : us1.state.gz was saved after --unshare: 8 module copie(s) made here" workarea/unshare_state.log || { echo "nangate_unshare: read_hier_state did not make the --unshare copies"; exit 1; }
	@! grep -q "ERR-RD_HR_ST" workarea/unshare_state.log || { echo "nangate_unshare: read_hier_state refused the --unshare state"; exit 1; }
	@for f in us1 us1_state; do grep -h "PLACED\|FIXED" workarea/$$f.def | sort > workarea/$$f.placed; done
	@cmp -s workarea/us1.placed workarea/us1_state.placed || { echo "nangate_unshare: read_hier_state did not give back the --unshare placement"; exit 1; }
	@grep -q "HR_PL_ALL : 051 : -only vedic_8x8__us1: 1 instance(s)" workarea/unshare_state.log || { echo "nangate_unshare: a copy could not be re-placed alone after read_hier_state"; exit 1; }
	@echo "nangate_unshare: all expected results"

# nangate_plan_audit: plan_place audit's picking and screening, against a
# stand-in for the Photon server (plan_audit/pyspark/scala/pq.py) whose timing
# is known in advance, on a two-level block layout (plan_audit/*.blocks*.tsv)
# and an audit table with one row for each outcome:
#   A      a coherent leaf block under the top, pull 20 um: half of it, the
#          target line keeping its shape column (h=0.2); screened +1.00%
#   B/B1   pull 15 um down, clamped at its parent's edge after 5 um: screened
#          -0.50%, so not kept
#   B      own logic (B/B1 is under it): mb's "*" region, moved by INST lines
#          for its 3 own cells and none of its children's; screened +0.60%
#   C      pull 5 um, under --min_pull: not a candidate
#   D/D1   no frame in the layouts; (top) its own logic: skipped, said why
#   B/B2, E  coherence 0.2 and 0.3: torn, listed (reshape: own far paths;
#          split: none), never moved
# Ranked A, B/B1, B (deficit x pull x coherence), every screen undone (TNS
# back at -1000, nothing left to undo), --skip passed to every audit.  A run
# that would place again refuses when the session is gone.  Seconds, no LSF.
# PLAN_PLACE=<an older plan_place> runs the same checks on it (the control).
PLAN_PLACE ?= $(ELECTRON)/3RDBIN/plan_place
PA = workarea/plan_audit
PA_EXPECT = grep -qF -- "$(1)" $(PA)/plan.log || { echo "nangate_plan_audit: expected \"$(1)\" in $(PA)/plan.log"; exit 1; }
nangate_plan_audit:
	rm -rf $(PA) ; mkdir -p $(PA)
	cp plan_audit/block_targets.tsv $(PA)/plan.block_targets.tsv
	printf 'DBU 1000\n' > $(PA)/t0.moves ; touch $(PA)/photon.ep
	printf '{"dir": "%s", "top": "top_m", "netlist": "none", "kb": "%s/kb", "ep": "%s/photon.ep", "pyspark": "%s", "blocks_dirs": ["%s", "%s"], "targets": "%s/plan.block_targets.tsv", "session_job": "none", "tries": [], "ungrouped": []}\n' \
	  $(CURDIR)/$(PA) $(CURDIR)/$(PA) $(CURDIR)/$(PA) $(CURDIR)/plan_audit/pyspark $(CURDIR)/$(PA) $(CURDIR)/plan_audit $(CURDIR)/$(PA) > $(PA)/state.json
	python3 $(PLAN_PLACE) audit $(PA) --level 2 --skip 'rst_n*' > $(PA)/refuse.out 2>&1 ; true
	grep -q "refused: the session (LSF job none) is gone" $(PA)/refuse.out || { echo "nangate_plan_audit: a run that places again did not refuse without a session"; cat $(PA)/refuse.out; exit 1; }
	python3 $(PLAN_PLACE) audit $(PA) --level 2 --skip 'rst_n*' --screen_only > $(PA)/audit.out 2>&1 || { cat $(PA)/audit.out; exit 1; }
	$(call PA_EXPECT,audit r0: 300 failing path(s)$(COMMA) TNS -1000.0; logic -100.0$(COMMA) far -600.0$(COMMA) compact -100.0$(COMMA) detour -200.0)
	$(call PA_EXPECT,pair A -> B/B1: 120 failing$(COMMA) 100 far$(COMMA) 90.0 ns)
	$(call PA_EXPECT,torn: B/B2 coherence 0.20$(COMMA) 80.0 ns$(COMMA) self_far 7 -- reshape it$(COMMA) do not move it)
	$(call PA_EXPECT,torn: E coherence 0.30$(COMMA) 20.0 ns$(COMMA) self_far 0 -- split it$(COMMA) do not move it)
	$(call PA_EXPECT,skipped: D/D1: no frame in the block layouts)
	$(call PA_EXPECT,skipped: (top): the top's own logic)
	$(call PA_EXPECT,audit r0: 3 candidate(s); screening the best 3 from TNS -1000.0)
	$(call PA_EXPECT,screen c0 A: pull 20 um at coherence 0.90$(COMMA) moved +10.0$(COMMA)+0.0 um -> top_m A 0.3000 0.5000: TNS -1000.0 -> -990.0 (+1.00%)$(COMMA) far -594.0)
	$(call PA_EXPECT,screen c1 B/B1: pull 15 um at coherence 0.80$(COMMA) moved +0.0$(COMMA)-5.0 um -> mb B1 0.2500 0.0625: TNS -1000.0 -> -1005.0 (-0.50%))
	$(call PA_EXPECT,screen c2 B (own logic): pull 12 um at coherence 0.70$(COMMA) moved -6.0$(COMMA)+0.0 um -> mb * 0.6000 0.6875: TNS -1000.0 -> -994.0 (+0.60%))
	$(call PA_EXPECT,audit r0: 2 screened move(s) improve TNS; best A +1.00%)
	! grep -q "did not come back\|only .* cells found by name\|screen c3" $(PA)/plan.log || { echo "nangate_plan_audit: a screen left the server moved, missed a cell or screened a non-candidate"; exit 1; }
	printf 'top_m\tA\t0.3000\t0.5000\th=0.2\n' | cmp -s - $(PA)/audit/r0_c0.targets.tsv || { echo "nangate_plan_audit: A's patch line"; cat $(PA)/audit/r0_c0.targets.tsv; exit 1; }
	printf 'mb\tB1\t0.2500\t0.0625\n' | cmp -s - $(PA)/audit/r0_c1.targets.tsv || { echo "nangate_plan_audit: B1's patch line"; exit 1; }
	printf 'mb\t*\t0.6000\t0.6875\n' | cmp -s - $(PA)/audit/r0_c2.targets.tsv || { echo "nangate_plan_audit: B's own-region patch line"; exit 1; }
	printf 'DBU 1000\nSHIFT A 10000 0\n' | cmp -s - $(PA)/audit/r0_c0.moves || { echo "nangate_plan_audit: A's screen moves"; exit 1; }
	printf 'DBU 1000\nINST B/o1 65000 60000\nINST B/o2 69500 66250\nINST B/o3 82125 70000\n' | cmp -s - $(PA)/audit/r0_c2.moves || { echo "nangate_plan_audit: B's own cells' screen moves"; cat $(PA)/audit/r0_c2.moves; exit 1; }
	test -s $(PA)/audit/r0.audit_blocks.tsv.gz -a -s $(PA)/audit/r0.audit_pairs.tsv.gz || { echo "nangate_plan_audit: the round's tables were not kept"; exit 1; }
	python3 -c "import json,sys; s=json.load(open('$(PA)/photon.ep.fake.json')); a=[c for c in s['log'] if c.startswith('audit')]; \
	  sys.exit(0 if s['tns'] == -1000.0 and not s['stack'] and len(a) == 4 and all(c.endswith(' -level 2 -skip rst_n*') for c in a) else 'server state ' + repr((s['tns'], s['stack'], a)))"
	python3 $(PLAN_PLACE) status $(PA) > $(PA)/status.out
	grep -qF "audit r0 level 2: TNS -1000.0" $(PA)/status.out || { echo "nangate_plan_audit: status has no audit round"; exit 1; }
	grep -qF "c2   B (own logic): pull 12 um, coherence 0.70 -> mb * 0.6000 0.6875; screened +0.60%" $(PA)/status.out || { echo "nangate_plan_audit: status has no candidate line"; exit 1; }
	grep -qF "torn (reshape or split, not moved): B/B2 coherence 0.20, 80 ns, self_far 7 -> reshape; E coherence 0.30, 20 ns, self_far 0 -> split" $(PA)/status.out || { echo "nangate_plan_audit: status has no torn list"; exit 1; }
	@echo "nangate_plan_audit: all expected results"

# nangate_plan_walk: plan_place walk, a depth at a time, against the same
# stand-in server and audit table as nangate_plan_audit (its blocks' deficits
# fall by what the moves gained through them), a stand-in session
# (plan_audit/fake_session.py: places a level from the targets and writes the
# moves) and a bjobs that says every job runs (plan_audit/bin).  The netlist
# (plan_audit/netlist.v) puts mb (B1, B2) under the top with leaves ma, mc, me
# and md (D1).  With --min_cells 2 --min_share 0.03:
#   same   the top placed twice with nothing changed: the same; walk goes on
#   diag   each wave is diagnosed first: blame (plan_audit/blame.owners.tsv:
#          A-C 60 ns at the top, B's own logic 20 ns) and the worst paths
#          (plan_audit/worst.tsv: through A and C)
#   wave 0 top_m: of the audit's moves only A is the top's (B's own region and
#          B/B1 are mb's); A's paths 100 -> 90 ns, kept.  mb queued (16% of
#          the deficit: B, B/B1, B/B2); md (2.5%) not; ma, mc, me leaves
#   wave 1 mb: B/B1 is charged nothing and on no worst path: not screened;
#          B's own region 30 -> 24 ns, kept; mb1, mb2 leaves
#   torn   E at the top, B/B2 at mb: listed, never moved
# No control re-place anywhere.  The same walk again finds nothing to do.
# Then three more plans:
#   _two   --min_share 0.02 and the session placed with --unshare: md is
#          queued too, wave 1 places mb and md in one session command, and
#          no level passes --unshare (hier_place_all refuses it with -only)
#   _back  the session places A 20% of the top's width off its line: A's
#          paths 100 -> 110 ns, rejected, its line put back and the top placed
#          again (TNS -1000); mb's move still kept (-994)
#   _wns   a worst path through B/B1, whose move leaves TNS as it is and
#          takes WNS -0.5 -> -0.45: screened, placed with B's own region,
#          kept on WNS with its paths no worse
#   _drift every placement of the top moves C: the walk stops before wave 0
# A plan not started with --no_place is refused.  About 90 s, no LSF.
# PLAN_PLACE=<an older plan_place> runs the same checks on it (the control).
PW = workarea/plan_walk
PW_SETUP = rm -rf $(1) ; mkdir -p $(1)/kb ; cp plan_audit/block_targets.tsv $(1)/plan.block_targets.tsv ; \
	cp plan_audit/*.blocks.tsv plan_audit/*.blocks.placed.tsv $(1)/ ; printf 'top_m : \n' > $(1)/plan.spec ; \
	: > $(1)/cmd ; : > $(1)/session.log ; touch $(1)/photon.ep ; \
	printf '{"dir": "%s", "top": "top_m", "netlist": "%s/plan_audit/netlist.v", "kb": "%s/kb", "ep": "%s/photon.ep", "pyspark": "%s/plan_audit/pyspark", "electron": "$(ELECTRON)", "spec": "%s/plan.spec", "targets": "%s/plan.block_targets.tsv", "place_args": "-block_targets %s/plan.block_targets.tsv", "session_job": "1", "session": "plan-test", "tries": [], "ungrouped": [], "walk": %s, "levels": {}, "stale": {}, "order": [], "baseline": {"wns": -0.5, "tns": -1000.0, "violating": 100}}\n' \
	  $(CURDIR)/$(1) $(CURDIR) $(CURDIR)/$(1) $(CURDIR)/$(1) $(CURDIR) $(CURDIR)/$(1) $(CURDIR)/$(1) $(CURDIR)/$(1) $(2) > $(1)/state.json
PW_WALK = python3 plan_audit/fake_session.py $(CURDIR)/$(1) $(CURDIR)/plan_audit > $(1)/fake_session.log 2>&1 & fs=$$! ; \
	PATH=$(CURDIR)/plan_audit/bin:$$PATH python3 $(PLAN_PLACE) walk $(1) --min_cells 2 --min_share 0.03 --skip 'rst_n*' $(2) > $(1)/$(3).out 2>&1 ; rc=$$? ; \
	kill $$fs 2>/dev/null
PW_RUN = $(PW_WALK) ; test $$rc = 0 || { echo "nangate_plan_walk: walk failed"; cat $(1)/$(3).out; exit 1; }
PW_EXPECT = grep -qF -- "$(2)" $(1)/plan.log || { echo "nangate_plan_walk: expected \"$(2)\" in $(1)/plan.log"; exit 1; }
PW_TNS = python3 -c "import json,sys; s=json.load(open('$(1)/photon.ep.fake.json')); sys.exit(0 if s['tns'] == $(2) else 'nangate_plan_walk: $(1): server at %s, not $(2)' % s['tns'])"
nangate_plan_walk:
	$(call PW_SETUP,$(PW)_no,false)
	PATH=$(CURDIR)/plan_audit/bin:$$PATH python3 $(PLAN_PLACE) walk $(PW)_no > $(PW)_no/refuse.out 2>&1 ; true
	grep -q "refused: walk plans the levels top down from an unplaced design" $(PW)_no/refuse.out || { echo "nangate_plan_walk: a plan with no level walk was not refused"; cat $(PW)_no/refuse.out; exit 1; }
	$(call PW_SETUP,$(PW),true)
	$(call PW_RUN,$(PW),,walk)
	$(call PW_EXPECT,$(PW),the top placed twice with nothing changed: the same layout and the same timing)
	$(call PW_EXPECT,$(PW),wave 0: top_m (12 cells))
	$(call PW_EXPECT,$(PW),blame: logic -100.0 (fails with no wire: synthesis's)$(COMMA) placement -900.0; charged arrangement 60.0 ns$(COMMA) own-vs-block 20.0 ns$(COMMA) cells 15.0 ns)
	$(call PW_EXPECT,$(PW),worst 2 path(s) go through: C (2$(COMMA) slack -0.500)$(COMMA) A (1$(COMMA) slack -0.500))
	test -s $(PW)/walk/w0.diagnosis.json -a -s $(PW)/blame/w1.owners.tsv || { echo "nangate_plan_walk: the diagnosis was not kept"; exit 1; }
	$(call PW_EXPECT,$(PW),audit level 1: TNS -1000.0)
	$(call PW_EXPECT,$(PW),torn: E coherence 0.30$(COMMA) 20.0 ns$(COMMA) self_far 0 -- split it$(COMMA) do not move it)
	$(call PW_EXPECT,$(PW),top_m: screening 1 move(s) from TNS -1000.0)
	$(call PW_EXPECT,$(PW),move A -> top_m A 0.3000 0.5000 h=0.2 (screened +1.00%))
	$(call PW_EXPECT,$(PW),accepted: A: its failing paths 100.0 -> 90.0 ns)
	$(call PW_EXPECT,$(PW),wave 0: TNS -1000.0 -> -990.0$(COMMA) 1 of 1 kept)
	$(call PW_EXPECT,$(PW),queued: mb (16.0% of the deficit))
	$(call PW_EXPECT,$(PW),not walked: md: 2.5% of the deficit$(COMMA) under --min_share 3.0%)
	$(call PW_EXPECT,$(PW),not walked: ma: a leaf: no child blocks to arrange)
	$(call PW_EXPECT,$(PW),wave 1: mb (5 cells))
	$(call PW_EXPECT,$(PW),audit level 2: TNS -990.0)
	$(call PW_EXPECT,$(PW),torn: B/B2 coherence 0.20$(COMMA) 80.0 ns$(COMMA) self_far 7 -- reshape it$(COMMA) do not move it)
	$(call PW_EXPECT,$(PW),not screened: B/B1: blame charges no wire to it and no worst path goes through it -- none of its 50.0 ns is placement a move can fix)
	$(call PW_EXPECT,$(PW),mb: screening 1 move(s) from TNS -990.0)
	$(call PW_EXPECT,$(PW),accepted: B (own logic): its failing paths 30.0 -> 24.0 ns)
	$(call PW_EXPECT,$(PW),wave 1: TNS -990.0 -> -984.0$(COMMA) 1 of 1 kept)
	$(call PW_EXPECT,$(PW),not walked: mb1: a leaf: no child blocks to arrange)
	$(call PW_EXPECT,$(PW),walk: done)
	test `grep -c "^[0-9:]* level " $(PW)/plan.log` = 5 || { echo "nangate_plan_walk: not five placements (top twice, top's move, mb, mb's move)"; grep "level " $(PW)/plan.log; exit 1; }
	! grep -q "wave [0-9]*: m[acde] \|wave [0-9]*: mb[12]\|did not come back\|put back\|control\|noise" $(PW)/plan.log || { echo "nangate_plan_walk: walked a module it should not have, a screen was not undone, or a control ran"; exit 1; }
	LC_ALL=C sort $(PW)/plan.block_targets.tsv > $(PW)/targets.sorted
	printf 'mb\t*\t0.6000\t0.6875\nmb\tB1\t0.25\t0.125\ntop_m\tA\t0.3000\t0.5000\th=0.2\ntop_m\tB\t0.70\t0.50\ntop_m\tC\t0.20\t0.80\n' | cmp -s - $(PW)/targets.sorted || { echo "nangate_plan_walk: the plan's targets"; cat $(PW)/plan.block_targets.tsv; exit 1; }
	$(call PW_TNS,$(PW),-984.0)
	test `grep -c '"source": "walk"' $(PW)/kb/trials.jsonl` = 2 -a `grep -c '"paths_after_ns"' $(PW)/kb/trials.jsonl` = 2 || { echo "nangate_plan_walk: the knowledge base has not the two kept moves"; exit 1; }
	python3 $(PLAN_PLACE) status $(PW) > $(PW)/status.out
	grep -qF "wave 0: top_m: TNS -1000.0 -> -990.0, 1 moved, 1 kept" $(PW)/status.out || { echo "nangate_plan_walk: status has no line for wave 0"; cat $(PW)/status.out; exit 1; }
	grep -qF "accepted  paths 30.0 -> 24.0 ns (screened +0.61%)  mb * 0.6000 0.6875" $(PW)/status.out || { echo "nangate_plan_walk: status has no line for mb's move"; cat $(PW)/status.out; exit 1; }
	grep -qF "not walked: md: 2.5% of the deficit, under --min_share 3.0%" $(PW)/status.out || { echo "nangate_plan_walk: status has no skipped list"; exit 1; }
	$(call PW_RUN,$(PW),,again)
	test `grep -c "^[0-9:]* wave 0:" $(PW)/plan.log` = 1 -a `grep -c "walk: done" $(PW)/plan.log` = 2 -a `grep -c "^[0-9:]* level " $(PW)/plan.log` = 5 || { echo "nangate_plan_walk: walking a finished plan again did something"; exit 1; }
	$(call PW_SETUP,$(PW)_two,true)
	sed -i 's/"place_args": "/"place_args": "--unshare -jobs 16 /' $(PW)_two/state.json
	$(call PW_RUN,$(PW)_two,--min_share 0.02,walk)
	! grep -q -- "--unshare" $(PW)_two/step_L*.tcl || { echo "nangate_plan_walk: a level was placed with --unshare (refused with -only)"; exit 1; }
	$(call PW_EXPECT,$(PW)_two,wave 1: mb (5 cells)$(COMMA) md (2 cells))
	grep -l "hier_place_all -only mb " $(PW)_two/step_L*.tcl | xargs grep -l "hier_place_all -only md " | grep -q . || { echo "nangate_plan_walk: mb and md not placed in one session command"; exit 1; }
	$(call PW_TNS,$(PW)_two,-984.0)
	$(call PW_SETUP,$(PW)_back,true)
	printf 'top_m\tA\t-0.2\t0\n' > $(PW)_back/session_skew.tsv
	$(call PW_RUN,$(PW)_back,,walk)
	$(call PW_EXPECT,$(PW)_back,rejected: A: its failing paths 100.0 -> 110.0 ns -- its paths did not get better)
	$(call PW_EXPECT,$(PW)_back,wave 0: TNS -1000.0 -> -1010.0$(COMMA) 0 of 1 kept)
	$(call PW_EXPECT,$(PW)_back,put back 1 move(s): TNS -1000.0 (the wave started at -1000.0))
	$(call PW_EXPECT,$(PW)_back,accepted: B (own logic): its failing paths 30.0 -> 24.0 ns)
	grep -qxF "$$(printf 'top_m\tA\t0.20\t0.50\th=0.2')" $(PW)_back/plan.block_targets.tsv || { echo "nangate_plan_walk: A's line was not put back"; cat $(PW)_back/plan.block_targets.tsv; exit 1; }
	$(call PW_TNS,$(PW)_back,-994.0)
	test `grep -c '"verdict": "rejected"' $(PW)_back/kb/trials.jsonl` = 1 || { echo "nangate_plan_walk: the rejected move is not in the knowledge base"; exit 1; }
	$(call PW_SETUP,$(PW)_wns,true)
	printf 'SHIFT\tA\t1\t0\nSHIFT\tB/B1\t0\t0\nOWN\tB\t-1\t0\nWNS\tB/B1\t0\t-0.01\n' > $(PW)_wns/photon.ep.want.tsv
	{ cat plan_audit/worst.tsv ; printf 'B/B1/x1/D\t-0.5000\tB/B1/x1/CK B/B1/x1/D\n' ; } > $(PW)_wns/photon.ep.worst.tsv
	$(call PW_RUN,$(PW)_wns,,walk)
	$(call PW_EXPECT,$(PW)_wns,screen c1 B/B1: pull 15 um at coherence 0.80$(COMMA) moved +0.0$(COMMA)-5.0 um -> mb B1 0.2500 0.0625: TNS -990.0 -> -990.0 (+0.00%)$(COMMA) WNS -0.5000 -> -0.4500)
	$(call PW_EXPECT,$(PW)_wns,accepted: B/B1: WNS -0.5000 -> -0.4500$(COMMA) its failing paths 50.0 -> 50.0 ns)
	$(call PW_EXPECT,$(PW)_wns,wave 1: TNS -990.0 -> -984.0$(COMMA) 2 of 2 kept)
	$(call PW_SETUP,$(PW)_drift,true)
	touch $(PW)_drift/session_drift
	$(call PW_WALK,$(PW)_drift,,walk) ; test $$rc != 0 || { echo "nangate_plan_walk: a session that is not deterministic was walked"; exit 1; }
	$(call PW_EXPECT,$(PW)_drift,did not come out the same (1 block(s) somewhere else$(COMMA) e.g. C))
	! grep -q "wave 0" $(PW)_drift/plan.log || { echo "nangate_plan_walk: walked on after the determinism check failed"; exit 1; }
	@echo "nangate_plan_walk: all expected results"

# nangate_plan_loop: plan_place loop -- waves on the Photon server alone,
# then ONE placement -- against the stand-in server (plan_audit/pyspark:
# diagnose answers the rows of plan_audit/diagnose.tsv for the scopes asked,
# screen applies each row's moves and puts them back) and the stand-in
# session.  From TNS -1000:
#   wave 0 top_m: A's detour row gains most (+15) but crowds its tiles (0.80
#          -> 1.30 of their tracks): not taken; A's audit row (+10) kept;
#          C and B gain nothing; E is torn: listed.  mb queued (3.3% of the
#          placement blame, over --min_share 3%); md (0%) not; leaves not
#   wave 1 mb: B1 (+6) and mb's own logic (+2) kept, B2 torn
#   then   top_m placed again, then mb (--no_flatten on the first: one
#          hier2flat), place_stray_cells, write_moves -all: the server takes
#          the placement as electron made it -- -970, against -982 predicted
#          (B1's line moves it farther than the rigid screen did)
# No control, no put-back, no re-place before the waves.  _nostray: no
# place_stray_cells.  _walk: a --no_place session is refused.  verify
# --base_from: the tile's own run is the base, only the plan is run, and the
# report compares with the loop's prediction (-1000 -> -970, +3.00%).
# nangate_plan_blocks: plan_place blocks -- each pass asks the server for
# blockpairs, places the hierarchy again with --legalize_blocks -block_pairs
# <that table> (the session's --slice_blocks dropped, shapes kept), pulls the
# strays in and moves the server to the result.  The stand-in session's k-th
# -block_pairs placement moves what line k of blocks_shifts.tsv says: pass 1
# A 10 um right (+10: -1000 -> -990), pass 2 back 5 um (-990 -> -995): no
# better, so it stops after pass 2 and names pass 1's table.  Pass 2 places
# with its own table blended with pass 1's (--blend 0.5: A-B 20 + 10).  A --no_place
# session is refused.  --through asks for blockpairs -through: the server's
# summary is logged, and the blend keeps a through row apart from the regs
# row of the same two blocks (A-B regs 20 + 10, through 8 + 4).
PB = workarea/plan_blocks
PB_RUN = python3 plan_audit/fake_session.py $(CURDIR)/$(1) $(CURDIR)/plan_audit > $(1)/fake_session.log 2>&1 & fs=$$! ; \
	PATH=$(CURDIR)/plan_audit/bin:$$PATH python3 $(PLAN_PLACE) blocks $(1) --passes 3 $(2) > $(1)/blocks.out 2>&1 ; rc=$$? ; \
	kill $$fs 2>/dev/null
PB_EXPECT = grep -qF -- "$(2)" $(1)/plan.log || { echo "nangate_plan_blocks: expected \"$(2)\" in $(1)/plan.log"; cat $(1)/plan.log; exit 1; }
nangate_plan_blocks:
	$(call PW_SETUP,$(PB)_walk,true)
	$(call PB_RUN,$(PB)_walk) ; test $$rc != 0 || { echo "nangate_plan_blocks: a --no_place session was re-placed"; exit 1; }
	$(call PB_EXPECT,$(PB)_walk,refused: blocks re-places a placement)
	$(call PW_SETUP,$(PB),false)
	sed -i 's/"place_args": "/"place_args": "-sizing budget --slice_blocks /' $(PB)/state.json
	printf 'SHIFT A 10000 0\nSHIFT A -5000 0\n' > $(PB)/blocks_shifts.tsv
	$(call PB_RUN,$(PB)) ; test $$rc = 0 || { echo "nangate_plan_blocks: blocks failed"; cat $(PB)/blocks.out; exit 1; }
	$(call PB_EXPECT,$(PB),blocks 1: from WNS -0.5000 TNS -1000.0 violating 100; blockpairs 2 row(s))
	$(call PB_EXPECT,$(PB),HR_PL_ALL : 142 : -block_pairs: 2 block pair(s))
	$(call PB_EXPECT,$(PB),TNS -1000.0 -> -990.0 (+1.0%))
	$(call PB_EXPECT,$(PB),PL_STRAY : 009 : 2 cell(s) moved)
	$(call PB_EXPECT,$(PB),blocks 2: from WNS -0.5000 TNS -990.0 violating 100; blockpairs 2 row(s) in 0 s$(COMMA) blended with the passes before (x0.5))
	grep -q "^hier_place_all .*-block_pairs $(CURDIR)/$(PB)/blocks/b2.blend.tsv" $(PB)/step_blocks2_*.tcl || { echo "nangate_plan_blocks: pass 2 not placed with the blended table"; cat $(PB)/step_blocks2_*.tcl; exit 1; }
	grep -qP "^\(top\)\tA\tB\t10\t30.0\t" $(PB)/blocks/b2.blend.tsv || { echo "nangate_plan_blocks: A-B not 20 + 0.5 x 20 in the blend"; cat $(PB)/blocks/b2.blend.tsv; exit 1; }
	$(call PB_EXPECT,$(PB),TNS -990.0 -> -995.0 (-0.5%))
	$(call PB_EXPECT,$(PB),blocks 2: no better than its start -- stopping)
	$(call PB_EXPECT,$(PB),blocks: best pass 1$(COMMA) TNS -990.0; make place takes its table: -block_pairs $(CURDIR)/$(PB)/blocks/b1.blockpairs.tsv)
	! grep -q "^blocks 3:" $(PB)/plan.log || { echo "nangate_plan_blocks: a third pass after one that did not improve"; exit 1; }
	test `ls $(PB)/step_blocks*.tcl | wc -l` = 2 || { echo "nangate_plan_blocks: not one session command a pass"; ls $(PB)/step_*.tcl; exit 1; }
	grep -q "^hier_place_all --keep_shapes .*--legalize_blocks -block_pairs $(CURDIR)/$(PB)/blocks/b1.blockpairs.tsv" $(PB)/step_blocks1_*.tcl || { echo "nangate_plan_blocks: pass 1 not placed with its own table"; cat $(PB)/step_blocks1_*.tcl; exit 1; }
	! grep -q -- "--slice_blocks\|-only\|-depth" $(PB)/step_blocks1_*.tcl || { echo "nangate_plan_blocks: --slice_blocks kept, or not the whole hierarchy"; cat $(PB)/step_blocks1_*.tcl; exit 1; }
	grep -q "^place_stray_cells -min_um 40.0 " $(PB)/step_blocks1_*.tcl && grep -q "^write_moves -all " $(PB)/step_blocks1_*.tcl || { echo "nangate_plan_blocks: no strays or no write_moves -all"; exit 1; }
	$(call PW_TNS,$(PB),-995.0)
	$(call PW_SETUP,$(PB)_thru,false)
	printf 'SHIFT A 10000 0\nSHIFT A -5000 0\n' > $(PB)_thru/blocks_shifts.tsv
	$(call PB_RUN,$(PB)_thru,--through) ; test $$rc = 0 || { echo "nangate_plan_blocks: blocks --through failed"; cat $(PB)_thru/blocks.out; exit 1; }
	$(call PB_EXPECT,$(PB)_thru,blocks 1: blockpairs: 2 regs row(s)$(COMMA) 1 through row(s) of 1 parent(s)$(COMMA) weight 30.0 regs / 8.0 through)
	grep -qP "^\(top\)\tA\tB\t10\t30.0\t.*\tregs$$" $(PB)_thru/blocks/b2.blend.tsv && grep -qP "^\(top\)\tA\tB\t4\t12.0\t.*\tthrough$$" $(PB)_thru/blocks/b2.blend.tsv || { echo "nangate_plan_blocks: --through blend did not keep regs and through apart"; cat $(PB)_thru/blocks/b2.blend.tsv; exit 1; }
	@echo "nangate_plan_blocks: all expected results"

# plan_kb_init: a plan session's knowledge base is the tile's kb/ directory,
# which the kit makes empty.  plan_place sets it up on first use (salt,
# sessions, trials); before, "placement_kb design" found no salt and every
# record of the session was refused for an empty design hash.
PKB = workarea/plan_kb_init
plan_kb_init:
	rm -rf $(PKB) ; mkdir -p $(PKB)/kb
	cd $(PKB) && python3 -c "import importlib.machinery as m, types; f='$(PLAN_PLACE)'; p = types.ModuleType('pp'); p.__file__ = f; m.SourceFileLoader('pp', f).exec_module(p); print(p.kb_design({'top': 'top_m', 'kb': 'kb'}))" > design.out 2>&1
	grep -qE "^d[0-9a-f]{16}$$" $(PKB)/design.out || { echo "plan_kb_init: no design hash from an empty kb/"; cat $(PKB)/design.out; exit 1; }
	test -s $(PKB)/kb/private/salt -a -f $(PKB)/kb/trials.jsonl || { echo "plan_kb_init: kb/ not set up"; ls -R $(PKB)/kb; exit 1; }
	@echo "plan_kb_init: all expected results"

PL = workarea/plan_loop
PL_RUN = python3 plan_audit/fake_session.py $(CURDIR)/$(1) $(CURDIR)/plan_audit > $(1)/fake_session.log 2>&1 & fs=$$! ; \
	PATH=$(CURDIR)/plan_audit/bin:$$PATH python3 $(PLAN_PLACE) loop $(1) --min_cells 2 --min_share 0.03 $(2) > $(1)/loop.out 2>&1 ; rc=$$? ; \
	kill $$fs 2>/dev/null
PL_EXPECT = grep -qF -- "$(2)" $(1)/plan.log || { echo "nangate_plan_loop: expected \"$(2)\" in $(1)/plan.log"; cat $(1)/plan.log; exit 1; }
nangate_plan_loop:
	$(call PW_SETUP,$(PL)_walk,true)
	$(call PL_RUN,$(PL)_walk,) ; test $$rc != 0 || { echo "nangate_plan_loop: a --no_place session was looped"; exit 1; }
	$(call PL_EXPECT,$(PL)_walk,refused: loop plans from a placement)
	$(call PW_SETUP,$(PL),false)
	$(call PL_RUN,$(PL),) ; test $$rc = 0 || { echo "nangate_plan_loop: loop failed"; cat $(PL)/loop.out; exit 1; }
	$(call PL_EXPECT,$(PL),loop 1: top_m from WNS -0.5000 TNS -1000.0 violating 100; waves on the server only$(COMMA) then one placement)
	$(call PL_EXPECT,$(PL),top_m: split E: coherence 0.20$(COMMA) 10.0 ns of blame -- torn$(COMMA) a move cannot help; listed$(COMMA) not moved)
	$(call PL_EXPECT,$(PL),top_m: rank 1 move A: TNS +15.0 but its tiles 0.80 -> 1.30 of their tracks: not taken)
	$(call PL_EXPECT,$(PL),top_m: kept rank 2 move A -> top_m A 0.3000 0.5000 h=0.2: TNS -1000.0 -> -990.0)
	$(call PL_EXPECT,$(PL),blame: logic -100.0 (fails with no wire: synthesis's)$(COMMA) placement -900.0)
	$(call PL_EXPECT,$(PL),queued: mb (3.3% of the placement blame))
	$(call PL_EXPECT,$(PL),not walked: md: 0.0% of the placement blame$(COMMA) under --min_share 3.0%)
	$(call PL_EXPECT,$(PL),mb: kept rank 1 move B1 -> mb B1 0.2500 0.3000: TNS -990.0 -> -984.0)
	$(call PL_EXPECT,$(PL),mb: kept rank 2 move * -> mb * 0.6000 0.6900: TNS -984.0 -> -982.0)
	$(call PL_EXPECT,$(PL),loop 1: 3 move(s) kept on the server)
	$(call PL_EXPECT,$(PL),TNS -1000.0 -> -982.0$(COMMA) WNS -0.5000 -> -0.5000 (predicted))
	$(call PL_EXPECT,$(PL),PL_STRAY : 009 : 2 cell(s) moved)
	$(call PL_EXPECT,$(PL),TNS -1000.0 -> -970.0 (predicted -982.0))
	! grep -q "wave [0-9]*: m[acde] \|wave [0-9]*: mb[12]\|put back\|control\|noise" $(PL)/plan.log || { echo "nangate_plan_loop: walked a module it should not have, or a put-back or control ran"; exit 1; }
	test `ls $(PL)/step_*.tcl | wc -l` = 1 || { echo "nangate_plan_loop: not one session command"; ls $(PL)/step_*.tcl; exit 1; }
	grep -q "^hier_place_all -depth 0 .* --no_flatten$$" $(PL)/step_loop1_*.tcl && grep -q "^hier_place_all -only mb .*spec$$" $(PL)/step_loop1_*.tcl || { echo "nangate_plan_loop: not the top then mb, flattened once"; cat $(PL)/step_loop1_*.tcl; exit 1; }
	! grep -q "edit_module" $(PL)/step_loop1_*.tcl || { echo "nangate_plan_loop: edit_module in the re-place (it drops the pseudo models below)"; exit 1; }
	grep -q "^place_stray_cells -min_um 40.0 " $(PL)/step_loop1_*.tcl || { echo "nangate_plan_loop: no place_stray_cells"; exit 1; }
	LC_ALL=C sort $(PL)/plan.block_targets.tsv > $(PL)/targets.sorted
	printf 'mb\t*\t0.6000\t0.6900\nmb\tB1\t0.2500\t0.3000\ntop_m\tA\t0.3000\t0.5000\th=0.2\ntop_m\tB\t0.70\t0.50\ntop_m\tC\t0.20\t0.80\n' | cmp -s - $(PL)/targets.sorted || { echo "nangate_plan_loop: the plan's targets"; cat $(PL)/plan.block_targets.tsv; exit 1; }
	$(call PW_TNS,$(PL),-970.0)
	test `grep -c '"source": "loop"' $(PL)/kb/trials.jsonl` = 3 || { echo "nangate_plan_loop: the knowledge base has not the three kept moves"; exit 1; }
	$(call PW_SETUP,$(PL)_nostray,false)
	$(call PL_RUN,$(PL)_nostray,--no_strays) ; test $$rc = 0 || { echo "nangate_plan_loop: loop --no_strays failed"; cat $(PL)_nostray/loop.out; exit 1; }
	! grep -q place_stray_cells $(PL)_nostray/step_loop1_*.tcl || { echo "nangate_plan_loop: --no_strays ran place_stray_cells"; exit 1; }
	rm -rf $(PL)_v ; mkdir -p $(PL)_v/tile/workarea/synth
	cp plan_audit/flow.mk plan_audit/flow_tns.py $(PL)_v/ ; cp -r plan_audit/tile/. $(PL)_v/tile/
	printf 'photon: period 0.2500   WNS -0.5000   TNS -1000.00   100 violating endpoint(s) of 300\nSuccessfully completed.\n' > $(PL)_v/tile_run.lsf.out
	PATH=$(CURDIR)/plan_audit/bin:$$PATH python3 $(PLAN_PLACE) verify $(PL) --tile $(PL)_v/tile --base_from $(PL)_v/tile_run.lsf.out > $(PL)_v/verify.out 2>&1 || { cat $(PL)_v/verify.out; exit 1; }
	test ! -e $(PL)/verify/base -a -f $(PL)/verify/plan/verify.cmd || { echo "nangate_plan_loop: verify ran a base beside the tile's own run"; exit 1; }
	$(call PL_EXPECT,$(PL),verify: one run of make place place_opt sta)
	PATH=$(CURDIR)/plan_audit/bin:$$PATH python3 $(PLAN_PLACE) verify $(PL) --report > $(PL)_v/report.out 2>&1 || { cat $(PL)_v/report.out; exit 1; }
	$(call PL_EXPECT,$(PL),verify base: WNS -0.5  TNS -1000.0  violating 100)
	$(call PL_EXPECT,$(PL),(predicted +3.00%); the prediction had the sign right)
	@echo "nangate_plan_loop: all expected results"

# nangate_plan_verify: plan_place verify on nangate_plan_walk's plan.  The
# tile (plan_audit/tile) includes ../flow.mk, a stand-in for the kit whose
# sta prints a Photon summary from block A's target (plan_audit/flow_tns.py:
# TNS -1000 at the start, -990 at the walk's A 0.30); bsub (plan_audit/bin)
# runs the job at once.  Checks: no --tile, and no baseline targets (the walk's
# state predates targets_from), are refused; the sibling tiles have the
# Makefile's include made absolute, scripts/ copied, workarea/synth linked,
# each its own BLOCK_TARGETS and the session's ELECTRON; the report gives base
# -1000, plan -990, +1.00% through place_opt against +1.60% predicted, sign
# right, "better".  A plan that dissolves instances is refused.  Seconds.
PV = workarea/plan_verify
PV_PP = PATH=$(CURDIR)/plan_audit/bin:$$PATH python3 $(PLAN_PLACE) verify $(PW)
PV_EXPECT = grep -qF -- "$(1)" $(PW)/plan.log || { echo "nangate_plan_verify: expected \"$(1)\" in $(PW)/plan.log"; exit 1; }
nangate_plan_verify: nangate_plan_walk
	rm -rf $(PV) $(PW)/verify ; mkdir -p $(PV)/tile/workarea/synth
	cp plan_audit/flow.mk plan_audit/flow_tns.py $(PV)/ ; cp -r plan_audit/tile/. $(PV)/tile/
	$(PV_PP) > $(PV)/notile.out 2>&1 ; true
	grep -q "refused: verify needs --tile" $(PV)/notile.out || { echo "nangate_plan_verify: no --tile was not refused"; exit 1; }
	$(PV_PP) --tile $(PV)/tile > $(PV)/nobase.out 2>&1 ; true
	grep -q "refused: no targets to verify against" $(PV)/nobase.out || { echo "nangate_plan_verify: no baseline targets was not refused"; cat $(PV)/nobase.out; exit 1; }
	$(PV_PP) --tile $(PV)/tile --base_targets plan_audit/block_targets.tsv > $(PV)/verify.out 2>&1 || { cat $(PV)/verify.out; exit 1; }
	grep -qx "include $(CURDIR)/$(PV)/flow.mk" $(PW)/verify/plan/Makefile || { echo "nangate_plan_verify: the sibling's include is not absolute"; exit 1; }
	test -L $(PW)/verify/base/workarea/synth -a -f $(PW)/verify/plan/scripts/top_m_place.tcl || { echo "nangate_plan_verify: a sibling has no synthesis link or no scripts"; exit 1; }
	cmp -s plan_audit/block_targets.tsv $(PW)/verify/base/scripts/base.block_targets.tsv && cmp -s $(PW)/plan.block_targets.tsv $(PW)/verify/plan/scripts/plan.block_targets.tsv || { echo "nangate_plan_verify: a sibling has the wrong targets"; exit 1; }
	grep -q "ELECTRON=$(ELECTRON) " $(PW)/verify/plan/verify.cmd || { echo "nangate_plan_verify: the run does not use the session's electron"; cat $(PW)/verify/plan/verify.cmd; exit 1; }
	grep -q "place: BLOCK_TARGETS=$(CURDIR)/$(PW)/verify/plan/scripts/plan.block_targets.tsv" $(PW)/verify/plan/workarea/verify.*.lsf.out || { echo "nangate_plan_verify: make place did not get the plan's targets"; exit 1; }
	$(PV_PP) --report > $(PV)/report.out 2>&1 || { cat $(PV)/report.out; exit 1; }
	$(call PV_EXPECT,verify base: WNS -0.5  TNS -1000.0  violating 100)
	$(call PV_EXPECT,verify plan: WNS -0.5  TNS -990.0  violating 100)
	$(call PV_EXPECT,verify: the plan is better: TNS +1.00% through place_opt (predicted +1.60%); the prediction had the sign right)
	test -s $(PW)/verify/verify.report || { echo "nangate_plan_verify: no verify.report"; exit 1; }
	mkdir -p $(PV)/ug
	python3 -c "import json; s=json.load(open('$(PW)/state.json')); s['ungrouped']=[['top_m','me']]; s['dir']='$(CURDIR)/$(PV)/ug'; json.dump(s, open('$(PV)/ug/state.json','w'))"
	PATH=$(CURDIR)/plan_audit/bin:$$PATH python3 $(PLAN_PLACE) verify $(PV)/ug --tile $(PV)/tile --base_targets plan_audit/block_targets.tsv > $(PV)/ug.out 2>&1 ; true
	grep -q "refused: the plan dissolves instances (me in top_m)" $(PV)/ug.out || { echo "nangate_plan_verify: a plan with ungroups was not refused"; cat $(PV)/ug.out; exit 1; }
	@echo "nangate_plan_verify: all expected results"

# nangate_replace_auto: an incremental placement after a resynthesis.  The two
# lanes sharing a vedic_8x8 placed with --unshare and their state saved (ra0);
# then, each in a new session from that state, read_hier_state -replace auto
# and hier_place_all --keep_shapes -replace auto on:
#   same  the same netlist: nothing placed again, the DEF identical
#   swap  adder4 with one NAND2 become a NOR2, 27 cells as before -- a count
#         cannot see it; the fingerprint must: adder4 and its --unshare copy
#         placed again, and every cell outside their 8 instances unmoved
#   grow  adder4 with 6 buffers more, +21% area: over the 5% threshold, so
#         vedic_4x4 (and its copy) is placed again in its box, and nothing
#         outside its 8 instances moves
#   grow_old  the same, from a state stripped of fingerprints and areas, as
#         one written before them: warned, found by count, no climb
#   grow_list  the explicit list (-replace vedic_4x4,vedic_4x4__us1) still
#         works as it did: the top placed again with them
# Every outcome checked on the written DEFs (check_replace_auto.py) and the
# hash seed pinned, so "unmoved" is byte for byte.  About two minutes.
COMMA := ,
RA_RUN = sed -e "s\#@NET@\#$(2)\#g" -e "s\#@STATE@\#$(3)\#g" -e "s\#@REPLACE@\#$(4)\#g" -e "s\#@OUT@\#$(1)\#g" nangate_replace_auto_b.tcl > workarea/$(1).tcl ; \
  cd workarea ; PATH=/usr/bin:$$PATH PERL_HASH_SEED=0 PERL_PERTURB_KEYS=0 ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f $(1).tcl > $(1).log 2>&1
RA_EXPECT = grep -q "$(2)" workarea/$(1).log || { echo "nangate_replace_auto: expected \"$(2)\" in workarea/$(1).log"; exit 1; }
nangate_replace_auto:
	mkdir -p workarea
	egrep -v "\(\*" rtls/vedic/vedic.vg > workarea/vedic_filter.vg
	for m in swap grow; do awk -v mode=$$m -f replace_auto/variant.awk workarea/vedic_filter.vg > workarea/ra_vedic_$$m.vg; done
	cd workarea ; PATH=/usr/bin:$$PATH PERL_HASH_SEED=0 PERL_PERTURB_KEYS=0 ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../nangate_replace_auto.tcl > ra0.log 2>&1
	$(call RA_EXPECT,ra0,WR_HR_ST : 002 : 20 module floorplan(s) of two_lanes written to ra0.state.gz)
	$(call RA_RUN,ra_same,vedic_filter.vg,ra0.state.gz,auto)
	$(call RA_EXPECT,ra_same,RD_HR_ST : 016 : -replace auto: nothing changed since ra0.state.gz was written)
	$(call RA_EXPECT,ra_same,HR_PL_ALL : 016 : 0 module(s) placed)
	@for f in ra0 ra_same; do grep -h "PLACED\|FIXED" workarea/$$f.def | sort > workarea/$$f.placed; done
	@cmp -s workarea/ra0.placed workarea/ra_same.placed || { echo "nangate_replace_auto: same: an unchanged netlist did not load as it was saved"; exit 1; }
	$(call RA_RUN,ra_swap,ra_vedic_swap.vg,ra0.state.gz,auto)
	$(call RA_EXPECT,ra_swap,RD_HR_ST : 014 : -replace auto: adder4: other cells or blocks$(COMMA) 27 of its own as before)
	$(call RA_EXPECT,ra_swap,RD_HR_ST : 014 : -replace auto: adder4__us1: other cells or blocks)
	$(call RA_EXPECT,ra_swap,RD_HR_ST : 015 : -replace auto: 2 module(s) placed again automatically .* the top kept.$(COMMA) from 2 root(s): adder4 adder4__us1$$)
	$(call RA_EXPECT,ra_swap,HR_PL_ALL : 016 : 2 module(s) placed)
	$(call RA_EXPECT,ra_swap,LEGAL : 058 : checked: no overlaps)
	python3 check_replace_auto.py workarea/ra0.def workarea/ra_swap.def '^L[AB]/M/V[5-8]/A0/' --min_moved 9
	$(call RA_RUN,ra_grow,ra_vedic_grow.vg,ra0.state.gz,auto)
	$(call RA_EXPECT,ra_grow,RD_HR_ST : 014 : -replace auto: adder4: 27 -> 33 cells of its own)
	$(call RA_EXPECT,ra_grow,RD_HR_ST : 014 : -replace auto: vedic_4x4: the cell area of its block adder4 moved +21.4%)
	$(call RA_EXPECT,ra_grow,RD_HR_ST : 014 : -replace auto: vedic_4x4__us1: the cell area of its block adder4__us1 moved)
	$(call RA_EXPECT,ra_grow,RD_HR_ST : 015 : -replace auto: 10 module(s) placed again automatically (2 changed$(COMMA) 2 added for their blocks' area$(COMMA) 6 under them; the top kept)$(COMMA) from 2 root(s): vedic_4x4 vedic_4x4__us1$$)
	$(call RA_EXPECT,ra_grow,HR_PL_ALL : 016 : 10 module(s) placed)
	$(call RA_EXPECT,ra_grow,LEGAL : 058 : checked: no overlaps)
	python3 check_replace_auto.py workarea/ra0.def workarea/ra_grow.def '^L[AB]/M/V[5-8]/' --min_moved 1000
	cd workarea ; perl ../replace_auto/strip_state.pl ra0.state.gz ra0_old.state.gz
	$(call RA_RUN,ra_grow_old,ra_vedic_grow.vg,ra0_old.state.gz,auto)
	$(call RA_EXPECT,ra_grow_old,WARN-RD_HR_ST : 011 : ra0_old.state.gz holds no cell fingerprints)
	$(call RA_EXPECT,ra_grow_old,WARN-RD_HR_ST : 012 : ra0_old.state.gz holds no cell areas)
	$(call RA_EXPECT,ra_grow_old,RD_HR_ST : 015 : -replace auto: 2 module(s) placed again automatically .*from 2 root(s): adder4 adder4__us1$$)
	python3 check_replace_auto.py workarea/ra0.def workarea/ra_grow_old.def '^L[AB]/M/V[5-8]/A0/' --min_moved 100
	$(call RA_RUN,ra_grow_list,ra_vedic_grow.vg,ra0.state.gz,vedic_4x4$(COMMA)vedic_4x4__us1)
	$(call RA_EXPECT,ra_grow_list,RD_HR_ST : 008 : 2 module(s) changed since ra0.state.gz was written are placed again)
	$(call RA_EXPECT,ra_grow_list,HR_PL_ALL : 016 : 11 module(s) placed)
	@! grep -q "ERR-" workarea/ra_grow_list.log || { echo "nangate_replace_auto: grow_list: an explicit -replace list was refused"; exit 1; }
	@echo "nangate_replace_auto: all expected results"

# nangate_jobs: hier_place_all -jobs 4 against the same walk one module at a
# time, each in its own session with the Perl hash seed pinned, on the two
# lane modules sharing a vedic_8x8 -- with --unshare (every subtree can go to
# a worker) and without (the shared module's parents stay in the main
# process).  Fails unless the DEFs are the same line for line, sorted, and
# the workers were used.
nangate_jobs:
	mkdir -p workarea
	egrep -v "\(\*" rtls/vedic/vedic.vg > workarea/vedic_filter.vg
	@for j in 1 4; do \
	  sed "s/JOBS/$$j/g" nangate_jobs.tcl > workarea/jobs$$j.tcl; \
	  sed "s/JOBS/$$j/g; s/ --unshare//; s/jobs$$j.def/share$$j.def/" nangate_jobs.tcl > workarea/share$$j.tcl; \
	done
	cd workarea ; for t in jobs1 jobs4 share1 share4; do PATH=/usr/bin:$$PATH PERL_HASH_SEED=0 PERL_PERTURB_KEYS=0 ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f $$t.tcl > $$t.log 2>&1 || exit 1; done
	@grep -q "HR_PL_ALL : 077 : -jobs 4: 7 subtree(s) to workers" workarea/jobs4.log || { echo "nangate_jobs: the --unshare run did not use its workers"; exit 1; }
	@grep -q "HR_PL_ALL : 077 : -jobs 4: 5 subtree(s) to workers" workarea/share4.log || { echo "nangate_jobs: the shared run did not use its workers"; exit 1; }
	@! grep -q "HR_PL_ALL : 078" workarea/jobs4.log workarea/share4.log || { echo "nangate_jobs: a worker failed"; exit 1; }
	@for t in jobs share; do \
	  sort workarea/$${t}1.def > workarea/$${t}1.sorted; sort workarea/$${t}4.def > workarea/$${t}4.sorted; \
	  cmp -s workarea/$${t}1.sorted workarea/$${t}4.sorted || { echo "nangate_jobs: $$t: -jobs 4 placed differently from one at a time"; exit 1; }; \
	done
	@grep -q "20 module(s) placed" workarea/jobs4.log && grep -q "12 module(s) placed" workarea/share4.log || { echo "nangate_jobs: not every module was placed"; exit 1; }
	@echo "nangate_jobs: all expected results"

# nangate_ungroup: adder12 dissolved into vedic_8x8 (four copies) for
# placement.  The netlist must not change (same_netlist.py on the timing graphs
# before and after), vedic_8x8's remaining blocks move rigidly and its new own
# cells freely, nothing outside it moves, the rigid hier2flat gives what a full
# one gives, and legalize_flat finds no overlap.
UG_EXPECT = grep -q "$(1)" workarea/ungroup.log || { echo "nangate_ungroup: expected \"$(1)\" in workarea/ungroup.log"; exit 1; }
# Mirrored children: one module placed four times, three of its instances
# mirrored (FN, FS, S) with set_hier_orient.  Fails unless hier2flat reflects
# each mirrored child's cells inside its box and leaves the rest alone
# (check_mirror.py), a rotation is refused, and putting them back to N gives the
# first placement again, every component the same.
MR_EXPECT = grep -q "$(1)" workarea/mirror.log || { echo "nangate_mirror: expected \"$(1)\" in workarea/mirror.log"; exit 1; }
nangate_mirror:
	mkdir -p workarea
	egrep -v "\(\*" rtls/vedic/vedic.vg > workarea/vedic_filter.vg
	cd workarea ; PATH=/usr/bin:$$PATH PERL_HASH_SEED=0 PERL_PERTURB_KEYS=0 ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../nangate_mirror.tcl > mirror.log 2>&1
	$(call MR_EXPECT,V10 in vedic_16x16 is FN)
	$(call MR_EXPECT,SET_HR_OR : 001 : -orient 'E')
	python3 check_mirror.py workarea/mirror0.def workarea/mirror1.def V10=FN V11=FS V12=S
	grep -h "PLACED\|FIXED" workarea/mirror0.def | sort > workarea/mirror0.placed ; grep -h "PLACED\|FIXED" workarea/mirror2.def | sort > workarea/mirror2.placed
	@cmp -s workarea/mirror0.placed workarea/mirror2.placed || { echo "nangate_mirror: back at N the placement differs from the first"; exit 1; }
	cd workarea ; PATH=/usr/bin:$$PATH PERL_HASH_SEED=0 PERL_PERTURB_KEYS=0 ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../nangate_mirror_spec.tcl > mirror_spec.log 2>&1
	@grep -q "vedic_16x16 arranged by the floorplan spec: 7 block(s)" workarea/mirror_spec.log || { echo "nangate_mirror: the spec with orientations was not used"; exit 1; }
	@grep -q "INFO-ALG-LEGAL : 058 : checked: no overlaps" workarea/mirror_spec.log || { echo "nangate_mirror: the mirrored placement did not legalize"; exit 1; }
	python3 check_mirror.py --pair workarea/mirror_spec.def V10 V11=FS V12=S V9=FN
	python3 check_mirror.py --pair workarea/mirror_d0.def V10 V11=FS V12=S V9=FN
	python3 check_mirror.py --pair workarea/mirror_only.def V10 V11=FS V12=S V9=FN
	@grep -q "HIER2FLAT : 009 : 3596 cell(s) moved with their block" workarea/mirror_spec.log || { echo "nangate_mirror: the -only re-place did not take the rigid hier2flat"; exit 1; }
	grep -h "PLACED\|FIXED" workarea/mirror_only.def | sort > workarea/mirror_only.placed ; grep -h "PLACED\|FIXED" workarea/mirror_only_full.def | sort > workarea/mirror_only_full.placed
	@cmp -s workarea/mirror_only.placed workarea/mirror_only_full.placed || { echo "nangate_mirror: the rigid shift under mirrored instances differs from a full hier2flat"; exit 1; }
	cd workarea ; PATH=/usr/bin:$$PATH PERL_HASH_SEED=0 PERL_PERTURB_KEYS=0 ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../nangate_mirror_state.tcl > mirror_state.log 2>&1
	grep -h "PLACED\|FIXED" workarea/mirror_state.def | sort > workarea/mirror_state.placed
	@cmp -s workarea/mirror_only_full.placed workarea/mirror_state.placed || { echo "nangate_mirror: read_hier_state did not give back the mirrored placement"; exit 1; }
	@echo "nangate_mirror: all expected results"

nangate_ungroup:
	mkdir -p workarea
	egrep -v "\(\*" rtls/vedic/vedic.vg > workarea/vedic_filter.vg
	cd workarea ; PATH=/usr/bin:$$PATH ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../nangate_ungroup.tcl > ungroup.log 2>&1
	$(call UG_EXPECT,UNGROUP : 006 : 2 instance(s) dissolved into vedic_8x8)
	$(call UG_EXPECT,8 instance path(s))
	$(call UG_EXPECT,INFO-ALG-LEGAL : 058 : checked: no overlaps)
	python3 same_netlist.py workarea/ug0.sgraph workarea/ug1.sgraph
	@for f in vedic_8x8.pseudo.nodefile vedic_8x8.cells.nodefile; do \
	  awk '$$3=="INST" && !/TYPE=block/ && ($$4>5 || $$5>5) {n++} END {if (n) {print "nangate_ungroup: " n " cell(s) in '"$$f"' are not cell-sized"; exit 1}}' workarea/$$f || exit 1; \
	done
	@grep -q "A[45]/" workarea/vedic_8x8.cells.nodefile || { echo "nangate_ungroup: the cell pass did not place the dissolved cells"; exit 1; }
	python3 check_rigid.py --free A4,A5 workarea/ug0.def workarea/ug1.def V9 V10 V11 V12
	grep -h "PLACED\|FIXED" workarea/ug1.def | sort > workarea/ug1.placed ; grep -h "PLACED\|FIXED" workarea/ug2.def | sort > workarea/ug2.placed
	@cmp -s workarea/ug1.placed workarea/ug2.placed || { echo "nangate_ungroup: the rigid hier2flat differs from a full one"; exit 1; }
	$(call UG_EXPECT,UNGROUP : 006 : 1 instance(s) dissolved into vedic_16x16)
	@! grep -q "HR_PL_ALL : 031" workarea/ungroup.log || { echo "nangate_ungroup: the top was sized for no die after an ungroup (031)"; exit 1; }
	python3 same_netlist.py workarea/ug0.sgraph workarea/ug3.sgraph
	python3 check_rigid.py --free A3 workarea/ug2.def workarea/ug3.def
	@echo "nangate_ungroup: all expected results"

# nangate_fixed_fp: vedic_16x16 in a floorplan given rather than made -- two hard macros
# (fixed_fp/testram.lef) and three pins held where fixed_fp/fixed_fp.nodes puts them, one macro
# mirrored (ORIENT=FN), a corner of the die blocked (set_placement_blockage, as an L-shaped die's
# notch is), and the blocks laid out around them toward nangate_legalize_blocks's targets.  Fails
# unless the budget leaves the macro fields and the blockage out, the top's blocks are laid out
# around them with under 1% of their area overlapping, legalize_flat and write_sgraph hold the
# blockage, and in the DEFs the macros and pins are exactly where they were held -- and, legalized,
# no cell reaches into the blockage or a macro.
FF_EXPECT = grep -q "$(1)" workarea/fixed_fp.log || { echo "nangate_fixed_fp: expected \"$(1)\" in workarea/fixed_fp.log"; exit 1; }
nangate_fixed_fp:
	mkdir -p workarea
	awk '/^module vedic_16x16/{f=1} f && /^endmodule/{print "  TESTRAM ram0 (.A(a[0]));"; print "  TESTRAM ram1 (.A(b[0]));"; f=0} {print}' rtls/vedic/vedic.vg | egrep -v "\(\*" > workarea/vedic_fixed.vg
	cd workarea ; PATH=/usr/bin:$$PATH ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../nangate_fixed_fp.tcl > fixed_fp.log 2>&1
	$(call FF_EXPECT,ST_PL_BLK : 003 : placement blockage 98.0000 47.0000 110.0000 63.0000)
	$(call FF_EXPECT,RD_PS_ND : 005 : placed 2 instance(s) and 3 port(s) of vedic_16x16)
	$(call FF_EXPECT,RD_PS_ND : 018 : 2 instance(s) took the orient)
	$(call FF_EXPECT,HR_PL_ALL : 030 : .* less 373 um2 of fixed macro fields and placement blockage)
	$(call FF_EXPECT,vedic_16x16 laid out toward its block targets: .* around 2 fixed macro field(s) and blockage(s), 373 um2)
	$(call FF_EXPECT,INFO-ALG-LEGAL : 062 : 1 placement blockage(s) held)
	$(call FF_EXPECT,INFO-ALG-LEGAL : 058 : checked: no overlaps)
	$(call FF_EXPECT,INFO-SPK-WR_SG : 004 : 1 placement blockage(s) written as BLOCKAGE)
	@grep "vedic_16x16 laid out toward its block targets" workarea/fixed_fp.log | grep -o "[0-9.]*% of block area" | awk '{if ($$1 + 0 > 1.0) {print "nangate_fixed_fp: the top level blocks overlap by " $$1 " of their area, more than 1%"; exit 1}}'
	python3 check_fixed_fp.py fixed_fp/fixed_fp.nodes workarea/ff.def 98 47 110 63 --held_only
	python3 check_fixed_fp.py fixed_fp/fixed_fp.nodes workarea/ff.legal.def 98 47 110 63
	@! grep "invalid option" workarea/fixed_fp.log || { echo "nangate_fixed_fp: an -args value (--array,4 or the top's --keepout) was reported as an invalid option"; exit 1; }
	@echo "nangate_fixed_fp: all expected results"

# nangate_hp_args: -args with a value that starts with a dash.  hier_place and
# hier_place_cells read each option's value without stepping past it, so the
# value was parsed again as an option: hier_place_all's -args --keepout,... for
# a top with a placement blockage printed "invalid option" (and --array,4 did,
# once per module), and -args --keep or --write_only switched that on in the
# command itself instead of passing it to the placer.  The placer here is
# hp_args/echo_placer, which prints what it was given.  Fails unless nothing is
# reported invalid, the placer gets the keepout and both switch-like values,
# and the graph files are deleted as they are when --keep was not given.
HA_EXPECT = grep -q -- "$(1)" workarea/hp_args.log || { echo "nangate_hp_args: expected \"$(1)\" in workarea/hp_args.log"; exit 1; }
nangate_hp_args:
	mkdir -p workarea
	egrep -v "\(\*" rtls/vedic/vedic.vg > workarea/vedic_filter.vg
	rm -f workarea/vedic_16x16.cells.nodefile workarea/vedic_16x16.cells.txt workarea/vedic_16x16.pseudo.nodefile workarea/vedic_16x16.pseudo.txt
	cd workarea ; PATH=/usr/bin:$$PATH ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../nangate_hp_args.tcl > hp_args.log 2>&1
	@! grep "invalid option" workarea/hp_args.log || { echo "nangate_hp_args: an -args value was reported as an invalid option"; exit 1; }
	$(call HA_EXPECT,^echo_placer: vedic_16x16.cells.nodefile .* --save vedic_16x16.cells.placed.nodefile --keepout 98 47 110 63$$)
	$(call HA_EXPECT,^echo_placer: vedic_16x16.cells.nodefile .* --write_only$$)
	$(call HA_EXPECT,^echo_placer: vedic_16x16.cells.nodefile .* --keep$$)
	$(call HA_EXPECT,^echo_placer: vedic_16x16.pseudo.nodefile vedic_16x16.pseudo.txt --kinds INST PORT --write_only --batch 5)
	$(call HA_EXPECT,^echo_placer: vedic_16x16.pseudo.nodefile vedic_16x16.pseudo.txt --kinds INST PORT --keep --batch 5)
	@! grep -q "write_only given" workarea/hp_args.log || { echo "nangate_hp_args: -args --write_only stopped the command itself"; exit 1; }
	@test ! -e workarea/vedic_16x16.cells.nodefile -a ! -e workarea/vedic_16x16.pseudo.txt || { echo "nangate_hp_args: -args --keep kept the graph files"; exit 1; }
	@echo "nangate_hp_args: all expected results"

# nangate_l_die: a rectilinear die read from a DEF.  nangate_fixed_fp's legalized placement with
# its DIEAREA rewritten as the outline -- the die less the notch it blocked by hand -- and forty
# cells moved into the notch.  Fails unless read_def makes the notch a placement blockage itself,
# its pins land on the netlist's ports (read_def --pins used to keep them unplaced, once per pin
# "multiple definition"), a set_placement_blockage for the same notch is not added again,
# legalize_flat holds it and moves the forty out (no component reaches into it, the macros and
# pins stay where they were held), and write_def gives the eight-corner outline back.  The forty
# are standard cells only: write_def's component order is Perl's hash order, and a macro among
# the first forty was put in the notch and then, rightly, held there.
LD_EXPECT = grep -q "$(1)" workarea/l_die.log || { echo "nangate_l_die: expected \"$(1)\" in workarea/l_die.log"; exit 1; }
nangate_l_die: nangate_fixed_fp
	awk 'BEGIN{n=0} /^DIEAREA/{print "DIEAREA ( 0 0 ) ( 440000 0 ) ( 440000 188000 ) ( 392000 188000 ) ( 392000 252000 ) ( 440000 252000 ) ( 440000 440000 ) ( 0 440000 ) ;"; next} \
	  /^- / {m = $$3} /\+ PLACED/ && m != "TESTRAM" && n < 40 {sub(/\( [0-9]+ [0-9]+ \)/, "( " 396000 + (n % 4) * 8000 " " 196000 + int(n / 4) * 5600 " )"); n++} {print}' workarea/ff.legal.def > workarea/l_die.def
	cd workarea ; PATH=/usr/bin:$$PATH ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../nangate_l_die.tcl > l_die.log 2>&1
	$(call LD_EXPECT,INFO-PAR-DEF : 043 : the die is rectilinear (8 corners))
	$(call LD_EXPECT,INFO-PAR-DEF : 047 : 64 of the DEF's pins placed ports the netlist already had)
	$(call LD_EXPECT,INFO-PAR-DEF : 044 : the die's notch 98.0000 47.0000 110.0000 63.0000 (192.0 um2) is a placement blockage)
	$(call LD_EXPECT,ST_PL_BLK : 007 : 98.0000 47.0000 110.0000 63.0000 is inside a placement blockage already)
	$(call LD_EXPECT,ST_PL_BLK : 005 : 1 placement blockage(s))
	$(call LD_EXPECT,INFO-ALG-LEGAL : 062 : 1 placement blockage(s) held)
	grep -q "^DIEAREA ( 0 0 ) ( 440000 0 ) ( 440000 188000 ) ( 392000 188000 ) ( 392000 252000 ) ( 440000 252000 ) ( 440000 440000 ) ( 0 440000 ) ;" workarea/l_die.legal.def || { echo "nangate_l_die: write_def did not give the outline back"; exit 1; }
	python3 check_fixed_fp.py fixed_fp/fixed_fp.nodes workarea/l_die.legal.def 98 47 110 63
	@echo "nangate_l_die: all expected results"

# nangate_legal_keepout: legalize_flat beside a keep-out.  Two cases on nangate_fixed_fp's
# legalized placement (legal_keepout/*.tcl): a placement blockage 104 um wide and 23 rows tall
# with a 6 um strip free at one end and 300 cells moved into it, and the two macros moved to the
# middle of the die with a 100-site, 3-row halo -- a keep-out 48 um wide -- and 400 cells moved
# into that.  legalize_flat used to send cells along their row to the far side of the keep-out
# (104 um on the first, 59 um on the second) when the near side's density column was full, and
# on the first left 231 cells inside it, 181 overlapping, for want of a row within -rows.  The
# released tools are the control and fail both.  Checked from the written DEF (check_keepout.py,
# integer DBU): no cell in a keep-out, no two cells overlapping, none moved further than 50 um.
LK_RUN = cd workarea/lk && PATH=/usr/bin:$$PATH ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../../legal_keepout/$(1).tcl > $(1).log 2>&1
LK_MOVE = awk -v N=$(1) -v X0=$(2) -v X1=$(3) -v Y0=$(4) -v SX=$(5) -v SY=$(6) '/^- / {m = $$3} /\+ PLACED/ && m != "TESTRAM" && n < N { nx = int((X1 - X0) / SX); sub(/\( [0-9]+ [0-9]+ \)/, "( " X0 + (n % nx) * SX " " Y0 + int(n / nx) * SY " )"); n++ } {print}'
nangate_legal_keepout: nangate_fixed_fp
	mkdir -p workarea/lk
	$(call LK_MOVE,300,8000,400000,170000,8000,5600) workarea/ff.legal.def > workarea/lk/band.def
	awk '/^- ram[01] /{r=1} r && /PLACED/ {sub(/\( 7600 /, "( 180000 "); r=0} {print}' workarea/ff.legal.def | $(call LK_MOVE,400,110000,290000,172000,3200,2800) > workarea/lk/halo.def
	$(call LK_RUN,band)
	$(call LK_RUN,halo)
	! grep -q "LEGAL : 013" workarea/lk/band.log || { echo "nangate_legal_keepout: cells found no row beside the blockage (013)"; exit 1; }
	grep -q "INFO-ALG-LEGAL : 058 : checked: no overlaps" workarea/lk/band.log || { echo "nangate_legal_keepout: band not legal"; exit 1; }
	grep -q "INFO-ALG-LEGAL : 058 : checked: no overlaps" workarea/lk/halo.log || { echo "nangate_legal_keepout: halo not legal"; exit 1; }
	grep -q "INFO-ALG-LEGAL : 065 : .* searched again in 2D" workarea/lk/band.log || { echo "nangate_legal_keepout: no far choice searched again (065)"; exit 1; }
	python3 check_keepout.py workarea/lk/band.legal.def --ref workarea/lk/band.def --blockage 0 40 104 72 --max_disp 50
	python3 check_keepout.py workarea/lk/halo.legal.def --ref workarea/lk/halo.def --halo 100 3 --max_disp 50
	@echo "nangate_legal_keepout: all expected results"

# nangate_legal_obstacles: legalize_flat on rows cut by many small fixed obstacles, as boundary
# and tap cells cut a block's rows.  legal_obstacles/gen.py writes 3000 rows, each closed at both
# ends by a FIXED two-site cell and with a FIXED tap every 4 sites -- 238,500 obstacles -- and
# 40,000 cells scattered off the rows.  legalize_flat used to test every obstacle against every
# row, twice (cutting the rows into segments, and the self-check): rows x obstacles, 6053 s of a
# 7183 s run on a block with 441,684 of them.  Now each obstacle is bisected into the rows it
# spans, with the same answer byte for byte.  Fails unless the row cutting phase (052) takes at
# most 5 s -- the released tools take far longer -- and check_obs.py finds, in integer DBU from
# the DEFs, every component on a row and its site grid, every FIXED one where it was held, and
# no overlaps.
nangate_legal_obstacles:
	mkdir -p workarea/lo
	python3 legal_obstacles/gen.py workarea/lo 3000 316 4 40000
	cd workarea/lo && PATH=/usr/bin:$$PATH $(ELECTRON)/electron --nogui --cleanlog --nolog -f ../../legal_obstacles/legal_obs.tcl > legal_obs.log 2>&1
	grep -q "INFO-ALG-LEGAL : 007 : 40000 movable CORE cell(s), 238500 obstacle(s) held" workarea/lo/legal_obs.log || { echo "nangate_legal_obstacles: the obstacles were not held, see workarea/lo/legal_obs.log"; exit 1; }
	grep -q "INFO-ALG-LEGAL : 058 : checked: no overlaps among 40000 cell(s) and 238500 obstacle(s)" workarea/lo/legal_obs.log || { echo "nangate_legal_obstacles: the self-check did not pass"; exit 1; }
	! grep -E "LEGAL : 01[36]" workarea/lo/legal_obs.log || { echo "nangate_legal_obstacles: cells found no row"; exit 1; }
	@t=$$(grep -o "052 : rows, and the cells taller than one row, took [0-9]* s" workarea/lo/legal_obs.log | grep -o "[0-9]* s$$" | grep -o "[0-9]*"); \
	  test -n "$$t" -a "$$t" -le 5 || { echo "nangate_legal_obstacles: cutting the rows around the obstacles took $$t s, more than 5 s"; exit 1; }
	python3 legal_obstacles/check_obs.py workarea/lo/legal_obs.legal.def workarea/lo/legal_obs.def
	@echo "nangate_legal_obstacles: $$(grep -o 'cells taller than one row, took [0-9]* s' workarea/lo/legal_obs.log | grep -o '[0-9]* s$$') to cut the rows around 238500 obstacles; legal"

# nangate_macro_halo: set_macro_halo honoured by hier_place_all.  nangate_fixed_fp's floorplan with
# a 4-site, 1-row halo set before hier_place_all: the top's blocks go around the halos (rounded
# out to the row pairs they are laid on) and its cell pass keeps out of them (113).  The released
# tools are the control: they laid out blocks and cells against the bare macros and 18 cells sat
# in a halo until legalize_flat moved them.  Checked from the written DEFs (check_keepout.py):
# no cell in a halo straight after hier_place_all, and after legalize_flat none and no overlap.
nangate_macro_halo:
	mkdir -p workarea
	awk '/^module vedic_16x16/{f=1} f && /^endmodule/{print "  TESTRAM ram0 (.A(a[0]));"; print "  TESTRAM ram1 (.A(b[0]));"; f=0} {print}' rtls/vedic/vedic.vg | egrep -v "\(\*" > workarea/vedic_fixed.vg
	cd workarea ; PATH=/usr/bin:$$PATH ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../nangate_macro_halo.tcl > macro_halo.log 2>&1
	grep -q "INFO-TST-HR_PL_ALL : 113 : vedic_16x16: 2 macro halo(s) kept out of the cell pass" workarea/macro_halo.log || { echo "nangate_macro_halo: the cell pass was not given the halos (113)"; exit 1; }
	grep -q "INFO-ALG-LEGAL : 058 : checked: no overlaps" workarea/macro_halo.log || { echo "nangate_macro_halo: not legal"; exit 1; }
	python3 check_keepout.py workarea/mh.def --halo 4 1 --no_overlap_check
	python3 check_keepout.py workarea/mh.legal.def --halo 4 1 --ref workarea/mh.def
	@echo "nangate_macro_halo: all expected results"

# nangate_fp_def: read_floorplan_def, a netlist placed inside another tool's floorplan DEF (see
# nangate_fp_def.tcl).  Fails unless it takes the L's notch as blockage, the DEF's rows of the one
# site (FS first, decoys left out), dissolves the block holding w1/ram1 so both macros are held,
# takes the five unconnected FILLCELLs the netlist has out of it before placing (a tool that writes
# its taps into the netlist), puts all 45 physical cells back FIXED where the DEF has them, and
# delete_physical_cells finds exactly those 45 and takes them out -- and, legalized, the macros and
# pins are where the DEF put them and no cell reaches into the notch, a macro or a tap.
FD_EXPECT = grep -q "$(1)" workarea/fp_def.log || { echo "nangate_fp_def: expected \"$(1)\" in workarea/fp_def.log"; exit 1; }
nangate_fp_def: nangate_fixed_fp
	sed -e 's/^  TESTRAM ram1 (.A(b\[0\]));/  ramwrap w1 (.A(b[0]));\n  FILLCELL_X1 ntap_0 ( );\n  FILLCELL_X1 ntap_1 ( );\n  FILLCELL_X1 ntap_2 ( );\n  FILLCELL_X1 ntap_3 ( );\n  FILLCELL_X1 ntap_4 ( );/' workarea/vedic_fixed.vg > workarea/vedic_fpdef.vg
	printf 'module ramwrap ( A );\n  input A;\n  TESTRAM ram1 (.A(A));\nendmodule\n' >> workarea/vedic_fpdef.vg
	awk '/^DIEAREA/{print "DIEAREA ( 0 0 ) ( 440000 0 ) ( 440000 188000 ) ( 392000 188000 ) ( 392000 252000 ) ( 440000 252000 ) ( 440000 440000 ) ( 0 440000 ) ;"; next} \
	  /^ROW /{o=$$6; $$6=(o=="N")?"FS":"N"; print; if ($$2 ~ /_[0-9]*[02468]$$/) print "ROW DECOY_" $$2 " decoy_site 0 " $$5+2800 " N DO 578 BY 1 STEP 760 0 ;"; next} \
	  /^- ram1 TESTRAM/{print "- w1/ram1 TESTRAM"; fix=1; next} /^- ram0 TESTRAM/{print; fix=1; next} \
	  fix && /PLACED/{sub(/PLACED/, "FIXED"); fix=0} \
	  /^END COMPONENTS/{for (k=0; k<40; k++) print "- tap_" k " FILLCELL_X1 + FIXED ( 200000 " k*2*5600 " ) FS ;"; \
	                    for (k=0; k<5; k++) print "- ntap_" k " FILLCELL_X1 + FIXED ( 240000 " k*2*5600 " ) FS ;"} {print}' workarea/ff.legal.def > workarea/fp_in.def
	cd workarea ; PATH=/usr/bin:$$PATH ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../nangate_fp_def.tcl > fp_def.log 2>&1
	$(call FD_EXPECT,INFO-PAR-DEF : 044 : the die's notch 98.0000 47.0000 110.0000 63.0000)
	$(call FD_EXPECT,INFO-PAR-RD_FP_DEF : 013 : rows: the DEF's 78 of site NCSU_FreePDK_45nm (39 of decoy_site left out))
	$(call FD_EXPECT,INFO-PAR-RD_FP_DEF : 018 : block w1 dissolved into vedic_16x16)
	$(call FD_EXPECT,INFO-PAR-RD_FP_DEF : 020 : 2 macro(s) held)
	$(call FD_EXPECT,INFO-PAR-RD_FP_DEF : 026 : 5 FIXED cell(s) with no signal pin (endcaps, well taps) taken out of the netlist)
	$(call FD_EXPECT,INFO-PAR-RD_FP_DEF : 022 : 45 FIXED physical cell(s))
	$(call FD_EXPECT,INFO-PAR-RD_FP_DEF : 009 : 45 physical-only cell(s) added FIXED)
	$(call FD_EXPECT,INFO-ALG-DL_PH_CL : 002 : 45 physical-only cell(s) found: 45 FILLCELL_X1)
	$(call FD_EXPECT,INFO-ALG-DL_PH_CL : 002 : 45 physical-only cell(s) deleted)
	$(call FD_EXPECT,INFO-ALG-LEGAL : 058 : checked: no overlaps)
	grep -q "^ROW CORE_ROW_0 NCSU_FreePDK_45nm 0 0 FS " workarea/fp_def.legal.def || { echo "nangate_fp_def: the rows are not the DEF's"; exit 1; }
	test $$(grep -c "^- n*tap_[0-9]* FILLCELL_X1" workarea/fp_def.legal.def) -eq 45 || { echo "nangate_fp_def: the 45 physical cells are not in the legal DEF"; exit 1; }
	test $$(grep -c "^- n*tap_" workarea/fp_def.notaps.def) -eq 0 || { echo "nangate_fp_def: delete_physical_cells left some"; exit 1; }
	grep -q "^- w1/ram1 TESTRAM" workarea/fp_def.legal.def || { echo "nangate_fp_def: w1/ram1 lost its name"; exit 1; }
	python3 check_fp_def.py workarea/fp_in.def workarea/fp_def.legal.def 98 47 110 63
	@echo "nangate_fp_def: all expected results"

# nangate_stray_cells: place_stray_cells, between hier_place_all and
# legalize_flat, moves a combinational cell that sits -min_um or more from
# where its nets want it back onto their route, before anything buffers
# around it.  Two designs, each judged from the written DEF by
# stray/check_stray.py (the optimal region from the DEF, not the session):
#   vedic   vedic_16x16 as nangate_recurse_qp places it, once with
#           place_stray_cells -min_um 5 and once without (the control): the
#           placer's own strays (59, the worst 44 um) are on route after it,
#           and the legalized DEF has fewer strays and less wire than the
#           control's, with no overlaps
#   asg     the feedthrough assign buffers merge_assign_nets keeps: one of
#           them and an inverter put in the die's far corner, then moved
#           back; both on route after legalize_flat.  Also proves
#           set_instance_location places an instance (it refused all).
ST_LEF = library/NangateOpenCellLibrary_PDKv1_2_v2008_10.lef
ST_RUN = cd workarea/stray && PATH=/usr/bin:$$PATH ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f $(1).tcl > $(1).log 2>&1
ST_EXPECT = grep -qF -- "$(2)" workarea/stray/$(1).log || { echo "nangate_stray_cells: expected \"$(2)\" in workarea/stray/$(1).log"; exit 1; }
ST_CHK = cd workarea/stray && python3 ../../stray/check_stray.py $(1).def ../../$(ST_LEF) $(2) > $(1).chk
nangate_stray_cells:
	mkdir -p workarea/stray && find workarea/stray -mindepth 1 -maxdepth 1 ! -name ".nfs*" -exec rm -rf {} +
	egrep -v "\(\*" rtls/vedic/vedic.vg > workarea/vedic_filter.vg
	sed 's/@TAG@/fix/; s/@STRAY@/place_stray_cells -min_um 5 -report fix.stray.tsv/' stray/vedic.tcl > workarea/stray/fix.tcl
	sed 's/@TAG@/ctl/; s/@STRAY@//' stray/vedic.tcl > workarea/stray/ctl.tcl
	sed 's/@FAR@/118000/g' stray/assigns.tcl > workarea/stray/asg.tcl
	$(call ST_RUN,fix)
	$(call ST_RUN,ctl)
	$(call ST_RUN,asg)
	$(call ST_EXPECT,fix,INFO-ALG-PL_STRAY : 005 : 59 of 3617 movable cell(s) 5 um or more off route)
	$(call ST_EXPECT,fix,INFO-ALG-PL_STRAY : 010 : still 5 um or more off route: 0 cell(s), 59 before)
	$(call ST_EXPECT,fix,A3/_165_ (XOR2_X1) 43.9 um off route)
	[ "$$(wc -l < workarea/stray/fix.stray.tsv)" = 60 ] || { echo "nangate_stray_cells: fix.stray.tsv should list 59 cells"; exit 1; }
	$(call ST_CHK,fix.hier,--min_um 5)
	$(call ST_CHK,fix,--min_um 5)
	$(call ST_CHK,ctl.hier,--min_um 5)
	[ "$$(cut -d" " -f10 workarea/stray/fix.hier.chk)" = "$$(cut -d" " -f10 workarea/stray/ctl.hier.chk)" ] || { echo "nangate_stray_cells: the two vedic placements differ before place_stray_cells"; exit 1; }
	$(call ST_CHK,fix.legal,--min_um 5)
	$(call ST_CHK,ctl.legal,--min_um 5)
	grep -q "^strays 59 " workarea/stray/fix.hier.chk && grep -q "^strays 0 " workarea/stray/fix.chk || { cat workarea/stray/fix.hier.chk workarea/stray/fix.chk; echo "nangate_stray_cells: want 59 strays before and 0 after, from the DEFs"; exit 1; }
	python3 stray/compare.py workarea/stray/fix.legal.chk workarea/stray/ctl.legal.chk
	$(call ST_EXPECT,asg,INFO-ALG-PL_STRAY : 005 : 2 of 16 movable cell(s) 10 um or more off route (0.1 mm off in all); assign buffers: 1 of 6)
	$(call ST_EXPECT,asg,INFO-ALG-PL_STRAY : 010 : still 10 um or more off route: 0 cell(s), 2 before (assign buffers 0))
	$(call ST_CHK,asg_far,--min_um 10 --cell u1/bt_assign_buf_2 --cell u0/g2)
	$(call ST_CHK,asg_back.legal,--min_um 10 --cell u1/bt_assign_buf_2 --cell u0/g2)
	grep -q "^strays 2 assign 1 " workarea/stray/asg_far.chk && grep -q "^strays 0 assign 0 .* overlaps 0 " workarea/stray/asg_back.legal.chk || { cat workarea/stray/asg_far.chk workarea/stray/asg_back.legal.chk; echo "nangate_stray_cells: the far-corner cells were not put back on route"; exit 1; }
	@echo "nangate_stray_cells: all expected results"

# nangate_held_macros: read_floorplan_def --keep_blocks, a block that holds
# fixed macros kept whole.  vedic_16x16's adder A3 becomes ramadd, holding its
# logic and two TESTRAMs, and the floorplan DEF fixes them 85 um apart, at the
# left and right edges of the 110 um die (held_macros/ramadd.awk, def.awk).
#   keep      nothing dissolved; A3 laid out toward its macros' centroid (it
#             cannot cover both), ramadd's own two FIXED in its frame, outside
#             its box; the macros where the DEF has them, FIXED, in the placed
#             and the legal DEF; legal, nothing on a macro; A3's cells between
#             the two macros (held_macros/check_held.py)
#   dissolve  the control: the same without --keep_blocks -- A3 dissolved,
#             as before
#   shared    the right-hand macro inside vedic_8x8 (V9/ramv), which has four
#             instances: V9 dissolved with a warning, A3 still kept
# About three minutes.
HM_RUN = sed -e 's/@KEEP@/$(3)/' -e 's/@TAG@/$(1)/g' -e 's/@NET@/$(2)/g' held_macros/held.tcl > workarea/held_$(1).tcl ; \
	cd workarea ; PATH=/usr/bin:$$PATH PERL_HASH_SEED=0 PERL_PERTURB_KEYS=0 ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f held_$(1).tcl > held_$(1).log 2>&1
HM_EXPECT = grep -qF -- "$(2)" workarea/held_$(1).log || { echo "nangate_held_macros: expected \"$(2)\" in workarea/held_$(1).log"; exit 1; }
nangate_held_macros: nangate_fixed_fp
	awk -f held_macros/ramadd.awk workarea/vedic_fixed.vg > workarea/held_in.vg
	awk -v shared=1 -f held_macros/ramadd.awk workarea/vedic_fixed.vg > workarea/held_sh.vg
	awk -f held_macros/def.awk workarea/ff.legal.def > workarea/held_in.def
	awk -v shared=1 -f held_macros/def.awk workarea/ff.legal.def > workarea/held_sh.def
	$(call HM_RUN,keep,in,--keep_blocks)
	$(call HM_EXPECT,keep,INFO-PAR-RD_FP_DEF : 028 : --keep_blocks: 2 macro(s) held inside 1 block(s)$(COMMA) none dissolved: A3 (2))
	! grep -q "RD_FP_DEF : 018" workarea/held_keep.log || { echo "nangate_held_macros: keep: a block was dissolved"; exit 1; }
	$(call HM_EXPECT,keep,INFO-TST-HR_PL_ALL : 117 : vedic_16x16: 0 held macro(s) of its own fixed where the floorplan has them; 1 block(s) pulled toward the held macros inside them (A3 to 53.4$(COMMA)66.6))
	$(call HM_EXPECT,keep,INFO-TST-HR_PL_ALL : 118 : blocks of vedic_16x16 legalized$(COMMA) those holding held macros toward them)
	$(call HM_EXPECT,keep,INFO-TST-HR_PL_ALL : 117 : ramadd: 2 held macro(s) of its own fixed where the floorplan has them)
	$(call HM_EXPECT,keep,] ramadd$(COMMA))
	$(call HM_EXPECT,keep,INFO-ALG-LEGAL : 058 : checked: no overlaps)
	python3 held_macros/check_held.py workarea/held_keep.def
	python3 held_macros/check_held.py workarea/held_keep.legal.def --between
	python3 check_fp_def.py workarea/held_in.def workarea/held_keep.legal.def 0 0 0 0
	$(call HM_RUN,dissolve,in,)
	$(call HM_EXPECT,dissolve,INFO-PAR-RD_FP_DEF : 018 : block A3 dissolved into vedic_16x16)
	! grep -q "] ramadd," workarea/held_dissolve.log || { echo "nangate_held_macros: dissolve: ramadd was still placed as a block"; exit 1; }
	python3 check_fp_def.py workarea/held_in.def workarea/held_dissolve.legal.def 0 0 0 0
	$(call HM_RUN,shared,sh,--keep_blocks)
	$(call HM_EXPECT,shared,WARN-PAR-RD_FP_DEF : 027 : block V9 holds fixed macros$(COMMA) but vedic_8x8 has more than one instance: dissolved)
	$(call HM_EXPECT,shared,INFO-PAR-RD_FP_DEF : 018 : block V9 dissolved into vedic_16x16)
	$(call HM_EXPECT,shared,INFO-PAR-RD_FP_DEF : 028 : --keep_blocks: 1 macro(s) held inside 1 block(s)$(COMMA) none dissolved: A3 (1))
	$(call HM_EXPECT,shared,INFO-ALG-LEGAL : 058 : checked: no overlaps)
	python3 check_fp_def.py workarea/held_sh.def workarea/held_shared.legal.def 0 0 0 0
	@python3 held_macros/check_held.py workarea/held_dissolve.legal.def | sed 's/^check_held:/nangate_held_macros: control (dissolved):/' ; true
	@echo "nangate_held_macros: all expected results"

# nangate_flatten_below: 3RDBIN/netlist_flatten_below on the hierarchical vedic netlist, its yosys
# (* attributes *) taken out -- a place-and-route tool's netlist has none, and they are an error.  Fails
# unless modules under 200 leaf cells are dissolved into their parents (2 of 11 kept, 10 instances
# dissolved, every leaf cell still there) and --verify finds the flattened and the original
# netlists connect every pin the same way.
nangate_flatten_below:
	mkdir -p workarea
	egrep -v "\(\*" rtls/vedic/vedic.vg > workarea/vedic_noattr.vg
	python3 ../3RDBIN/netlist_flatten_below workarea/vedic_noattr.vg workarea/vedic_fb.v.gz --top vedic_16x16 --below 200 > workarea/flatten_below.log 2>&1
	grep -q "kept 2 of 11 modules reached from vedic_16x16 (0 not reached, dropped); 10 instances dissolved; 3617 leaf cells, 3617 before" workarea/flatten_below.log || { cat workarea/flatten_below.log; echo "nangate_flatten_below: unexpected result"; exit 1; }
	python3 ../3RDBIN/netlist_flatten_below --verify workarea/vedic_noattr.vg workarea/vedic_fb.v.gz --top vedic_16x16 | tee -a workarea/flatten_below.log | grep -q "same connectivity" || { echo "nangate_flatten_below: --verify found a difference"; exit 1; }
	@echo "nangate_flatten_below: all expected results"

# nangate_dissolve: netlist_flatten_below --dissolve, one level taken out and its child blocks kept.
# vedic_2x2 holds 8 cells and two halfAdder blocks and is instantiated 4 times in vedic_4x4: dissolved,
# vedic_4x4 holds the 32 cells as \V1/_04_ ... and the 8 halfAdders as blocks \V1/H0 ..., every leaf
# cell and every block instance (211, per instance) still there.  A second run dissolves vedic_8x8
# and, inside it, vedic_4x4 -- a dissolved level in a dissolved level, 20 instances in the flat tree,
# their adders and vedic_2x2s landing in the top.  --verify on both: the same flat circuit.  yosys
# reads the first and finds halfAdder kept, vedic_2x2 gone and the flattened cell count unchanged.
# Then hier_place_all places it: 10 modules, not 11, and check_dissolve.py finds, independently of
# electron, the original netlist's 3617 leaf instances in the legal DEF and no overlap in integer
# DBU.  On a netlist_flatten_below without --dissolve the first command fails on the argument.
DS_EXPECT = grep -qF "$(1)" workarea/dissolve.log || { echo "nangate_dissolve: expected \"$(1)\" in workarea/dissolve.log"; exit 1; }
nangate_dissolve:
	mkdir -p workarea
	egrep -v "\(\*" rtls/vedic/vedic.vg > workarea/vedic_noattr.vg
	python3 ../3RDBIN/netlist_flatten_below workarea/vedic_noattr.vg workarea/vedic_dissolved.v --top vedic_16x16 --dissolve vedic_2x2 > workarea/dissolve.log 2>&1 || { cat workarea/dissolve.log; exit 1; }
	python3 ../3RDBIN/netlist_flatten_below workarea/vedic_noattr.vg workarea/vedic_dissolved2.v --top vedic_16x16 --dissolve vedic_8x8 --dissolve vedic_4x4 >> workarea/dissolve.log 2>&1 || { cat workarea/dissolve.log; exit 1; }
	grep -qF "dissolved vedic_2x2: 4 instance statement(s) replaced, 64 instance(s) in the flat tree; 10 modules written (0 not reached, dropped); 3617 leaf cells, 3617 before; 211 blocks, 211 before" workarea/dissolve.log || { cat workarea/dissolve.log; echo "nangate_dissolve: unexpected result"; exit 1; }
	grep -qF "dissolved vedic_4x4 vedic_8x8: 4 instance statement(s) replaced, 20 instance(s) in the flat tree; 9 modules written (0 not reached, dropped); 3617 leaf cells, 3617 before; 255 blocks, 255 before" workarea/dissolve.log || { cat workarea/dissolve.log; echo "nangate_dissolve: unexpected result"; exit 1; }
	for v in vedic_dissolved vedic_dissolved2; do python3 ../3RDBIN/netlist_flatten_below --verify workarea/vedic_noattr.vg workarea/$$v.v --top vedic_16x16 | tee -a workarea/dissolve.log | grep -q "3617 leaf cells, 10423 pin bits, 3649 nets -- same connectivity" || { echo "nangate_dissolve: --verify found a difference in $$v.v"; exit 1; }; done
	grep -qF 'halfAdder \V1/H0 (' workarea/vedic_dissolved.v && ! grep -q "^module vedic_2x2" workarea/vedic_dissolved.v || { echo "nangate_dissolve: halfAdder not kept as a block, or vedic_2x2 not gone"; exit 1; }
	cd workarea && yosys -p "read_liberty -lib ../library/NangateOpenCellLibrary_PDKv1_2_v2008_10_slow_conditional_ecsm.lib; read_verilog -noautowire vedic_dissolved.v; hierarchy -check -top vedic_16x16; stat; flatten -noscopeinfo; stat" > dissolve.yosys.log 2>&1 || { echo "nangate_dissolve: vedic_dissolved.v does not parse, see workarea/dissolve.yosys.log"; exit 1; }
	grep -A20 "^=== vedic_4x4 ===" workarea/dissolve.yosys.log | grep -qE "^ +8 +halfAdder$$" || { echo "nangate_dissolve: yosys does not see 8 halfAdder blocks in vedic_4x4"; exit 1; }
	grep -E " cells$$" workarea/dissolve.yosys.log | tail -1 | grep -qE "^ +3617 cells$$" || { echo "nangate_dissolve: yosys flattens it to another cell count"; exit 1; }
	cd workarea ; PATH=/usr/bin:$$PATH ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../nangate_dissolve.tcl >> dissolve.log 2>&1
	$(call DS_EXPECT,INFO-TST-HR_PL_ALL : 016 : 10 module(s) placed)
	$(call DS_EXPECT,INFO-TST-HR_PL_ALL : 013 : [10/10] halfAdder)
	$(call DS_EXPECT,INFO-ALG-LEGAL : 058 : checked: no overlaps among 4233 cell(s))
	python3 check_dissolve.py workarea/vedic_noattr.vg vedic_16x16 workarea/vedic_16x16.dissolve.legal.def | tee -a workarea/dissolve.log | grep -qF "check_dissolve: 4233 instances, the netlist's 3617 and 616 assign buffers, 0 overlaps -- OK" || { echo "nangate_dissolve: check_dissolve.py failed, see workarea/dissolve.log"; exit 1; }
	@echo "nangate_dissolve: all expected results"

# nangate_recurse_qp legalized module by module (hier_place_all --legalize) and
# repaired with legalize_flat --incremental instead of a full flat pass.  Fails
# unless every module was legalized, the repair ran, and 3RDBIN/def_check_legal
# finds nothing illegal in the result.
HL_EXPECT = grep -q "$(1)" workarea/recurse_hl.log || { echo "nangate_recurse_hl: expected \"$(1)\" in workarea/recurse_hl.log"; exit 1; }
nangate_recurse_hl:
	mkdir -p workarea
	egrep -v "\(\*" rtls/vedic/vedic.vg > workarea/vedic_filter.vg
	cd workarea ; PATH=/usr/bin:$$PATH ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../nangate_recurse_hl.tcl > recurse_hl.log 2>&1
	test `grep -c "LEG_MOD : 010" workarea/recurse_hl.log` -eq 11 || { echo "nangate_recurse_hl: legalize_module did not run for all 11 modules"; exit 1; }
	$(call HL_EXPECT,INFO-ALG-LEGAL : 054 : --incremental)
	cd workarea ; $(ELECTRON)/3RDBIN/def_check_legal vedic_16x16.hl.legal.def load_lefs.tcl > recurse_hl.check || { cat recurse_hl.check; echo "nangate_recurse_hl: vedic_16x16.hl.legal.def is not legal"; exit 1; }
	@echo "nangate_recurse_hl: all expected results"

# The same run left running: no exit at the end, so it stops at the electron
# prompt with the placed design in memory.  Type "gui" there for the window --
# Hier-View for the blocks, FlatView plus Refresh GUI for all 4233 cells --
# and "legalize_flat" to see what legalization costs.
#
# --nogui is what keeps the prompt, which reads backwards and is not a
# mistake: without it the wrapper forks the GUI and the parent exits, leaving
# a window and no prompt.  With it the wrapper falls through to the STDIN
# loop, and "gui" still gets you the window afterwards.  See the header of
# nangate_recurse_interactive.tcl.
#
# The placement is left UNLEGALIZED on purpose; the DEF is written before you
# legalize, so there is a before to go back to.
nangate_recurse-interactive:
	mkdir -p workarea
	egrep -v "\(\*" rtls/vedic/vedic.vg > workarea/vedic_filter.vg
	cd workarea ; PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../nangate_recurse_interactive.tcl

# From the registered RTL instead of the checked-in netlist: synthesise, then
# floorplan, then place hierarchically.  This is the only test with flops in
# it -- vedic.vg, which the other two read, was synthesised from the
# combinational version of the design.
#
# No vedic_filter.vg here: synthesize runs yosys itself and does its own
# attribute filtering.
nangate_rtl_hier:
	mkdir -p workarea
	cd workarea ; PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../nangate_rtl_hier.tcl

# Every test, in order of what they cover.
#
# The large ones are NOT here.  TESTS/large holds a 4x4 matrix multiply built
# from 64 of the same vedic_16x16 these place one of -- 204,816 instances --
# and it takes about five minutes end to end, which is too long for something
# the push hook can be asked to run.  "cd large && make matmul_hier".
# check_dead_logic, check_const_logic and remove_dead_logic on small designs
# whose every cell has a known fate (rtls/dead_logic/dead_logic.v says which):
# a dead self-toggling flop, constants through a flop, an enable flop held by
# a constant tied in through a hierarchical port, a no-reset flop that is
# constant only for a chosen power-up value, a dead cell kept by its d0nt_
# name, and 25 loads on two constant nets for tie sharing; the last is also
# written with write_verilog --flat and must parse in yosys with its bus port
# intact.  Each runs in its own session, because removal changes the
# database.  A fourth removes with -hier from a hierarchy where one module is
# tied off in only one of its two instances (so it keeps its cells), writes it
# with write_verilog --hier, and reads it back in a fifth session to the same
# instance count.  Fails unless each removes exactly
# what it should and the checks run afterwards find nothing left.
comma := ,
DL_RUN = cd workarea/dl_$(1) && PATH=/usr/bin:$$PATH $(ELECTRON)/electron --nogui --cleanlog --nolog -f ../../dead_logic/$(1).tcl > run.log 2>&1
DL_EXPECT = grep -q "$(2)" workarea/dl_$(1)/run.log || { echo "nangate_dead_logic $(1): expected \"$(2)\""; exit 1; }
nangate_dead_logic:
	mkdir -p workarea/dl_reset workarea/dl_powerup workarea/dl_ties workarea/dl_hier
	$(call DL_RUN,reset)
	$(call DL_RUN,powerup)
	$(call DL_RUN,ties)
	$(call DL_RUN,hier)
	cd workarea/dl_hier && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../../dead_logic/hier_rb.tcl > readback.log 2>&1
	$(call DL_EXPECT,reset,removing 9 instance(s)$(comma) 3 of them flops: 4 const$(comma) 2 const-flop$(comma) 2 dead$(comma) 1 dead-after-fold)
	$(call DL_EXPECT,reset,dead: 0 of)
	$(call DL_EXPECT,reset,: 0 cell(s) fold to a tie)
	$(call DL_EXPECT,powerup,removing 12 instance(s)$(comma) 4 of them flops)
	$(call DL_EXPECT,powerup,dead: 0 of)
	$(call DL_EXPECT,powerup,: 0 cell(s) fold to a tie)
	$(call DL_EXPECT,ties,added 2 tie cell(s) for 2 constant net(s))
	cd workarea/dl_ties && yosys -q -p "read_liberty -lib ../../library/NangateOpenCellLibrary_PDKv1_2_v2008_10_slow_conditional_ecsm.lib; read_verilog dl_ties.flat.v; hierarchy -check -top dl_ties" > yosys.log 2>&1 || { echo "nangate_dead_logic ties: write_verilog --flat output does not parse, see workarea/dl_ties/yosys.log"; exit 1; }
	grep -q "^output \[24:0\] o;" workarea/dl_ties/dl_ties.flat.v || { echo "nangate_dead_logic ties: bus port o not written as output [24:0] o"; exit 1; }
	$(call DL_EXPECT,hier,per module: 5 cell(s) in 2 module(s) go)
	grep -q "Instance count : 12" workarea/dl_hier/run.log || { echo "nangate_dead_logic hier: expected 12 instances after removal"; exit 1; }
	grep -q "Instance count : 12" workarea/dl_hier/readback.log || { echo "nangate_dead_logic hier: htop.hier.v does not read back to the same 12 instances"; exit 1; }
	cd workarea/dl_hier && yosys -q -p "read_liberty -lib ../../library/NangateOpenCellLibrary_PDKv1_2_v2008_10_slow_conditional_ecsm.lib; read_verilog -noautowire htop.hier.v; hierarchy -check -top htop" > yosys.log 2>&1 || { echo "nangate_dead_logic hier: write_verilog --hier output does not parse, see workarea/dl_hier/yosys.log"; exit 1; }
	@echo "nangate_dead_logic: all expected results"

# remove_dead_logic -const -hier with black boxes in a submodule instantiated
# twice (rtls/dead_logic/dead_logic_bbox.v): bb_e is DEFINED as an empty shell,
# the way synthesis keeps a memory stand-in; bb_m has no definition.  The 4
# ANDs feeding bb_e (one held at 0 by a constant input) and the 4 XORs feeding
# bb_m must stay in both instances; the one INV that drives nothing is the
# only cell that goes.  Checked in the command's report and, independently,
# by yosys on the --hier netlist: each box's input bus is still driven by its
# 4 cells.  Control: the released tools remove all 4 ANDs too (10 cells, not
# 2) -- elaborate leaves no cell for an empty module, so its inputs had no
# reader -- and the yosys check finds 0 of the 4.
BBH_YOSYS = read_liberty -lib ../../library/NangateOpenCellLibrary_PDKv1_2_v2008_10_slow_conditional_ecsm.lib; read_verilog -sv ../../rtls/dead_logic/dead_logic_bbox_stubs.v
nangate_bbox_hier:
	mkdir -p workarea/dl_bbox
	cd workarea/dl_bbox && PATH=/usr/bin:$$PATH $(ELECTRON)/electron --nogui --cleanlog --nolog -f ../../dead_logic/bbox.tcl > run.log 2>&1
	grep -q "the inputs of 2 empty module instance(s) (black boxes)" workarea/dl_bbox/run.log || { echo "nangate_bbox_hier: the empty module instances were not counted as sinks"; exit 1; }
	grep -q "CHK_CONST : 008 : 0 cell(s) fold" workarea/dl_bbox/run.log || { echo "nangate_bbox_hier: a cell feeding a black box was folded to a tie"; exit 1; }
	grep -q "RM_DEAD : 014 : per module: 2 cell(s) in 1 module(s) go, 2 of the 2" workarea/dl_bbox/run.log || { echo "nangate_bbox_hier: expected exactly the 2 dead INVs to go"; grep "RM_DEAD : 014" workarea/dl_bbox/run.log; exit 1; }
	test "$$(grep -c '^module .* removed ' workarea/dl_bbox/removed.txt)" -eq 1 && grep -q "module bbh_sub removed dd INV_X1" workarea/dl_bbox/removed.txt || { echo "nangate_bbox_hier: removed something other than dd"; cat workarea/dl_bbox/removed.txt; exit 1; }
	grep -q "Instance count : 22" workarea/dl_bbox/run.log || { echo "nangate_bbox_hier: expected 22 instances after removal"; exit 1; }
	cd workarea/dl_bbox && yosys -q -p "$(BBH_YOSYS); read_verilog -noautowire bbh_top.hier.v; hierarchy -check -top bbh_top; select -assert-count 4 bbh_sub/u_e %ci1:+bb_e[d] %ci1:+AND2_X1[ZN] bbh_sub/t:AND2_X1 %i; select -assert-count 4 bbh_sub/u_m %ci1:+bb_m[d] %ci1:+XOR2_X1[Z] bbh_sub/t:XOR2_X1 %i; select -assert-none bbh_sub/dd" > yosys.log 2>&1 || { echo "nangate_bbox_hier: the --hier netlist does not drive both boxes' inputs, see workarea/dl_bbox/yosys.log"; exit 1; }
	@echo "nangate_bbox_hier: logic feeding an empty-shell black box and an undefined one kept, the dead INV removed, both boxes still driven"

# Black boxes in a gate netlist: cells instantiated, never defined, with no
# library cell -- an encrypted IP's stub, a PHY frame.  rtls/blackbox has two
# parameterised ones ("cell #( .W(4) ) inst (...)", one with an escaped name)
# and one fed by a concatenation, plus 8 gates that drive nothing but their
# pins.  The reader took "#" for the instance name of every parameterised
# instance, so they overwrote each other; a black box's bus pins reached the
# flat database as a name no bit net matched; and --hier wrote each box as
# "module X () ;".  On one design that swept 755k cells feeding 416 boxes as
# dead.  Checked: all 3 boxes are cells, nothing is dead, both writers put the
# parameters back and the bus pins out whole, no box is written as a module,
# the --hier netlist reads back to the same 11 instances, and yosys parses
# both netlists against the boxes' stubs.
BB_YOSYS = read_liberty -lib ../../library/NangateOpenCellLibrary_PDKv1_2_v2008_10_slow_conditional_ecsm.lib; read_verilog -sv ../../rtls/blackbox/bbox_stubs.v
nangate_blackbox:
	mkdir -p workarea/bb
	cd workarea/bb && PATH=/usr/bin:$$PATH $(ELECTRON)/electron --nogui --cleanlog --nolog -f ../../blackbox/flat.tcl > run.log 2>&1
	cd workarea/bb && PATH=/usr/bin:$$PATH $(ELECTRON)/electron --nogui --cleanlog --nolog -f ../../blackbox/readback.tcl > readback.log 2>&1
	grep -q "Instance count : 11" workarea/bb/run.log || { echo "nangate_blackbox: expected 11 instances (8 gates + 3 black boxes)"; exit 1; }
	grep -q "3 cell(s) with no library data" workarea/bb/run.log || { echo "nangate_blackbox: expected all 3 black boxes in the flat database"; exit 1; }
	grep -q "dead: 0 of 8 logic cells" workarea/bb/run.log || { echo "nangate_blackbox: logic feeding the black boxes called dead"; exit 1; }
	grep -q "Instance count : 11" workarea/bb/readback.log || { echo "nangate_blackbox: bb_top.hier.v does not read back to 11 instances"; exit 1; }
	grep -q "dead: 0 of 8 logic cells" workarea/bb/readback.log || { echo "nangate_blackbox: read back, logic feeding the black boxes called dead"; exit 1; }
	for f in flat hier; do grep -q "bb_w #(.W(32'd4), .MODE(32'd2)) .g.1..u1" workarea/bb/bb_top.$$f.v || { echo "nangate_blackbox: $$f netlist lost a parameter list"; exit 1; }; done
	! grep -qE "^module bb_[wc]\b" workarea/bb/bb_top.hier.v || { echo "nangate_blackbox: a black box written as a module"; exit 1; }
	grep -q ".d({.d0.3. , .d0.2. , .d0.1. , .d0.0. })" workarea/bb/bb_top.flat.v || { echo "nangate_blackbox: a black box's bus pin not written whole"; exit 1; }
	cd workarea/bb && yosys -q -p "$(BB_YOSYS); read_verilog bb_top.flat.v; hierarchy -check -top bb_top" > yosys_flat.log 2>&1 || { echo "nangate_blackbox: --flat output does not parse, see workarea/bb/yosys_flat.log"; exit 1; }
	cd workarea/bb && yosys -q -p "$(BB_YOSYS); read_verilog -noautowire bb_top.hier.v; hierarchy -check -top bb_top" > yosys_hier.log 2>&1 || { echo "nangate_blackbox: --hier output does not parse, see workarea/bb/yosys_hier.log"; exit 1; }
	@echo "nangate_blackbox: all expected results"

# A black box's net gets no width from a pin before it.  write_verilog --hier
# kept the child pin's width in a global that only a defined child's port
# sets; a black box's pin left it alone, so its net was declared with the
# width of whatever pin came before it.  Here u_rx's last pin is 100 bits and
# the 1-bit rdy that the black box drives came out "wire [99:0] rdy"; read
# back, ungroup refused u_rx's 1-bit ports (005).  The released tools are the
# control: they write [99:0] and ungroup refuses.  Checked: rdy declared 1 bit,
# ungroup dissolves u_rx, and yosys finds no port it has to resize.
BW_YOSYS = read_liberty -lib ../../library/NangateOpenCellLibrary_PDKv1_2_v2008_10_slow_conditional_ecsm.lib; read_verilog -sv ../../rtls/bbwidth/bbwidth_stubs.v
nangate_bbwidth:
	mkdir -p workarea/bbw
	cd workarea/bbw && PATH=/usr/bin:$$PATH $(ELECTRON)/electron --nogui --cleanlog --nolog -f ../../bbwidth/bbwidth.tcl > run.log 2>&1
	cd workarea/bbw && PATH=/usr/bin:$$PATH $(ELECTRON)/electron --nogui --cleanlog --nolog -f ../../bbwidth/readback.tcl > readback.log 2>&1
	grep -qx "wire  rdy ;" workarea/bbw/bw_top.hier.v || { echo "nangate_bbwidth: rdy not declared as a 1-bit wire"; exit 1; }
	! grep -q "wire \[.*\] rdy" workarea/bbw/bw_top.hier.v || { echo "nangate_bbwidth: rdy declared as a bus"; exit 1; }
	! grep -q "ERR-TST-UNGROUP : 005" workarea/bbw/readback.log || { echo "nangate_bbwidth: ungroup found a width mismatch"; exit 1; }
	grep -q "INFO-TST-UNGROUP : 006 : 1 instance(s) dissolved into bw_top: 2 cell(s)" workarea/bbw/readback.log || { echo "nangate_bbwidth: u_rx not dissolved"; exit 1; }
	cd workarea/bbw && yosys -p "$(BW_YOSYS); read_verilog -noautowire bw_top.hier.v; hierarchy -check -top bw_top" > yosys_hier.log 2>&1 || { echo "nangate_bbwidth: --hier output does not parse, see workarea/bbw/yosys_hier.log"; exit 1; }
	! grep -q "Resizing cell port" workarea/bbw/yosys_hier.log || { echo "nangate_bbwidth: yosys resized a port, see workarea/bbw/yosys_hier.log"; exit 1; }
	@echo "nangate_bbwidth: all expected results"

# Hard macros placed by hier_place_all: a 12-macro wrapper module (memwrap,
# twelve TESTRAMs on one net) inside the vedic design.  Without the macro
# work (--no_macro_legalize, the control) the block pass leaves them
# overlapping and legalize_flat now says so (063).  With it the wrapper is
# shaped by how its macros pack and they are placed by that packing, in
# rows along its bottom edge (107): no macro overlaps (064) and every cell
# legal (058).
ML_RUN = cd workarea/ml && PATH=/usr/bin:$$PATH ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../../macro_legal_$(1).tcl > run_$(1).log 2>&1
nangate_macro_legal:
	mkdir -p workarea/ml
	awk '/^module vedic_16x16/{f=1} f && /^endmodule/{print "  memwrap mw0 (.A(a[0]), .B(b[1]));"; f=0} {print}' rtls/vedic/vedic.vg | egrep -v "\(\*" > workarea/ml/vedic_macros.vg
	{ printf 'module memwrap ( A, B );\n  input A;\n  input B;\n'; for k in 0 1 2 3 4 5 6 7 8 9 10 11; do printf '  TESTRAM ram%d (.A(A));\n' $$k; done; printf 'endmodule\n'; } >> workarea/ml/vedic_macros.vg
	$(call ML_RUN,off)
	$(call ML_RUN,on)
	grep -q "WARN-ALG-LEGAL : 063 : .* pair(s) of the 12 hard macros overlap" workarea/ml/run_off.log || { echo "nangate_macro_legal: the control should leave macros overlapping"; exit 1; }
	grep -q "INFO-TST-HR_PL_ALL : 107 : memwrap: 12 macro(s) placed" workarea/ml/run_on.log || { echo "nangate_macro_legal: memwrap's macros were not placed by their packing"; exit 1; }
	grep -q "INFO-ALG-LEGAL : 064 : no overlaps among 12 hard macro(s)" workarea/ml/run_on.log || { echo "nangate_macro_legal: macros still overlap"; exit 1; }
	grep -q "INFO-ALG-LEGAL : 058 : checked: no overlaps" workarea/ml/run_on.log || { echo "nangate_macro_legal: cells not legal"; exit 1; }
	@echo "nangate_macro_legal: all expected results"

# nangate_macro_rules: a node's macro floorplan rules (library.config "macro-rules"
# on the node entry), here macrorules/rules.json -- made-up values in the
# schema, on four nangate-sized macros (macrorules/macros.lef: XRAMA/XRAMB with
# pins on the right edge, XRAMC on the bottom, HBLK the fallback class).
#   check.tcl: hand-placed FIXED macros, every outcome known: a stacked pair
#     mirrored about X abutted and aligned, a back-to-back pair at the exact
#     value and two macros on the grid are legal; one each of T.S.7 (pin edges
#     facing), T.S.4 (same orientation), T.S.2 (pins on the bottom: no
#     back-to-back), T.EN.6 (off the left-edge grid), T.S.9 (memory to macro),
#     abutment-alignment, and T.EN.1 twice (off the step from both die edges).
#   check_placed.tcl: the same placement PLACED -- legalize_flat must make it legal.
#   legal.tcl: nangate_macro_legal's flow with ten mixed macros packed by
#     hier_place_all, abutted and against the die edge (50 violations before).
#     The released tools ignore the key: on this config they leave 140 (50
#     placement, 80 ring strips and 10 core keep-outs missing).
# Checked twice: electron's own counts (MC_RULES 007/010) and check_macro_rules.py
# on the written DEFs in integer DBU -- spacing, boundary, alignment, the core
# keep-outs written as placement blockages (and no cell in one), the routing
# blockage ring.  The checker must find the FIXED case's eight, or it proves nothing.
MR_RUN = cd workarea/mr && PATH=/usr/bin:$$PATH ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../../macrorules/$(1).tcl > $(1).log 2>&1
MR_CHECK = python3 check_macro_rules.py --rules macrorules/rules.json --lef macrorules/macros.lef --lef library/NangateOpenCellLibrary_PDKv1_2_v2008_10.lef --family ng45 --def workarea/mr/$(1).def > workarea/mr/$(1).check
MR_FIXED = "T.EN.1 2" "T.EN.6 1" "T.S.2 1" "T.S.4 1" "T.S.7 1" "T.S.9 1" "abutment-alignment 1"
nangate_macro_rules:
	mkdir -p workarea/mr
	awk '/^module vedic_16x16/{f=1} f && /^endmodule/{print "  memwrap mw0 (.A(a[0]), .B(b[1]));"; f=0} {print}' rtls/vedic/vedic.vg | egrep -v "\(\*" > workarea/mr/vedic_mr.vg
	{ printf 'module memwrap ( A, B );\n  input A;\n  input B;\n'; k=0; for m in XRAMA XRAMA XRAMA XRAMA XRAMB XRAMB XRAMC XRAMC HBLK HBLK; do printf '  %s m%d (.A(A), .B(B));\n' $$m $$k; k=$$((k+1)); done; printf 'endmodule\n'; } >> workarea/mr/vedic_mr.vg
	$(call MR_RUN,check)
	$(call MR_RUN,check_placed)
	$(call MR_RUN,legal)
	grep -qF "6 boundary, 11 macro-to-macro, 4 macro-to-core (NG, family ng45), 6 routing-blockage rule(s), abutted macros aligned" workarea/mr/check.log || { echo "nangate_macro_rules: the rules were not loaded (004)"; exit 1; }
	grep -qF "INFO-ALG-MC_RULES : 007 : 17 hard macro(s), 17 FIXED: 8 rule violation(s) before (T.EN.1 2, T.EN.6 1, T.S.2 1, T.S.4 1, T.S.7 1, T.S.9 1, abutment-alignment 1)" workarea/mr/check.log || { echo "nangate_macro_rules: FIXED macros not judged as designed (007)"; exit 1; }
	grep -q "INFO-ALG-MC_RULES : 010 : 0 macro rule violations" workarea/mr/check_placed.log || { echo "nangate_macro_rules: PLACED macros not made legal"; exit 1; }
	grep -q "INFO-ALG-MC_RULES : 007 : 10 hard macro(s), 0 FIXED: [1-9][0-9]* rule violation(s) before" workarea/mr/legal.log || { echo "nangate_macro_rules: the packed macros should start illegal"; exit 1; }
	grep -q "INFO-ALG-MC_RULES : 010 : 0 macro rule violations" workarea/mr/legal.log || { echo "nangate_macro_rules: packed macros not made legal"; exit 1; }
	grep -q "INFO-ALG-LEGAL : 058 : checked: no overlaps" workarea/mr/legal.log || { echo "nangate_macro_rules: cells not legal"; exit 1; }
	$(call MR_CHECK,mr_fixed)
	$(call MR_CHECK,mr_placed)
	$(call MR_CHECK,mr_legal)
	grep -qx "violations: 8" workarea/mr/mr_fixed.check || { echo "nangate_macro_rules: the checker does not find the FIXED case's eight, see workarea/mr/mr_fixed.check"; exit 1; }
	for k in $(MR_FIXED); do grep -qx "  $$k" workarea/mr/mr_fixed.check || { echo "nangate_macro_rules: checker: $$k missing"; exit 1; }; done
	grep -qx "violations: 0" workarea/mr/mr_placed.check || { echo "nangate_macro_rules: checker finds violations after legalize_flat, see workarea/mr/mr_placed.check"; exit 1; }
	grep -qx "violations: 0" workarea/mr/mr_legal.check || { echo "nangate_macro_rules: checker finds violations in the flow, see workarea/mr/mr_legal.check"; exit 1; }
	grep -q "^macros: 10, cells: [1-9]" workarea/mr/mr_legal.check || { echo "nangate_macro_rules: the flow DEF has no cells"; exit 1; }
	@echo "nangate_macro_rules: all expected results"

# nangate_macro_band: a macro-heavy child (memwrap, nothing but hard macros)
# packed to its -block_targets shape.  The packing alone takes the smallest
# box within 1:3 and never read w= / h=: on this design it gives the twelve
# 9.88 x 7 um TESTRAMs 2 columns x 6 rows (19.76 x 42 um) whatever the target
# says -- the released tools, the control, do that in all three cases.
#   w   w=0.8 of the 110 um die: one band, 8 + 4 macros in 2 rows, 79.04 x 14 um
#       (5.6:1), in an 88.2 um wide box (116)
#   h   h=0.15 only: the narrowest width whose rows fit 16.5 um -- 6 + 6 in
#       2 rows, 59.28 x 14 um
#   wh  w=0.3,h=0.15: the width from w=, 3 a row, so 4 rows 28 um tall, and
#       the warning that this is taller than h= allows (115)
#   rules  w=0.8 on nangate_macro_rules' ten mixed macros with its made-up
#       node rules loaded: the pack leaves the rules' macro-to-macro spacing,
#       1.9 um side by side (memory to macro, the widest) and 2.8 um one above
#       the other, so the band is born with no spacing violation and
#       legalize_flat only nudges macros onto the boundary grid (under 1 um).
#       The control packs them abutted (19 spacing violations) and
#       legalize_flat moves all ten, up to 11.3 um, eight past the band.
# Checked on the written DEFs in integer DBU by check_macro_band.py (the band,
# its rows, overlaps, gaps, die), check_keepout.py (every cell legal around
# the halos) and check_macro_rules.py (spacing, and every rule after legalize).
MB_RUN = cd workarea/mb/$(1) && PATH=/usr/bin:$$PATH ELECTRON_HOME=$(ELECTRON) $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../../../macroband/$(1).tcl > ../$(1).log 2>&1
MB_BAND = python3 check_macro_band.py workarea/mb/$(1)/band_$(1).def mw0/ --lef $(2) > workarea/mb/$(1).band
MB_EXPECT = grep -qF "$(2)" workarea/mb/$(1) || { echo "nangate_macro_band: expected \"$(2)\" in workarea/mb/$(1)"; exit 1; }
nangate_macro_band:
	mkdir -p workarea/mb/w workarea/mb/h workarea/mb/wh workarea/mb/rules
	awk '/^module vedic_16x16/{f=1} f && /^endmodule/{print "  memwrap mw0 (.A(a[0]), .B(b[1]));"; f=0} {print}' rtls/vedic/vedic.vg | egrep -v "\(\*" > workarea/mb/vedic_mw.vg
	{ cat workarea/mb/vedic_mw.vg; printf 'module memwrap ( A, B );\n  input A;\n  input B;\n'; for k in 0 1 2 3 4 5 6 7 8 9 10 11; do printf '  TESTRAM ram%d (.A(A));\n' $$k; done; printf 'endmodule\n'; } > workarea/mb/vedic_macros.vg
	{ cat workarea/mb/vedic_mw.vg; printf 'module memwrap ( A, B );\n  input A;\n  input B;\n'; k=0; for m in XRAMA XRAMA XRAMA XRAMA XRAMB XRAMB XRAMC XRAMC HBLK HBLK; do printf '  %s m%d (.A(A), .B(B));\n' $$m $$k; k=$$((k+1)); done; printf 'endmodule\n'; } > workarea/mb/rules/vedic_mr.vg
	for c in w h wh; do cp workarea/mb/vedic_macros.vg workarea/mb/$$c/; done
	$(call MB_RUN,w) & $(call MB_RUN,h) & $(call MB_RUN,wh) & $(call MB_RUN,rules) & wait
	for c in w h wh rules; do grep -q "INFO-ALG-LEGAL : 058 : checked: no overlaps" workarea/mb/$$c.log || { echo "nangate_macro_band: $$c not legal"; exit 1; }; done
	$(call MB_EXPECT,w.log,INFO-TST-HR_PL_ALL : 116 : memwrap (mw0): shaped 88.2 x 14.0 um by its block target)
	$(call MB_EXPECT,h.log,INFO-TST-HR_PL_ALL : 116 : memwrap (mw0): shaped 59.3 x 16.8 um by its block target)
	grep -qF "WARN-TST-HR_PL_ALL : 115 : memwrap (mw0): its macros packed 33.0 um wide come out 28.0 um tall, taller than the 16.5 um its block target allows" workarea/mb/wh.log || { echo "nangate_macro_band: wh: no warning that the rows are taller than h= (115)"; exit 1; }
	@! grep -q "HR_PL_ALL : 115" workarea/mb/w.log workarea/mb/h.log workarea/mb/rules.log || { echo "nangate_macro_band: 115 where the rows fit"; exit 1; }
	for c in w h wh; do $(call MB_BAND,$$c,fixed_fp/testram.lef) && python3 check_keepout.py workarea/mb/$$c/band_$$c.legal.def --halo 4 1 || exit 1; done
	$(call MB_BAND,rules,macrorules/macros.lef)
	$(call MB_EXPECT,w.band,band: 79.04 x 14.00 um)
	$(call MB_EXPECT,h.band,band: 59.28 x 14.00 um)
	$(call MB_EXPECT,wh.band,band: 29.64 x 28.00 um)
	$(call MB_EXPECT,rules.band,band: 85.88 x 14.00 um)
	$(call MB_EXPECT,wh.band,rows: 4)
	for c in w h rules; do grep -qx "rows: 2" workarea/mb/$$c.band || { echo "nangate_macro_band: $$c is not 2 rows"; exit 1; }; done
	for c in w h wh rules; do grep -qx "overlaps: 0" workarea/mb/$$c.band && grep -qx "outside die: 0" workarea/mb/$$c.band || { echo "nangate_macro_band: $$c macros overlap or leave the die"; exit 1; }; done
	$(call MB_EXPECT,rules.band,gap x: 1.900)
	@awk '/^gap y:/ { if ($$3 + 0 < 2.8) { print "nangate_macro_band: rows only " $$3 " um apart, the rules ask 2.8"; exit 1 } }' workarea/mb/rules.band
	python3 check_macro_rules.py --rules macrorules/rules.json --lef macrorules/macros.lef --lef library/NangateOpenCellLibrary_PDKv1_2_v2008_10.lef --family ng45 --def workarea/mb/rules/band_rules.def > workarea/mb/rules.packed.check || true
	@! grep -q "^  T\.S\." workarea/mb/rules.packed.check || { echo "nangate_macro_band: the packed macros break spacing rules, see workarea/mb/rules.packed.check"; exit 1; }
	python3 check_macro_rules.py --rules macrorules/rules.json --lef macrorules/macros.lef --lef library/NangateOpenCellLibrary_PDKv1_2_v2008_10.lef --family ng45 --def workarea/mb/rules/band_rules.legal.def > workarea/mb/rules.legal.check
	grep -qx "violations: 0" workarea/mb/rules.legal.check || { echo "nangate_macro_band: rule violations after legalize_flat, see workarea/mb/rules.legal.check"; exit 1; }
	python3 check_macro_band.py workarea/mb/rules/band_rules.legal.def mw0/ --lef macrorules/macros.lef --ref workarea/mb/rules/band_rules.def > workarea/mb/rules.legal.band
	@awk '/^moved:/ { if ($$4 + 0 >= 1) { print "nangate_macro_band: legalize_flat moved a packed macro " $$4 " um"; exit 1 } }' workarea/mb/rules.legal.band
	@echo "nangate_macro_band: all expected results"

# Escaped names, end to end.  Synthesis writes every net a flatten builds from
# a generate scope or an absorbed child as an escaped name, "\\g_lane[3].u.n ";
# no other test has one, and three commands mishandled them before it existed.
# Checked: the synthesised netlist has them; repair_drive buffers the
# overloaded enable, one of whose nets is escaped; the repaired netlist reads
# back to the same instance count with no driver left over its limit; yosys
# parses it.  The sizing table is built here from the test liberty.
NG_SIZING = library/nangate.sizing.tsv
$(NG_SIZING): library/NangateOpenCellLibrary_PDKv1_2_v2008_10_slow_conditional_ecsm.lib $(ELECTRON)/3RDBIN/liberty_sizing
	python3 $(ELECTRON)/3RDBIN/liberty_sizing -o $@ -j 1 $<

nangate_escaped: $(NG_SIZING)
	mkdir -p workarea/escaped && find workarea/escaped -mindepth 1 -maxdepth 1 ! -name ".nfs*" -exec rm -rf {} +
	cd workarea/escaped && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../../escaped/escaped.tcl > run.log 2>&1
	grep -qF '\' workarea/escaped/esc_hier.v || { echo "nangate_escaped: no escaped name in the synthesised netlist -- the test no longer tests anything"; exit 1; }
	grep -qE "RP_DRV : 008 : .* [1-9][0-9]* buffer" workarea/escaped/run.log || { echo "nangate_escaped: repair_drive added no buffer, see workarea/escaped/run.log"; exit 1; }
	grep -qE "repdrv_buf_[0-9]+ *\\(.*\\\\" workarea/escaped/esc_repaired.v || { echo "nangate_escaped: no buffer drives an escaped net"; exit 1; }
	cd workarea/escaped && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../../escaped/escaped_rb.tcl > readback.log 2>&1
	grep -q "iteration 1: 0 driver(s) over max_capacitance" workarea/escaped/readback.log || { echo "nangate_escaped: the repaired netlist still has drivers over their limit, see workarea/escaped/readback.log"; exit 1; }
	a=$$(grep "Instance count" workarea/escaped/run.log | tail -1 | grep -oE "[0-9]+$$"); b=$$(grep "Instance count" workarea/escaped/readback.log | tail -1 | grep -oE "[0-9]+$$"); \
	  [ -n "$$a" ] && [ "$$a" = "$$b" ] || { echo "nangate_escaped: repaired $$a instance(s), read back $$b"; exit 1; }
	cd workarea/escaped && yosys -q -p "read_liberty -lib ../../library/NangateOpenCellLibrary_PDKv1_2_v2008_10_slow_conditional_ecsm.lib; read_verilog -noautowire esc_repaired.v; hierarchy -check -top esc_top" > yosys.log 2>&1 || { echo "nangate_escaped: the repaired netlist does not parse, see workarea/escaped/yosys.log"; exit 1; }
	@echo "nangate_escaped: escaped names survive synthesis, repair, write and read-back"

# Escaped names through ungroup.  ungroup rewrites the dissolved child's cells
# into the parent with each port bit mapped to the parent's net; an escaped
# net written there without its trailing space swallows the ")" after it, and
# another tool's reader stops on the netlist (a 2.2M-cell tile's place_opt
# netlist did).  Checked: both writes -- assigns as assigns, and as buffer
# cells (set_write_assign_as_buffer, what make route's netlist uses) -- parse
# in yosys, and the second has the dissolved assign buffer as a cell.
nangate_ungroup_escaped:
	mkdir -p workarea/ungroup_esc && find workarea/ungroup_esc -mindepth 1 -maxdepth 1 ! -name ".nfs*" -exec rm -rf {} +
	cd workarea/ungroup_esc && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../../escaped/ungroup_esc.tcl > run.log 2>&1
	grep -q "UNGROUP : 006 : 1 instance(s) dissolved into top" workarea/ungroup_esc/run.log || { echo "nangate_ungroup_escaped: the child was not dissolved, see workarea/ungroup_esc/run.log"; exit 1; }
	for f in ug_assign ug_buf; do \
	  (cd workarea/ungroup_esc && yosys -q -p "read_liberty -lib ../../library/NangateOpenCellLibrary_PDKv1_2_v2008_10_slow_conditional_ecsm.lib; read_verilog -noautowire $$f.v; hierarchy -check -top top; check -assert" > $$f.yosys.log 2>&1) || { echo "nangate_ungroup_escaped: $$f.v does not parse, see workarea/ungroup_esc/$$f.yosys.log"; exit 1; }; done
	grep -qF 'bt_assign_buf_0 (' workarea/ungroup_esc/ug_buf.v && ! grep -q "^assign" workarea/ungroup_esc/ug_buf.v || { echo "nangate_ungroup_escaped: set_write_assign_as_buffer left an assign"; exit 1; }
	@echo "nangate_ungroup_escaped: escaped nets survive ungroup, both ways of writing assigns parse"

# Escaped names inside a hierarchical path, in the DEF and the flat netlist.
# elaborate keeps an escaped instance name's backslash when it builds the flat
# path, u_a/\g_blk.u_x/_123_; write_def wrote that as it was and
# write_verilog --flat as one escaped identifier with the inner backslash a
# literal character, so a tool reading both matched none of those cells (1.15M
# of a 1.47M-cell block).  Both now write the path without the escapes, and
# read_def maps the clean names back.  Checked by check_def_names.py, not by
# electron: no backslash in a DEF name, the DEF's components and nets are the
# flat netlist's, yosys parses the netlist, and the DEF read back onto a fresh
# elaborate puts every component where it was.  (yosys reads it with implicit
# wires: write_verilog --flat declares none, as it never has.)
nangate_def_names:
	mkdir -p workarea/def_names && find workarea/def_names -mindepth 1 -maxdepth 1 ! -name ".nfs*" -exec rm -rf {} +
	cd workarea/def_names && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../../escaped/def_names.tcl > run.log 2>&1
	cd workarea/def_names && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../../escaped/def_names_rb.tcl > readback.log 2>&1
	cd workarea/def_names && yosys -q -p "read_liberty -lib ../../library/NangateOpenCellLibrary_PDKv1_2_v2008_10_slow_conditional_ecsm.lib; read_verilog dn_flat.v; hierarchy -check -top def_top; check -assert" > yosys.log 2>&1 || { echo "nangate_def_names: dn_flat.v does not parse, see workarea/def_names/yosys.log"; exit 1; }
	python3 check_def_names.py workarea/def_names/dn_legal.def workarea/def_names/dn_flat.v workarea/def_names/dn_rb.def | tee workarea/def_names/check.log | grep -qF "check_def_names: 42 components (42 under an escaped instance), " || { cat workarea/def_names/check.log; echo "nangate_def_names: unexpected result"; exit 1; }
	@echo "nangate_def_names: escaped path elements written plain in DEF and netlist, read back in place"

# Several pins of one cell on one net, in the DEF.  elaborate keeps one pin
# per cell per net in %NETS_ALREADY, so write_def wrote A1 of an AND2 whose A1
# and A2 are tied and left A2 off the net -- a router leaves it unconnected
# (13 receiving pins on a 2.1M-cell block).  write_def now takes the pins from
# the cell's own pin map.  check_def_pins.py compares, independently of
# electron, every pin connection of the flat netlist with the DEF's NETS:
# four cells here have two or three pins on one net.
nangate_def_pins:
	mkdir -p workarea/def_pins && find workarea/def_pins -mindepth 1 -maxdepth 1 ! -name ".nfs*" -exec rm -rf {} +
	cd workarea/def_pins && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../../defpins/def_pins.tcl > run.log 2>&1
	python3 check_def_pins.py workarea/def_pins/dp_legal.def workarea/def_pins/dp_flat.v | tee workarea/def_pins/check.log | grep -qF "check_def_pins: 22 pin connection(s), 4 cell(s) with several pins on one net, all in the DEF on the same net -- OK" || { cat workarea/def_pins/check.log; echo "nangate_def_pins: unexpected result"; exit 1; }
	@echo "nangate_def_pins: every pin of a cell on a shared net is in the DEF"

# merge_assign_nets: an assign that only renames a net becomes one net.
# read_verilog makes every assign a buffer instance, and placement, Photon,
# repair_drive and write_verilog each treated it differently -- 114,417 of
# them on a 2.1M-cell block, almost every D1 buffer of its handoff.  One of
# each kind here (assigns/assigns.v lists them): five merged per copy of the
# design, three kept because they join ports (a feedthrough, one net to two
# output ports).  Checked: the command's count; yosys proves the rewritten
# hierarchical netlist equal to the one read, outputs and register; the placed
# DEF has 6 assign buffers where the control without the command has 13, and
# check_def_pins.py finds DEF and flat netlist connected alike in both; the
# rewritten hierarchy keeps only the three assigns that join ports.
AS_RUN = cd workarea/assigns && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../../assigns/assigns_$(1).tcl > $(1).log 2>&1
nangate_merge_assigns:
	mkdir -p workarea/assigns && find workarea/assigns -mindepth 1 -maxdepth 1 ! -name ".nfs*" -exec rm -rf {} +
	$(call AS_RUN,merge)
	$(call AS_RUN,plain)
	grep -qF "INFO-PAR-MG_AS_NT : 005 : merged 5 of 8 assign(s) into their nets, in 2 module definition(s), 7 in the design's instances; 3 kept as buffers (3 joining two or more ports), 6 in the design's instances" workarea/assigns/merge.log || { grep MG_AS_NT workarea/assigns/merge.log; echo "nangate_merge_assigns: unexpected count"; exit 1; }
	cd workarea/assigns && yosys -q -s ../../assigns/equiv.ys > equiv.log 2>&1 || { echo "nangate_merge_assigns: the rewritten netlist is not equivalent, see workarea/assigns/equiv.log"; exit 1; }
	[ "$$(grep -c '^ *- [^ ]*bt_assign_buf' workarea/assigns/as_merge.def)" = 6 ] && [ "$$(grep -c '^ *- [^ ]*bt_assign_buf' workarea/assigns/as_plain.def)" = 13 ] || { echo "nangate_merge_assigns: assign buffers in the DEF: $$(grep -c bt_assign_buf workarea/assigns/as_merge.def) merged, $$(grep -c bt_assign_buf workarea/assigns/as_plain.def) control (want 6 and 13)"; exit 1; }
	for v in merge plain; do python3 check_def_pins.py workarea/assigns/as_$$v.def workarea/assigns/as_$${v}_flat.v | grep -q -- "-- OK$$" || { echo "nangate_merge_assigns: DEF and flat netlist disagree ($$v)"; exit 1; }; done
	[ "$$(grep -c '^ *assign ' workarea/assigns/as_merge_hier.v)" = 3 ] || { echo "nangate_merge_assigns: want the 3 port-joining assigns in the rewritten hierarchy, got $$(grep -c '^ *assign ' workarea/assigns/as_merge_hier.v)"; exit 1; }
	@echo "nangate_merge_assigns: 5 assigns merged, 3 port-joining kept, equivalent, DEF and netlist agree"

# nangate_wire_stack: SPARKSTA_WIRE_MODEL_OF's 4th argument picks the node's
# table for that metal stack ("wire-models"); an empty, absent or unknown stack
# gives "wire-model", and a node with neither gives nothing.  A synthetic
# config: no table is read, only the paths the config names are printed.
WS_CFG = wirestack/stack.config
WS_EQ = @got='$(1)'; [ "$$got" = '$(2)' ] || { echo "nangate_wire_stack: $(3): got '$$got', want '$(2)'"; exit 1; }
nangate_wire_stack:
	$(call WS_EQ,$(call SPARKSTA_WIRE_MODEL_OF,$(WS_CFG),fdry,n1,6Y),/models/n1_6Y.tsv,stack 6Y)
	$(call WS_EQ,$(call SPARKSTA_WIRE_MODEL_OF,$(WS_CFG),fdry,n1,8Y),$(ELECTRON)/models/n1_8Y.tsv,stack 8Y through ELECTRON_HOME)
	$(call WS_EQ,$(call SPARKSTA_WIRE_MODEL_OF,$(WS_CFG),fdry,n1,),/models/n1_default.tsv,empty stack)
	$(call WS_EQ,$(call SPARKSTA_WIRE_MODEL_OF,$(WS_CFG),fdry,n1),/models/n1_default.tsv,no 4th argument)
	$(call WS_EQ,$(call SPARKSTA_WIRE_MODEL_OF,$(WS_CFG),fdry,n1, ),/models/n1_default.tsv,blank stack)
	$(call WS_EQ,$(call SPARKSTA_WIRE_MODEL_OF,$(WS_CFG),fdry,n1,10Y),/models/n1_default.tsv,unknown stack)
	$(call WS_EQ,$(call SPARKSTA_WIRE_MODEL_OF,$(WS_CFG),fdry,n2,6Y),/models/n2_default.tsv,node without wire-models)
	$(call WS_EQ,$(call SPARKSTA_WIRE_MODEL_OF,$(WS_CFG),fdry,n3,6Y),,node without any wire model)
	@ELECTRON_HOME=$(ELECTRON) python3 $(ELECTRON)/3RDBIN/arc_store --config $(WS_CFG) --foundry fdry --node n1 --wire-model --stack 10Y 2>&1 >/dev/null | grep -qF "no wire model for stack '10Y' (has: 6Y 8Y)" || { echo "nangate_wire_stack: an unknown stack was not reported on stderr"; exit 1; }
	@echo "nangate_wire_stack: 6Y, 8Y, empty, absent, blank and unknown stacks pick the right table; an unknown one is reported"

# The legal notice (UTILS/make_notice), AGPL-3.0 5(d).  Checked: all three
# tools print it exactly once, just before "MSG : 000", and it is line 1 of a
# DEF, a netlist and a clones table electron wrote -- files the targets this
# depends on have already read back (read_def + clone_check, read_verilog +
# yosys).  On a build without the notice every check here fails.  The
# startup output goes to <tool>.out, not .log: --cleanlog deletes
# electron.log* in its directory, the one it is being written to.
NOTICE = electron, based on efabless/proton. Portions Copyright (c) 2025-2026 Tenstorrent AI ULC. Licensed under AGPL v3; see LICENSE.txt.
nangate_notice: nangate_clone nangate_escaped
	mkdir -p workarea/notice && printf "exit\n" > workarea/notice/exit.tcl
	for t in electron electron_hier electron_proto; do \
	  ( cd workarea/notice && PATH=/usr/bin:$$PATH $(ELECTRON)/$$t --nogui --cleanlog --nolog -f exit.tcl > $$t.out 2>&1 ); \
	  [ "$$(grep -cxF '$(NOTICE)' workarea/notice/$$t.out)" -eq 1 ] && grep -A1 -xF '$(NOTICE)' workarea/notice/$$t.out | grep -q "MSG : 000" || { echo "nangate_notice: $$t did not print the notice once at startup"; exit 1; }; \
	done
	[ "$$(head -1 workarea/clone/pre.def)" = "# $(NOTICE)" ] || { echo "nangate_notice: line 1 of the written DEF is not the notice"; head -2 workarea/clone/pre.def; exit 1; }
	[ "$$(head -1 workarea/escaped/esc_repaired.v)" = "// $(NOTICE)" ] || { echo "nangate_notice: line 1 of the written netlist is not the notice"; head -2 workarea/escaped/esc_repaired.v; exit 1; }
	[ "$$(head -1 workarea/clone/clone_t.clones.tsv)" = "# $(NOTICE)" ] || { echo "nangate_notice: line 1 of the clones table is not the notice"; head -2 workarea/clone/clone_t.clones.tsv; exit 1; }
	@echo "nangate_notice: printed once by all three tools; line 1 of the DEF, netlist and clones table, each read back"

# Register cloning, phase A (apply_eco CLONE lines, clone_check).  A 23-cell
# design (clone/clone_t.v) is placed; then, from that DEF, ten ECOs that must
# each be refused whole -- a register that is not there, an AND gate, a
# latch, the clock gate, a d0nt_ flop, a clone or net name already taken, D
# as the output, a load from another net, a RESIZE below the CLONE -- and one
# that resizes r1 and then clones r0 and r1 onto their own sites with 4 and 3
# of their loads.  Checked: every refusal, the counts, legalize_flat
# --incremental moving just the two clones, clone_check passing with the
# undo compared to the placed DEF (and naming exactly r1 when cells are
# compared, as r1 was resized), an independent check of the written DEF
# (pins, loads, undo, overlaps in integer DBU); then r0's clone has its D
# moved to another net and both clone_check and the DEF check must fail.
CLONE_REFUSED = no such instance|AND2_X1 is not sequential|DLH_X1 is a latch|CLKGATE_X1 is a clock-gating cell|d0nt_r2: don.t-touch|instance name i0 already taken|net q1 already exists|D is not an output of DFF_X1|n0/A1 is on q1, not on q0|below the CLONE line of r0
nangate_clone:
	rm -rf workarea/clone; mkdir -p workarea/clone
	cd workarea/clone && PATH=/usr/bin:$$PATH $(ELECTRON)/electron --nogui --cleanlog --nolog -f ../../clone/place.tcl > place.log 2>&1
	test -s workarea/clone/pre.def || { echo "nangate_clone: no placement, see workarea/clone/place.log"; exit 1; }
	python3 clone/make_ecos.py workarea/clone/pre.def workarea/clone/eco
	cd workarea/clone && PATH=/usr/bin:$$PATH $(ELECTRON)/electron --nogui --cleanlog --nolog -f ../../clone/apply.tcl > apply.log 2>&1
	[ "$$(grep -cE 'AP_ECO : 003 : 1 problem.*($(CLONE_REFUSED))' workarea/clone/apply.log)" -eq 10 ] || { echo "nangate_clone: not all ten bad ECOs were refused for their reason"; grep "AP_ECO : 003" workarea/clone/apply.log; exit 1; }
	grep -qF "AP_ECO : 004 : 0 buffer(s) added, 0 cell(s) slid aside, 1 resized, 2 register(s) cloned (7 load(s) moved onto the clones, recorded in clone_t.clones.tsv), 7 pin(s) moved" workarea/clone/apply.log || { echo "nangate_clone: the good ECO was not applied as written"; grep "AP_ECO : 004" workarea/clone/apply.log; exit 1; }
	grep -qP '^r1\tr1_cl\tDFFR_X2\t.*\tq1\tq1_cl\t3\tn3/A1 n4/A1 n5/A1$$' workarea/clone/clone_t.clones.tsv || { echo "nangate_clone: r1 was not cloned as the resized cell with its three loads"; cat workarea/clone/clone_t.clones.tsv; exit 1; }
	grep -q "LEGAL : 054 : --incremental: [0-9]* cell(s) already legal and kept, 2 moved" workarea/clone/apply.log || { echo "nangate_clone: legalize_flat --incremental did not move just the two clones"; grep "LEGAL : 054" workarea/clone/apply.log; exit 1; }
	[ "$$(grep -c 'CLN_CHK : 011 : PASS: 2 clone(s)' workarea/clone/apply.log)" -eq 2 ] && grep -qF "CLN_CHK : 011 : PASS: 2 clone(s) are copies of their registers, and undoing them gives pre.def (instance names" workarea/clone/apply.log || { echo "nangate_clone: clone_check did not pass the clones"; grep "CLN_CHK" workarea/clone/apply.log; exit 1; }
	grep -qF "CLN_CHK : 008 : (b) only here:   inst r1 DFFR_X2" workarea/clone/apply.log && grep -qF "CLN_CHK : 010 : FAIL: 2 clone(s), 0 mismatch(es) against the registers, 2 record(s) differ" workarea/clone/apply.log || { echo "nangate_clone: comparing cells did not name exactly the resized r1"; grep "CLN_CHK" workarea/clone/apply.log; exit 1; }
	grep -qF "CLN_CHK : 006 : (a) r0_cl/D: on d1, r0/D is on d0" workarea/clone/apply.log && grep -qF "CLN_CHK : 010 : FAIL: 2 clone(s), 1 mismatch(es)" workarea/clone/apply.log || { echo "nangate_clone: clone_check did not fail the broken clone"; grep "CLN_CHK" workarea/clone/apply.log; exit 1; }
	python3 clone/check_clone.py workarea/clone/pre.def workarea/clone/post.def workarea/clone/clone_t.clones.tsv library/NangateOpenCellLibrary_PDKv1_2_v2008_10.lef
	! python3 clone/check_clone.py workarea/clone/pre.def workarea/clone/broken.def workarea/clone/clone_t.clones.tsv library/NangateOpenCellLibrary_PDKv1_2_v2008_10.lef > workarea/clone/broken.check 2>&1 || { echo "nangate_clone: the DEF check passed the broken clone"; exit 1; }
	grep -qF "FAIL: r0_cl/D on d1, r0/D on d0" workarea/clone/broken.check || { cat workarea/clone/broken.check; echo "nangate_clone: the DEF check failed the broken clone for another reason"; exit 1; }
	@echo "nangate_clone: 10 bad ECOs refused, 2 registers cloned with 7 loads, legal; clone_check and the DEF check pass them and fail the broken one"

# Buffer trees, port-local.  A select fans out to 256 gates inside a child
# module that is instantiated twice and kept as its own module (-flatten_below
# 0); -margin 0.1 makes that load need a tree.  The tree must be built inside
# the shared child definition, on its sel port, so both copies have it and the
# top's driver sees only the tree inputs, and the child's clock, the same
# fanout through a port, is left for CTS.  Checked: the tree is reported and
# is in bt_bank; the repaired netlist reads back to the same instance count
# with no driver left over its limit; yosys parses it.
nangate_buftree: $(NG_SIZING)
	mkdir -p workarea/buftree && find workarea/buftree -mindepth 1 -maxdepth 1 ! -name ".nfs*" -exec rm -rf {} +
	cd workarea/buftree && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../../buftree/buftree.tcl > run.log 2>&1
	awk -F'\t' '$$1=="tree" && $$2=="bt_bank" && $$3=="sel" && $$4 ~ /^256 load/' workarea/buftree/repair.rpt | grep -q . || { echo "nangate_buftree: no tree on bt_bank's sel port, see workarea/buftree/repair.rpt"; exit 1; }
	[ "$$(awk '/^module bt_bank/,/^endmodule/' workarea/buftree/bt_repaired.v | grep -c repdrv_tb_)" -gt 1 ] || { echo "nangate_buftree: the tree is not inside bt_bank"; exit 1; }
	awk -F'\t' '$$1=="tree" && $$3 ~ /clk/' workarea/buftree/repair.rpt | grep -q . && { echo "nangate_buftree: a clock net was given a buffer tree"; exit 1; } || true
	grep -q "RP_DRV : 012 : 2 clock net" workarea/buftree/run.log || { echo "nangate_buftree: the two clock nets (bt_bank.clk and the top clk feeding it) were not both recognised, see workarea/buftree/run.log"; exit 1; }
	cd workarea/buftree && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../../buftree/buftree_rb.tcl > readback.log 2>&1
	grep -q "iteration 1: 0 driver(s) over max_capacitance" workarea/buftree/readback.log || { echo "nangate_buftree: the repaired netlist still has drivers over their limit, see workarea/buftree/readback.log"; exit 1; }
	a=$$(grep "Instance count" workarea/buftree/run.log | tail -1 | grep -oE "[0-9]+$$"); b=$$(grep "Instance count" workarea/buftree/readback.log | tail -1 | grep -oE "[0-9]+$$"); \
	  [ -n "$$a" ] && [ "$$a" = "$$b" ] || { echo "nangate_buftree: repaired $$a instance(s), read back $$b"; exit 1; }
	cd workarea/buftree && yosys -q -p "read_liberty -lib ../../library/NangateOpenCellLibrary_PDKv1_2_v2008_10_slow_conditional_ecsm.lib; read_verilog -noautowire bt_repaired.v; hierarchy -check -top bt_top" > yosys.log 2>&1 || { echo "nangate_buftree: the repaired netlist does not parse, see workarea/buftree/yosys.log"; exit 1; }
	@echo "nangate_buftree: a port-local tree in the shared child, read back clean"

# Buffer trees with mixed loads.  A reset reaches 128 flops in the parent and,
# through their rst ports, 4 copies of a child with 64 flops each.  repair_drive
# must upsize before it builds trees (the child's reset inverters grow, which
# lifts the child's port load over the tree threshold, so the child builds its
# own port-local tree) and give each tree group a buffer that carries it.
# Before both fixes the read-back found 19 inserted buffers over their limit:
# trees sized on pre-upsize loads, and a "largest buffer" that a lexical $b
# turned into the smallest.  Checked: the child's tree, a clean read-back with
# the same instance count, and a netlist yosys parses.
nangate_buftree_mixed: $(NG_SIZING)
	mkdir -p workarea/buftree2 && find workarea/buftree2 -mindepth 1 -maxdepth 1 ! -name ".nfs*" -exec rm -rf {} +
	cd workarea/buftree2 && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../../buftree/buftree2.tcl > run.log 2>&1
	awk -F'\t' '$$1=="tree" && $$2=="bt2_child" && $$3=="rst"' workarea/buftree2/repair.rpt | grep -q . || { echo "nangate_buftree_mixed: no port-local tree on bt2_child's rst, see workarea/buftree2/repair.rpt"; exit 1; }
	cd workarea/buftree2 && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../../buftree/buftree2_rb.tcl > readback.log 2>&1
	grep -q "iteration 1: 0 driver(s) over max_capacitance" workarea/buftree2/readback.log || { echo "nangate_buftree_mixed: the repaired netlist still has drivers over their limit, see workarea/buftree2/readback.log"; exit 1; }
	cd workarea/buftree2 && yosys -q -p "read_liberty -lib ../../library/NangateOpenCellLibrary_PDKv1_2_v2008_10_slow_conditional_ecsm.lib; read_verilog -noautowire bt2_repaired.v; hierarchy -check -top bt2_top" > yosys.log 2>&1 || { echo "nangate_buftree_mixed: the repaired netlist does not parse, see workarea/buftree2/yosys.log"; exit 1; }
	@echo "nangate_buftree_mixed: upsize first, a port-local tree in the child, read back clean"

# A gate whose load is behind assigns.  read_verilog holds an assign as a
# buffer instance and write_verilog writes it back as the assign, so counting
# it as a cell undercounts the load.  The read-back is of the repaired netlist
# flattened by yosys, which merges the assigns into plain nets -- electron's
# own read-back would hold them as buffers again and repeat the mistake.  The
# committed code before the fix saw no violator here; this read-back found one.
nangate_assignload: $(NG_SIZING)
	mkdir -p workarea/assignload && find workarea/assignload -mindepth 1 -maxdepth 1 ! -name ".nfs*" -exec rm -rf {} +
	cd workarea/assignload && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../../assignload/assignload.tcl > run.log 2>&1
	[ "$$(grep -c '^\s*assign' workarea/assignload/al_repaired.v)" -gt 0 ] || { echo "nangate_assignload: no assign in the netlist -- the test no longer tests anything"; exit 1; }
	awk -F'\t' '$$1=="resize" && $$2=="al_src"' workarea/assignload/repair.rpt | grep -q . || { echo "nangate_assignload: the gate behind the assigns was not upsized, see workarea/assignload/repair.rpt"; exit 1; }
	cd workarea/assignload && yosys -q -p "read_liberty -lib ../../library/NangateOpenCellLibrary_PDKv1_2_v2008_10_slow_conditional_ecsm.lib; read_verilog -noautowire al_repaired.v; hierarchy -check -top al_top; flatten; opt_clean -purge; write_verilog -noattr al_flat.v" > yosys.log 2>&1 || { echo "nangate_assignload: the repaired netlist does not flatten, see workarea/assignload/yosys.log"; exit 1; }
	cd workarea/assignload && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../../assignload/assignload_rb.tcl > readback.log 2>&1
	grep -q "iteration 1: 0 driver(s) over max_capacitance" workarea/assignload/readback.log || { echo "nangate_assignload: flattened, the repaired netlist still has a driver over its limit, see workarea/assignload/readback.log"; exit 1; }
	@echo "nangate_assignload: the load behind assigns counted, clean once they are merged"

# fix_multiple_port_nets on the same design: the child's seven port-to-port
# aliases and its feedthrough become buffers, the written child has no assign
# left, and the netlist reads back to the same instances with nothing over its
# limit.
nangate_mpn: $(NG_SIZING)
	mkdir -p workarea/mpn && find workarea/mpn -mindepth 1 -maxdepth 1 ! -name ".nfs*" -exec rm -rf {} +
	cd workarea/mpn && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../../assignload/mpn.tcl > run.log 2>&1
	[ "$$(awk -F'\t' '$$6=="port to port"' workarea/mpn/mpn.rpt | wc -l)" -eq 7 ] && [ "$$(awk -F'\t' '$$6=="feedthrough"' workarea/mpn/mpn.rpt | wc -l)" -eq 1 ] || { echo "nangate_mpn: expected 7 port-to-port assigns and 1 feedthrough made buffers, see workarea/mpn/mpn.rpt"; exit 1; }
	[ "$$(awk '/^module al_src/,/^endmodule/' workarea/mpn/al_mpn.v | grep -c '^\s*assign')" -eq 0 ] || { echo "nangate_mpn: al_src still has assigns, see workarea/mpn/al_mpn.v"; exit 1; }
	[ "$$(awk '/^module al_src/,/^endmodule/' workarea/mpn/al_mpn.v | grep -c fmpn_buf_)" -eq 8 ] || { echo "nangate_mpn: al_src does not have the 8 buffers, see workarea/mpn/al_mpn.v"; exit 1; }
	cd workarea/mpn && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../../assignload/mpn_rb.tcl > readback.log 2>&1
	grep -q "iteration 1: 0 driver(s) over max_capacitance" workarea/mpn/readback.log || { echo "nangate_mpn: the netlist read back has a driver over its limit, see workarea/mpn/readback.log"; exit 1; }
	a=$$(grep "Instance count" workarea/mpn/run.log | tail -1 | grep -oE "[0-9]+$$"); b=$$(grep "Instance count" workarea/mpn/readback.log | tail -1 | grep -oE "[0-9]+$$"); \
	  [ -n "$$a" ] && [ "$$a" = "$$b" ] || { echo "nangate_mpn: wrote $$a instance(s), read back $$b"; exit 1; }
	cd workarea/mpn && yosys -q -p "read_liberty -lib ../../library/NangateOpenCellLibrary_PDKv1_2_v2008_10_slow_conditional_ecsm.lib; read_verilog -noautowire al_mpn.v; hierarchy -check -top al_top" > yosys.log 2>&1 || { echo "nangate_mpn: the netlist does not parse, see workarea/mpn/yosys.log"; exit 1; }
	@echo "nangate_mpn: port assigns made buffers, written as cells, read back clean"

# $display / $write in RTL must not reach a gate netlist.  yosys keeps them as
# $print cells through every pass and write_verilog puts them back as initial
# or always blocks; a clocked one also keeps alive the logic its arguments read.
# rtls/print/print.sv has both kinds, in the top and in a child instantiated
# twice; hier_synthesis and synthesize must each write a netlist with no
# initial, always or $write, and without the XOR that only fed the $display.
# From an empty directory: hier_synthesis resumes from an hs/design.il and an
# hs/cells.v it finds, so a stale one would be tested instead of the code.
nangate_print:
	mkdir -p workarea/print && find workarea/print -mindepth 1 -maxdepth 1 ! -name ".nfs*" -exec rm -rf {} +
	cd workarea/print && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../../print/print.tcl > run.log 2>&1
	for f in workarea/print/print_hier.v workarea/print/flat/print_top.vg; do \
	  test -s $$f || { echo "nangate_print: $$f was not written"; exit 1; }; \
	  if grep -qE 'initial|always|\$$write|\$$display' $$f; then echo "nangate_print: $$f has simulation code left in it"; exit 1; fi; \
	  if grep -qE 'X(N)?OR' $$f; then echo "nangate_print: $$f kept the logic that only fed a \$$display"; exit 1; fi; \
	done
	@echo "nangate_print: no simulation code in either netlist"

nangate_both: nangate_flat nangate_hier
nangate_all:  plan_kb_init block_legalize_pairs nangate_block_pairs nangate_plan_blocks nangate_plan_audit nangate_plan_walk nangate_plan_loop nangate_plan_verify nangate_batch_refuse nangate_hp_args nangate_clone nangate_hstack_area nangate_macro_legal nangate_blackbox nangate_bbwidth nangate_aldff nangate_elabtask nangate_addchain nangate_clockgate nangate_methods undefined_mod nangate_keptsub rtl_patch_headers nangate_rowstart nangate_multirow_rows nangate_physcells nangate_lef_once nangate_physwall nangate_portline nangate_fill nangate_klayout nangate_pg nangate_pg_lef nangate_escaped nangate_ungroup_escaped nangate_def_names nangate_def_pins nangate_merge_assigns nangate_wire_stack nangate_buftree nangate_buftree_mixed nangate_assignload nangate_mpn nangate_flat nangate_hier nangate_recurse nangate_recurse_qp nangate_keep_shapes nangate_ungroup nangate_fixed_fp nangate_l_die nangate_legal_keepout nangate_legal_obstacles nangate_macro_halo nangate_macro_rules nangate_macro_band nangate_fp_def nangate_held_macros nangate_stray_cells nangate_flatten_below nangate_dissolve nangate_recurse_hl nangate_rtl_hier nangate_dead_logic nangate_bbox_hier nangate_print nangate_sgraph nangate_repeat nangate_replace_auto nangate_notice

# The container the targets above need.  apptainer shell inherits DISPLAY,
# which is what lets the electron GUI open.
app:
	apptainer shell $(SPARKSTA_BINDS) --bind /home/$$USER:/home/$$USER \
	  --env ELECTRON_HOME=$(ELECTRON_HOME) --env PYSPARK_HOME=$(PYSPARK_HOME) \
	  $(PPSIF)

#-----------------------------------------------------------------------------
# Timing graphs.  Synthesis writes one (nangate_rtl_hier), and so does every
# placement that ends legalized (nangate_flat, nangate_recurse): the same
# write_sgraph, before and after, so segment timing can run at both points.
#
#   nangate_sgraph    checks the graphs exist and that placement put real
#                     locations in them; part of nangate_all, costs nothing
#   nangate_store     the Nangate library as a Spark arc store, built once where
#                     CONFIG/library.config's sta-arc-store says, in seconds
#   nangate_sparksta  segment timing on Spark of the synthesis graph and the
#                     placed one; needs PYSPARK=<pyspark_cad checkout>
#   nangate_advise    Photon's optimisation advisor (repeaters, sizing) on the
#                     placed graph; needs PYSPARK
#   nangate_apply     electron applies that advice to the placed design and
#                     writes a new graph; with PYSPARK, re-timed against the advice
#   nangate_repeat    electron builds repeater trees on the 20 largest nets of the
#                     legal placement, as if advised, and an independent check of
#                     the DEF proves every sink still reached and no overlaps;
#                     with PYSPARK, the repeated graph is timed
#-----------------------------------------------------------------------------
NG_LIB   = $(ELECTRON)/TESTS/library/NangateOpenCellLibrary_PDKv1_2_v2008_10_slow_conditional_ecsm.lib
NG_STORE = $(call SPARKSTA_STORE_OF,$(ELECTRON)/CONFIG/library.config,nangate,45nm,6)
NG_PERIOD ?= 20

nangate_sgraph:
	test -s workarea/vedic_16x16.synth.sgraph || { echo "nangate_sgraph: no synthesis graph from nangate_rtl_hier"; exit 1; }
	grep -q "^NETS" workarea/vedic_16x16.synth.sgraph || { echo "nangate_sgraph: synthesis graph has no edges"; exit 1; }
	for f in place recurse; do \
	  test -s workarea/vedic_16x16.$$f.sgraph || { echo "nangate_sgraph: no vedic_16x16.$$f.sgraph"; exit 1; }; \
	  grep -v " UND" workarea/vedic_16x16.$$f.sgraph | grep -q "^NETS" || { echo "nangate_sgraph: vedic_16x16.$$f.sgraph has no placed rows"; exit 1; }; \
	done
	for f in synth place recurse; do \
	  grep -qE "^DBU [1-9][0-9]*$$" workarea/vedic_16x16.$$f.sgraph || { echo "nangate_sgraph: vedic_16x16.$$f.sgraph has no DBU line"; exit 1; }; \
	done
	@echo "nangate_sgraph: synthesis and placement graphs written, placement carries locations and its DBU"

nangate_store: $(NG_STORE)/arcs

$(NG_STORE)/arcs:
	mkdir -p workarea && echo $(NG_LIB) > workarea/nangate_libs.txt
	$(call SPARKSTA_STORE_FROM,workarea/nangate_libs.txt,$(NG_STORE))

nangate_sparksta: nangate_store
	$(call SPARKSTA,workarea/vedic_16x16.synth.sgraph,$(NG_STORE),slow,$(NG_PERIOD),workarea/sta/vedic_16x16.synth.seg.tsv)
	$(call SPARKSTA,workarea/vedic_16x16.place.sgraph,$(NG_STORE),slow,$(NG_PERIOD),workarea/sta/vedic_16x16.place.seg.tsv)

# Photon's optimisation advisor on the placed graph (needs PYSPARK too).  At
# NG_ADVISE_PERIOD most paths fail, so there are nets to repeat and cells to
# resize; the test library has no Vt column, hence VTS any.  Checked: every
# advice file is written, the summary has its three timings, and sizing ran.
NG_ADVISE_PERIOD ?= 2
nangate_advise: SPARKSTA_CELLS = $(NG_SIZING)
nangate_advise: SPARKSTA_VTS = any
nangate_advise: SPARKSTA_ROUNDS = 2
nangate_advise: SPARKSTA_ADVISE_MEM = 4g
nangate_advise: nangate_store $(NG_SIZING)
	$(call SPARKSTA_ADVISE,workarea/vedic_16x16.place.sgraph,$(NG_STORE),slow,$(NG_ADVISE_PERIOD),workarea/sta/vedic_16x16.advise)
	@if [ -n "$(PYSPARK)" ]; then \
	  for f in summary.txt nets.tsv repeaters.tsv size_rounds.txt resize.tsv; do \
	    test -s workarea/sta/vedic_16x16.advise.$$f -o -s workarea/sta/vedic_16x16.advise.$$f.gz || { echo "nangate_advise: no vedic_16x16.advise.$$f[.gz]"; exit 1; }; done; \
	  [ "$$(grep -cE '^  (no wires|wires, unbuffered|wires, ideal repeaters) ' workarea/sta/vedic_16x16.advise.summary.txt)" -eq 3 ] || { echo "nangate_advise: summary lacks its three timings"; exit 1; }; \
	  grep -q "^  best:" workarea/sta/vedic_16x16.advise.size_rounds.txt || { echo "nangate_advise: sizing did not finish"; exit 1; }; \
	  echo "nangate_advise: wire plan and sizing advice written"; fi

# Applying the advice in electron: the legal placement restored onto the
# elaborated netlist (read_def --components keeps connectivity), the resizes
# applied to the flat database, legalize_flat --incremental, a new graph.
# Checked: every advised resize applied; the graph has the same edges as the
# placed one (a resize changes cells, not connectivity); and, with PYSPARK,
# Photon's re-time of the applied design BEFORE legalizing is within 75 ps of
# the WNS the advisor predicted -- not closer, because advise times a resize
# at the old cell's pins and the graph has the new, wider cell's (the worst
# wire went 38 -> 50 ps here; -10.044 against -9.990).  Legalization's cost is reported, not
# checked: advise sizes with no room limit, so the upsizes overlap and
# legalize_flat --incremental moves neighbours -- 11 cells, 16 um on average
# and 56 um at worst on this placement, 216 ps of WNS.  The check used to be on
# the legalized design and held while those moves were small.
nangate_apply: nangate_advise
	cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../apply/apply.tcl > apply.log 2>&1
	n=$$(zcat -f $$(ls workarea/sta/vedic_16x16.advise.resize.tsv workarea/sta/vedic_16x16.advise.resize.tsv.gz 2>/dev/null | head -1) | grep -vc '^inst'); \
	  grep -q "AP_ADV : 005 : $$n resize(s) applied" workarea/apply.log || { echo "nangate_apply: not every one of the $$n advised resize(s) applied, see workarea/apply.log"; exit 1; }
	[ "$$(grep -c '^NETS' workarea/vedic_16x16.applied.sgraph)" -eq "$$(grep -c '^NETS' workarea/vedic_16x16.place.sgraph)" ] || { echo "nangate_apply: the applied graph's edges differ from the placed one"; exit 1; }
	@if [ -n "$(PYSPARK)" ]; then \
	  $(MAKE) --no-print-directory nangate_apply_sta; \
	  p=$$(grep "^  best:" workarea/sta/vedic_16x16.advise.size_rounds.txt | awk '{print $$3}'); \
	  b=$$(tr '\r' '\n' < workarea/sta/vedic_16x16.prelegal.seg.tsv.log | grep -oE "photon: period [0-9.]+ +WNS -?[0-9.]+" | awk '{print $$NF}'); \
	  a=$$(tr '\r' '\n' < workarea/sta/vedic_16x16.applied.seg.tsv.log | grep -oE "photon: period [0-9.]+ +WNS -?[0-9.]+" | awk '{print $$NF}'); \
	  awk -v p=$$p -v a=$$b 'BEGIN{d=a-p; if(d<0)d=-d; exit !(d <= 0.075)}' || { echo "nangate_apply: re-timed WNS $$b ns before legalizing is not within 75 ps of the predicted $$p"; exit 1; }; \
	  echo "nangate_apply: advice applied, re-timed WNS $$b ns against $$p predicted; $$a ns once legalized ($$(grep -o 'LEGAL : 054 : .*' workarea/apply.log | sed 's/.*kept, //'))"; \
	else echo "nangate_apply: advice applied (set PYSPARK to re-time it)"; fi
nangate_apply_sta: nangate_store
	$(call SPARKSTA,workarea/vedic_16x16.prelegal.sgraph,$(NG_STORE),slow,$(NG_ADVISE_PERIOD),workarea/sta/vedic_16x16.prelegal.seg.tsv)
	$(call SPARKSTA,workarea/vedic_16x16.applied.sgraph,$(NG_STORE),slow,$(NG_ADVISE_PERIOD),workarea/sta/vedic_16x16.applied.seg.tsv)

# The advice on this design repeats nothing -- its nets are all short -- so the
# test asks for 3 repeaters on each of its 20 largest nets, with a 40 um
# "hpwl" (a 10 um segment) and fanout 2, to get trees several levels deep.
nangate_repeat:
	test -s workarea/vedic_16x16.legal.def || { echo "nangate_repeat: no legal placement, run nangate_flat"; exit 1; }
	{ printf 'net\thpwl_um\trepeaters\trepeater_cell\n'; \
	  awk '/^NETS/{f=1;next} /^END NETS/{f=0} \
	       f && /^ *- /{if(n!="")print c"\t"n; n=$$2; c=0; next} f && /^\t\(/{c++} END{if(n!="")print c"\t"n}' \
	    workarea/vedic_16x16.legal.def | sort -k1,1nr -k2,2 | head -20 | awk '{print $$2"\t40\t3\tBUF_X4"}'; \
	} > workarea/repeat.nets.tsv
	cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../apply/repeat.tcl > repeat.log 2>&1
	grep -q "AP_ADV : 011 : 20 net(s) of 20" workarea/repeat.log || { echo "nangate_repeat: not all 20 nets repeated, see workarea/repeat.log"; grep "AP_ADV" workarea/repeat.log; exit 1; }
	python3 apply/check_repeat.py workarea/vedic_16x16.legal.def workarea/vedic_16x16.repeated.def \
	  library/NangateOpenCellLibrary_PDKv1_2_v2008_10.lef
	[ "$$(grep -c '^NETS' workarea/vedic_16x16.repeated.sgraph)" -gt "$$(grep -c '^NETS' workarea/vedic_16x16.place.sgraph)" ] || { echo "nangate_repeat: the repeated graph has no more edges than the placed one"; exit 1; }
	@if [ -n "$(PYSPARK)" ]; then \
	  $(MAKE) --no-print-directory nangate_repeat_sta && \
	  tr '\r' '\n' < workarea/sta/vedic_16x16.repeated.seg.tsv.log | grep -E "photon: period" | tail -1; fi
	@echo "nangate_repeat: $$(grep -oE 'AP_ADV : 011 : .*' workarea/repeat.log | cut -c16-)"
# The same with SPARKSTA_ROOM=push: a cell grows into the space beside it and
# Photon pushes its neighbours aside itself, so the rows stay legal -- the
# ECO's MOVE lines carry the pushes, and legalize_flat must find nothing to
# move.  The overlap check is the independent proof.
nangate_photon_repeat_push: SPARKSTA_CELLS = $(NG_SIZING)
nangate_photon_repeat_push: SPARKSTA_VTS = any
nangate_photon_repeat_push: SPARKSTA_WIRE_RC = 2000 0.2
nangate_photon_repeat_push: SPARKSTA_ADVISE_MEM = 4g
nangate_photon_repeat_push: SPARKSTA_SIZE_ROUNDS = 2
nangate_photon_repeat_push: SPARKSTA_ROOM = push 16
nangate_photon_repeat_push: nangate_store $(NG_SIZING)
	test -s workarea/vedic_16x16.phys.sgraph || { echo "nangate_photon_repeat_push: run nangate_photon_repeat first"; exit 1; }
	$(call SPARKSTA_REPEAT,workarea/vedic_16x16.phys.sgraph,$(NG_STORE),slow,$(NG_ADVISE_PERIOD),workarea/sta/vedic_16x16.push)
	@if [ -n "$(PYSPARK)" ]; then \
	  grep -q "neighbour(s) pushed aside" workarea/sta/vedic_16x16.push.repeat.txt || { echo "nangate_photon_repeat_push: Photon did not size with pushing"; exit 1; }; \
	  cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../apply/eco_push.tcl > eco_push.log 2>&1; cd ..; \
	  r=$$(grep -c '^RESIZE' workarea/sta/vedic_16x16.push.eco.tsv); m=$$(grep -c '^MOVE' workarea/sta/vedic_16x16.push.eco.tsv); \
	  grep -q "AP_ECO : 004 : .* $$m cell(s) slid aside, $$r resized" workarea/eco_push.log || { echo "nangate_photon_repeat_push: the ECO's $$r resize(s) and $$m move(s) were not applied, see workarea/eco_push.log"; grep "AP_ECO" workarea/eco_push.log; exit 1; }; \
	  grep "LEGAL : 054" workarea/eco_push.log | tail -1 | grep -q "already legal and kept, 0 moved" || { echo "nangate_photon_repeat_push: Photon's ECO left cells for the legalizer"; grep "LEGAL : 05[45]" workarea/eco_push.log; exit 1; }; \
	  python3 apply/check_repeat.py workarea/vedic_16x16.legal.def workarea/vedic_16x16.push.def library/NangateOpenCellLibrary_PDKv1_2_v2008_10.lef || exit 1; \
	  echo "nangate_photon_repeat_push: $$r cell(s) resized, $$m pushed aside by Photon, legal as written"; fi

# Flops whose async reset loads a signal (aldff/aldff.sv): hier_synthesis must
# map them to set/clear flops (DFFRS) and read the netlist back whole; and a
# netlist holding an always block must make read_verilog stop with an error
# that names the line, not drop what follows in silence.  Flops are named after
# their register (q_reg), not _123_.
# hier_synthesis -clockgate: a 16-bit register with a write enable gets one
# clock gate (enable on its E, scan enable tied low) and 16 flops on the gated
# clock with no hold mux; a 2-bit register is below -clockgate_min 4 and keeps
# its 2 muxes; a counter with no enable stays on the clock.  A 4-bit latch
# written `if (g) l <= dl` takes dl straight, no AND of g and dl ahead of it.
nangate_clockgate:
	mkdir -p workarea && rm -rf workarea/hs_cg
	cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../clockgate/synth.tcl > cg.log 2>&1
	grep -q "HR_SYN : 095 : clock gating" workarea/cg.log || { echo "nangate_clockgate: hier_synthesis did not take -clockgate"; grep ERROR workarea/cg.log | head -3; exit 1; }
	test $$(zcat workarea/cg.vg.gz | grep -c "^\s*CLKGATETST_X1 ") -eq 1 || { echo "nangate_clockgate: expected exactly 1 clock gate"; exit 1; }
	zcat workarea/cg.vg.gz | tr -s ' \n' ' ' | grep -q "CLKGATETST_X1 [^ ]* ( .CK(clk), .E(we), .GCK([^)]*), .SE(1'h0) )" || { echo "nangate_clockgate: the clock gate is not clk / we with its scan enable low"; exit 1; }
	test $$(zcat workarea/cg.vg.gz | grep -c "^\s*MUX2_X1 ") -eq 2 || { echo "nangate_clockgate: expected the 2 hold muxes of the register below the minimum, no more"; exit 1; }
	test $$(zcat workarea/cg.vg.gz | grep -c "\.CK(clk)") -eq 7 || { echo "nangate_clockgate: expected 7 pins on the ungated clock (the gate, 2 + 4 flops)"; exit 1; }
	test $$(zcat workarea/cg.vg.gz | tr -s ' \n' ' ' | grep -o "DLH_X1 [^;]*;" | grep -c "\.D(dl\[[0-3]\])") -eq 4 || { echo "nangate_clockgate: the 4 latches do not take dl straight (an AND with the enable ahead of them?)"; exit 1; }
	grep -q "Instance count : 38" workarea/cg.log || { echo "nangate_clockgate: the netlist did not read back whole"; grep "Instance count" workarea/cg.log; exit 1; }
	@echo "nangate_clockgate: one clock gate for the 16 enabled flops, no hold muxes on them; 2 muxes below the minimum; latches take their data straight"

# nangate_methods: hier_synthesis -synth_methods pmux,fa against the plain
# run of one module.  The 64-entry variable index becomes a decoded AND-OR
# (AOI22s, no mux tree), the eight gate-level full adders become eight
# full-adder cells, and module_equiv proves the two netlists the same logic
# -- and, given one gate input tied off, proves them different.
nangate_methods:
	mkdir -p workarea && rm -rf workarea/hs_m0 workarea/hs_m1
	cd workarea && for v in 0 1; do PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../methods/synth$$v.tcl > m$$v.log 2>&1; done
	grep -q "HR_SYN : 097 : synthesis methods" workarea/m1.log || { echo "nangate_methods: hier_synthesis did not take -synth_methods"; grep ERROR workarea/m1.log | head -3; exit 1; }
	test $$(grep -c "^\s*FA_X1 " workarea/hs_m1/netlists/m.v) -eq 8 || { echo "nangate_methods: expected 8 full-adder cells with fa"; exit 1; }
	test $$(grep -c "^\s*FA_X1 " workarea/hs_m0/netlists/m.v) -eq 0 || { echo "nangate_methods: full-adder cells without fa"; exit 1; }
	test $$(grep -c "^\s*AOI22_X1 " workarea/hs_m1/netlists/m.v) -ge 128 || { echo "nangate_methods: the index is not a decoded AND-OR with pmux"; exit 1; }
	cd workarea && PATH=/usr/bin:$$PATH python3 $(ELECTRON)/3RDBIN/module_equiv --gold hs_m0/netlists/m.v --gate hs_m1/netlists/m.v --top m --liberty ../library/NangateOpenCellLibrary_PDKv1_2_v2008_10_slow_conditional_ecsm.lib --log m_equiv.log
	python3 -c "import re,sys; s=open(sys.argv[1]).read(); open(sys.argv[2],'w').write(re.sub(r'\.A1\([^)]*\)', '.A1(1\'h0)', s, count=1))" workarea/hs_m1/netlists/m.v workarea/m_mut.v
	cd workarea && ! PATH=/usr/bin:$$PATH python3 $(ELECTRON)/3RDBIN/module_equiv --gold hs_m0/netlists/m.v --gate m_mut.v --top m --liberty ../library/NangateOpenCellLibrary_PDKv1_2_v2008_10_slow_conditional_ecsm.lib --log m_mut_equiv.log > /dev/null || { echo "nangate_methods: module_equiv proved a mutated netlist equivalent"; exit 1; }
	@echo "nangate_methods: pmux decodes the index into an AND-OR, fa maps 8 full adders, the netlists proven equivalent and a mutant not"

# A popcount written as a loop (addchain/addchain.sv) unrolls into a chain of
# 15 adders, each fed by the last.  hier_synthesis must merge it into one
# adder tree -- its probe names exactly the popcount's output, not the
# 3-operand sum beside it, which stays plain adders -- and the result must be
# shallower than the chain (37 gate levels before, 30 after) and proven the
# same logic as the RTL; a netlist with one gate input tied off must not be.
nangate_addchain:
	mkdir -p workarea && rm -rf workarea/hs_addchain
	cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../addchain/synth.tcl > addchain.log 2>&1
	test "$$(cat workarea/hs_addchain/netlists/addchain.v.addchain.sel 2>/dev/null)" = "addchain/n" || { echo "nangate_addchain: the probe should name the popcount output alone"; cat workarea/hs_addchain/netlists/addchain.v.addchain.sel; grep ERROR workarea/addchain.log | head -3; exit 1; }
	cd workarea && /opt/oss-cad-suite/bin/yosys -q -s ../addchain/check.ys > addchain_check.log 2>&1 || { echo "nangate_addchain: the netlist is not the RTL's logic"; grep -m3 ERROR addchain_check.log; exit 1; }
	test $$(grep -o 'length=[0-9]*' workarea/addchain.ltp | cut -d= -f2) -le 33 || { echo "nangate_addchain: still a chain"; cat workarea/addchain.ltp | head -2; exit 1; }
	cp workarea/addchain.vg workarea/addchain.good.vg
	python3 -c "import re,sys; s=open(sys.argv[1]).read(); open(sys.argv[1],'w').write(re.sub(r'\.A1\([^)]*\)', '.A1(1\'h0)', s, count=1))" workarea/addchain.vg
	cd workarea && ! /opt/oss-cad-suite/bin/yosys -q -s ../addchain/check.ys > addchain_mut.log 2>&1 || { echo "nangate_addchain: a mutated netlist was proven equivalent"; exit 1; }
	mv workarea/addchain.good.vg workarea/addchain.vg
	@echo "nangate_addchain: the popcount chain became a tree ($$(grep -o 'length=[0-9]*' workarea/addchain.ltp)), the 3-operand sum untouched, proven equivalent to the RTL and a mutant not"

nangate_aldff:
	mkdir -p workarea
	cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../aldff/synth.tcl > aldff.log 2>&1
	grep -q "HR_SYN : 030 : 3 sequential (2 DFFRS_" workarea/aldff.log || { echo "nangate_aldff: the async-load flops were not mapped to set/clear flops"; grep "HR_SYN : 030\|ERROR" workarea/aldff.log; exit 1; }
	! zcat workarea/aldff.vg.gz | grep -qE "^\s*(always|initial)" || { echo "nangate_aldff: behavioural code in the netlist"; exit 1; }
	! zcat workarea/aldff.vg.gz | grep -E "^\s+(DFF|DLH|DLL)\w* _[0-9]+_ \(" || { echo "nangate_aldff: a flop is named _123_, not after its register (--name_registers is the default)"; exit 1; }
	grep -q "Instance count : 17" workarea/aldff.log || { echo "nangate_aldff: the netlist did not read back whole"; grep "Instance count" workarea/aldff.log; exit 1; }
	cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../aldff/read_always.tcl > read_always.log 2>&1
	grep -q "ERROR-PAR-VERI : 018 : line 4 of" workarea/read_always.log || { echo "nangate_aldff: read_verilog did not report the always block"; exit 1; }
	@echo "nangate_aldff: async-load flops mapped to set/clear flops, read back whole; an always block in a netlist is an error naming its line"

# Elaboration-time system tasks at module item level (elabtask/elabtask.sv):
# $info and $warning in a generate-if, nested two deep, and in the top module
# outside any generate.  The plugin used to stop at the first one with
# "Feature unimplemented ... AST kind ElabSystemTask"; patched
# (INSTALL/slang/elab-system-task.patch) they are messages and build nothing.
# notask.sv is the same file with those lines blanked, so line numbers match:
# the elaborated RTLIL (source file names aside) and the gate netlist must be
# identical to it.  A $fatal in an untaken branch is never elaborated; one in
# a taken branch (elabtask/fatal.sv) must still fail with no netlist.
# The hs_* directories go first: hier_synthesis does not re-elaborate when
# <out>/design.il exists, so a stale one passes this test on any plugin.
# Control: ELECTRON_SLANG_PLUGIN=<a plugin without the patch> fails it.
nangate_elabtask:
	mkdir -p workarea
	rm -rf workarea/hs_elabtask workarea/hs_notask workarea/hs_fatal workarea/elabtask.vg.gz workarea/notask.vg.gz workarea/fatal.vg.gz
	sed -E 's/^\s*\$$(info|warning)\(.*\);\s*$$//' elabtask/elabtask.sv > workarea/notask.sv
	! cmp -s elabtask/elabtask.sv workarea/notask.sv || { echo "nangate_elabtask: no task line was blanked"; exit 1; }
	cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../elabtask/elabtask.tcl > elabtask.log 2>&1
	! grep -q "ElabSystemTask" workarea/hs_elabtask/elaborate.log || { echo "nangate_elabtask: the plugin refused an elaboration-time task"; grep -m1 "unimplemented" workarea/hs_elabtask/elaborate.log; exit 1; }
	grep -qF 'note: $$info encountered: elab_leaf: W=4, inverting' workarea/hs_elabtask/elaborate.log || { echo "nangate_elabtask: the generate-if \$$info is not in the log"; exit 1; }
	grep -qF 'warning: $$warning encountered: elab_leaf: nested warning, W=4' workarea/hs_elabtask/elaborate.log || { echo "nangate_elabtask: the nested \$$warning is not in the log"; exit 1; }
	grep -qF 'note: $$info encountered: elab_leaf: W=6, plain' workarea/hs_elabtask/elaborate.log || { echo "nangate_elabtask: the else-branch \$$info is not in the log"; exit 1; }
	grep -qF 'note: $$info encountered: elabtask: top-level info' workarea/hs_elabtask/elaborate.log || { echo "nangate_elabtask: the top-level \$$info is not in the log"; exit 1; }
	! grep -q "too wide" workarea/hs_elabtask/elaborate.log || { echo "nangate_elabtask: the untaken branch's \$$fatal was elaborated"; exit 1; }
	grep -q "Instance count : 10" workarea/elabtask.log || { echo "nangate_elabtask: the netlist did not read back whole"; grep "Instance count\|ERROR" workarea/elabtask.log; exit 1; }
	cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../elabtask/notask.tcl > notask.log 2>&1
	sed -E 's#"[^"]*\.sv:#"SRC:#' workarea/hs_elabtask/design.il > workarea/elabtask.il.cmp
	sed -E 's#"[^"]*\.sv:#"SRC:#' workarea/hs_notask/design.il > workarea/notask.il.cmp
	cmp workarea/elabtask.il.cmp workarea/notask.il.cmp || { echo "nangate_elabtask: the elaborated RTLIL differs from the design without the task lines"; exit 1; }
	zcat workarea/elabtask.vg.gz > workarea/elabtask.vg.cmp; zcat workarea/notask.vg.gz > workarea/notask.vg.cmp
	cmp workarea/elabtask.vg.cmp workarea/notask.vg.cmp || { echo "nangate_elabtask: the netlist differs from the design without the task lines"; exit 1; }
	cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../elabtask/fatal.tcl > fatal.log 2>&1; true
	test ! -f workarea/fatal.vg.gz || { echo "nangate_elabtask: a netlist was written past a \$$fatal"; exit 1; }
	grep -qF 'error: $$fatal encountered: elab_leaf: W=4 is refused' workarea/hs_fatal/elaborate.log || { echo "nangate_elabtask: the \$$fatal was not reported as an error"; tail -5 workarea/hs_fatal/elaborate.log; exit 1; }
	grep -q "HR_SYN : 044" workarea/fatal.log || { echo "nangate_elabtask: hier_synthesis did not stop at the failed elaboration"; exit 1; }
	@echo "nangate_elabtask: \$$info/\$$warning logged and dropped, RTLIL and netlist identical without them; a taken \$$fatal fails elaboration"

# An instantiated module with no definition and no stub (a memory macro or a
# custom cell nobody wrote a stub for).  yosys-slang's --ignore-unknown-modules
# used to turn it into an empty box that was optimised away with its fan-out and
# no error.  Default: hier_synthesis fails and writes no netlist; --allow_unknown
# keeps the old behaviour.
.PHONY: undefined_mod
undefined_mod:
	mkdir -p workarea
	cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../undefined_mod/strict.tcl > unknown_strict.log 2>&1; true
	test ! -f workarea/strict.vg.gz || { echo "undefined_mod: a netlist was written for a design with an undefined module"; exit 1; }
	grep -q "HR_SYN : 090" workarea/unknown_strict.log || { echo "undefined_mod: strict mode did not say it is on"; exit 1; }
	grep -qi "unknown module.*macro\|macro.*unknown" workarea/hs_strict/elaborate.log || { echo "undefined_mod: the elaboration log does not name the undefined module"; exit 1; }
	cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../undefined_mod/allow.tcl > unknown_allow.log 2>&1; true
	test -f workarea/allow.vg.gz || grep -q "HR_SYN : 067" workarea/unknown_allow.log || { echo "undefined_mod: --allow_unknown neither wrote a netlist nor said the plugin refuses it"; tail -5 workarea/unknown_allow.log; exit 1; }
	@echo "undefined_mod: an undefined module is an error by default and an empty box with --allow_unknown on a plugin that takes it"

# A stand-in kept with keep_hierarchy (keptsub/kept.sv), under -flatten_below
# so it is absorbed, used under two parents that are boundaries.  Each
# parent's netlist then holds two modules, the stand-in first.  Checked:
# (1) each parent's .ports is that parent's own ports, so the top reads them
#     (released tools: "Module \ks_mid2 ... is not part of the design");
# (2) the joined netlist defines the stand-in once (released join, fed good
#     netlists: yosys "Re-definition of module \ks_a_stub");
# (3) yosys reads the joined netlist whole: 249 cells, 40 flops, and electron
#     reads it back to 249 + its 1 assign buffer;
# (4) the same with only the top a boundary: the top's file holds the
#     stand-in first, and --verify must find the top in it;
# (5) the join refuses two DIFFERENT definitions under one name.
KS_LIB = ../library/NangateOpenCellLibrary_PDKv1_2_v2008_10_slow_conditional_ecsm.lib
nangate_keptsub:
	mkdir -p workarea && rm -rf workarea/hs_keptsub workarea/hs_keptsub_top workarea/keptsub_clash workarea/keptsub.vg.gz workarea/keptsub_top.vg.gz
	cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../keptsub/synth.tcl > keptsub.log 2>&1
	! grep -q "ERROR" workarea/keptsub.log || { echo "nangate_keptsub: hier_synthesis failed"; grep ERROR workarea/keptsub.log | head -3; exit 1; }
	for m in ks_mid1 ks_mid2; do grep -q "^module $$m(" workarea/hs_keptsub/netlists/$$m.ports || { echo "nangate_keptsub: $$m.ports is not $$m's"; exit 1; }; done
	test "$$(grep -c '^module ks_a_stub(' workarea/hs_keptsub/netlists/ks_mid1.v workarea/hs_keptsub/netlists/ks_mid2.v | grep -c ':1$$')" -eq 2 || { echo "nangate_keptsub: the stand-in is not in both parents' netlists (the case is not exercised)"; exit 1; }
	test "$$(grep -c '^module ks_a_stub(' workarea/hs_keptsub/netlist.v)" -eq 1 || { echo "nangate_keptsub: the joined netlist does not define the stand-in exactly once"; exit 1; }
	grep -q "HR_SYN : 099 : 1 module definition(s) held by more than one netlist" workarea/keptsub.log || { echo "nangate_keptsub: the join did not report the shared definition"; exit 1; }
	cd workarea && yosys -q -p "read_liberty -lib $(KS_LIB); read_verilog hs_keptsub/netlist.v; hierarchy -check -top ks_top; flatten; select -assert-count 249 t:* t:\$$scopeinfo %d; select -assert-count 40 t:DFF_X2" > keptsub_yosys.log 2>&1 || { echo "nangate_keptsub: yosys does not read the joined netlist to 249 cells, 40 flops; see workarea/keptsub_yosys.log"; exit 1; }
	grep -q "Instance count : 250" workarea/keptsub.log || { echo "nangate_keptsub: the netlist did not read back whole"; grep "Instance count" workarea/keptsub.log; exit 1; }
	cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../keptsub/synth_top.tcl > keptsub_top.log 2>&1
	grep -q "HR_SYN : 029 : ks_top is 241 standard cell(s)" workarea/keptsub_top.log || { echo "nangate_keptsub: with only the top a boundary, --verify did not find it"; grep "ERROR" workarea/keptsub_top.log | head -3; exit 1; }
	grep -q "^module ks_top(" workarea/hs_keptsub_top/netlists/ks_top.ports || { echo "nangate_keptsub: ks_top.ports is not ks_top's"; exit 1; }
	mkdir -p workarea/keptsub_clash && cp -r workarea/hs_keptsub/netlists workarea/keptsub_clash/
	sed -i '/^module ks_a_stub(/,/^endmodule/s/XOR2_X1/XNOR2_X1/' workarea/keptsub_clash/netlists/ks_mid2.v
	cd $(ELECTRON) && perl -e 'require "./PARSER/make_hier_synthesis"; exit(dbfHierSynthJoin("$(CURDIR)/workarea/hs_keptsub/lvl", "$(CURDIR)/workarea/keptsub_clash/netlists", "$(CURDIR)/workarea/keptsub_clash/netlist.v") ? 1 : 0)' > $(CURDIR)/workarea/keptsub_clash/join.log 2>&1 || { echo "nangate_keptsub: the join took two different definitions of one module"; exit 1; }
	grep -q "HR_SYN : 098 : ks_a_stub is defined differently" workarea/keptsub_clash/join.log && test ! -f workarea/keptsub_clash/netlist.v || { echo "nangate_keptsub: the clash was not reported, or a netlist was written"; cat workarea/keptsub_clash/join.log; exit 1; }
	@echo "nangate_keptsub: each parent's .ports is its own, the shared stand-in joined once and read whole (249 cells, 40 flops), the top found in a file it shares, a clash refused"

# hier_synthesis -patch on a header the filelist only reaches through +incdir+:
# a flop macro written as a ternary on its async reset, which yosys-slang will
# not elaborate, fixed in a patched copy that is put first on the include path.
# Checks the original still fails as vendor RTL does and the copy reads.
rtl_patch_headers:
	bash rtl_patch/check.sh

# Cells two rows tall on two sites, each legal only with its bottom on rows
# of one orientation (-row_start; the config's cell-families row-start).
# legalize_flat must put every one on its own rows; then, with each moved one
# row up onto the wrong ones, --incremental must move them back and a
# report-only pass find nothing.  check_rowstart.py checks both DEFs on its
# own: rows, site grid, overlaps in integer DBU, and the row each starts on.
# Without the rule this design puts 37 of its 80 tall cells on the wrong rows.
NG_LEF = library/NangateOpenCellLibrary_PDKv1_2_v2008_10.lef
nangate_rowstart:
	mkdir -p workarea
	cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../rowstart/rowstart.tcl > rowstart.log 2>&1
	grep -q "LEGAL : 060 : 80 multi-row" workarea/rowstart.log || { echo "nangate_rowstart: the row-start rule was not applied, see workarea/rowstart.log"; exit 1; }
	python3 rowstart/check_rowstart.py workarea/rowstart.legal.def $(NG_LEF) rowstart/tall.lef --rule tallStartN=N,tallStartFS=FS --shift-out workarea/rowstart.wrong.def
	cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../rowstart/rowstart_inc.tcl > rowstart_inc.log 2>&1
	grep "LEGAL : 054" workarea/rowstart_inc.log | tail -1 | grep -q "already legal and kept, 0 moved" || { echo "nangate_rowstart: --incremental left cells to move"; grep "LEGAL : 05[45]" workarea/rowstart_inc.log; exit 1; }
	python3 rowstart/check_rowstart.py workarea/rowstart.inc.def $(NG_LEF) rowstart/tall.lef --rule tallStartN=N,tallStartFS=FS
	@echo "nangate_rowstart: $$(grep -oE '[0-9]+ multi-row cell\(s\) were on a row of the wrong orientation' workarea/rowstart_inc.log) -- moved back; legal"

# A cell family whose rows need wall columns, well taps in their top and
# bottom boundary rows and taps on alternate row pairs, on a floorplan electron
# makes by the family's rules (physwall/physwall.config, made-up values for
# nangate; physwall/wall.lef's stand-ins and a hard block).  set_floorplan:
# die on the die grid (the right margin grows 1.9 -> 2.09 um to reach it),
# core min + n x grid, 26 rows from N; the block's keep-out widened to the
# family's macro spacing and to whole row pairs, so the region above it starts
# on row 14 -- 2 mod 4 -- and its taps count from there.  A wall column runs
# 0.1 um beside the block: shifted clear of its corners, left out at row ends.
# check_floorplan.py and check_physwall.py check the DEF without electron: die
# and core grids, margins, row pairs, block spacing; overlaps, the wall
# columns and their group rows, no row stretch over a pitch between walls,
# boundary-row taps, and every well stripe piece tapped.  On the released
# tools both fail (die 60.1 um wide, off the grid; a corner on the block).
# The DEFs as another tool needs them: the rows cut around the block's
# enclosure (whole rows under it hid a block-to-core spacing from a foundry
# floorplan checker), the enclosure a PLACEMENT blockage, every boundary,
# tap and wall cell "+ SOURCE DIST" (without it a place-and-route tool
# drops them), and the metal1/metal2 tracks at the core edge + the family's
# "tracks" offsets.  physwall_rt.tcl reads the floorplan DEF back with
# read_def and writes it again: components and rows the same, record by record.
nangate_physwall:
	mkdir -p workarea
	cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../physwall/physwall.tcl > physwall.log 2>&1
	grep -q "INFO-PAR-FLP : 009 : family floorplan: die 60.4200 x 42.0000 um, core 56.4300 x 36.4000 um, margins left 1.9000 right 2.0900 bottom 2.8000 top 2.8000, 26 rows from N" workarea/physwall.log || { echo "nangate_physwall: set_floorplan did not make the family's floorplan, see workarea/physwall.log"; exit 1; }
	grep -q "INFO-ALG-AD_EC : 019 : 3 wall column(s)" workarea/physwall.log || { echo "nangate_physwall: no wall columns, see workarea/physwall.log"; exit 1; }
	grep -q "INFO-ALG-AD_EC : 021 : [1-9][0-9]* boundary-row tap(s) FIXED" workarea/physwall.log || { echo "nangate_physwall: no boundary-row taps, see workarea/physwall.log"; exit 1; }
	if grep -E "WARN-ALG-AD_EC : 020|WARN-ALG-AD_WT : 013|ERR" workarea/physwall.log; then echo "nangate_physwall: wall places or well stripes left empty"; exit 1; fi
	python3 physwall/check_floorplan.py workarea/physwall.fp.def physwall/physwall.config ng45 NCSU_FreePDK_45nm $(NG_LEF) rowstart/tall.lef physcells/phys.lef physwall/wall.lef
	python3 physwall/check_physwall.py workarea/physwall.fp.def physwall/physwall.config ng45 NCSU_FreePDK_45nm $(NG_LEF) rowstart/tall.lef physcells/phys.lef physwall/wall.lef
	grep -q "INFO-PAR-DEF : 066 : rows cut around 1 block enclosure(s): 8 more row segment(s)" workarea/physwall.log || { echo "nangate_physwall: the rows were not cut around the block"; exit 1; }
	python3 physwall/check_floorplan.py workarea/physwall.def physwall/physwall.config ng45 NCSU_FreePDK_45nm $(NG_LEF) rowstart/tall.lef physcells/phys.lef physwall/wall.lef
	python3 physwall/check_physwall.py workarea/physwall.def physwall/physwall.config ng45 NCSU_FreePDK_45nm $(NG_LEF) rowstart/tall.lef physcells/phys.lef physwall/wall.lef
	cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../physwall/physwall_rt.tcl > physwall_rt.log 2>&1
	for d in physwall.fp.def physwall.rt.def; do awk '/^COMPONENTS/{c=1} /^END COMPONENTS/{c=0} c' workarea/$$d | tr '\n' ' ' | sed 's/ ;/;\n/g; s/^ *//' | sort > workarea/$$d.comps; grep "^ROW" workarea/$$d | sort > workarea/$$d.rows; done
	cmp -s workarea/physwall.fp.def.comps workarea/physwall.rt.def.comps || { echo "nangate_physwall: read back and written again, the components differ"; diff workarea/physwall.fp.def.comps workarea/physwall.rt.def.comps | head; exit 1; }
	cmp -s workarea/physwall.fp.def.rows workarea/physwall.rt.def.rows || { echo "nangate_physwall: read back and written again, the rows differ"; exit 1; }
	test "$$(grep -c 'SOURCE DIST' workarea/physwall.rt.def)" -gt 200 || { echo "nangate_physwall: the read-back DEF lost its SOURCE DIST marks"; exit 1; }
	@echo "nangate_physwall: $$(grep -o '[0-9]* wall column(s): .*' workarea/physwall.log), $$(grep -o '[0-9]* well tap(s) FIXED' workarea/physwall.log); floorplan, taps, cut rows, tracks and read-back checked"

# Ports and wires declared several to a line ("input a; input b; output z;
# inout t1, t2;").  read_verilog read a statement up to a line ending in ";"
# and its port parsing takes one declaration per statement, so such a line
# gave ports named "inout", "b;", "wire[0]" -- 30 of them on this module,
# against its 9.  The DEF's PINS and the written netlist's port declarations
# must be exactly the declared ones, with their directions.
nangate_portline:
	mkdir -p workarea
	cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../portline/portline.tcl > portline.log 2>&1
	test "$$(sed -n '/^PINS/,/^END PINS/p' workarea/portline.def | awk '/^- /{print $$2":"$$8}' | sort | tr '\n' ' ')" = "a:input b:input bus[0]:output bus[1]:output bus[2]:output bus[3]:output t1:inout t2:inout z:output " || { echo "nangate_portline: wrong PINS:"; sed -n '/^PINS/,/^END PINS/p' workarea/portline.def; exit 1; }
	test "$$(grep -E '^(input|output|inout) ' workarea/portline.out.v | sort | tr '\n' ' ')" = "inout t1; inout t2; input a; input b; output [3:0] bus; output z; " || { echo "nangate_portline: wrong port declarations in the written netlist"; grep -E '^(input|output|inout) ' workarea/portline.out.v; exit 1; }
	@echo "nangate_portline: 9 pins, as declared, from declarations several to a line"

# The rows of multi-row sites, held by the floorplan.  rowstart.config is the
# nangate entry with one cell family whose row-start names tall.lef's two
# sites, so the row-start rule comes from the config (no -row_start).
# set_floorplan makes the base rows and, beside them, a tallStartN row on every
# N row and a tallStartFS row on every FS row with a row above; check_multirow
# checks them without electron.  Read back with read_def --floorplan, and as a
# floorplan with read_floorplan_def (with them, and stripped), the same ROW
# lines come out, none twice.  The sgraph -- what Photon and placement see --
# has the base rows only, and --incremental finds nothing to move.
nangate_multirow_rows:
	mkdir -p workarea
	cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../rowstart/multirow.tcl > multirow.log 2>&1
	grep -q "LEGAL : 060 : 80 multi-row" workarea/multirow.log || { echo "nangate_multirow_rows: the config's row-start rule was not applied, see workarea/multirow.log"; exit 1; }
	python3 rowstart/check_rowstart.py workarea/multirow.legal.def $(NG_LEF) rowstart/tall.lef --rule tallStartN=N,tallStartFS=FS
	python3 rowstart/check_multirow.py workarea/multirow.legal.def --strip workarea/multirow.nosite.def
	test $$(grep -c '^ROW ' workarea/multirow.sgraph) -eq $$(grep -c '^ROW [^ ]* NCSU_FreePDK_45nm ' workarea/multirow.legal.def) || { echo "nangate_multirow_rows: the sgraph has rows other than the base rows"; exit 1; }
	cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../rowstart/multirow_reread.tcl > multirow_reread.log 2>&1
	grep "LEGAL : 054" workarea/multirow_reread.log | tail -1 | grep -q "already legal and kept, 0 moved" || { echo "nangate_multirow_rows: read back, the placement was not legal"; exit 1; }
	cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../rowstart/multirow_fpdef.tcl > multirow_fpdef.log 2>&1
	python3 rowstart/check_multirow.py workarea/multirow.legal.def workarea/multirow.reread.def workarea/multirow.fpdef.def workarea/multirow.fpmade.def
	@echo "nangate_multirow_rows: site rows made, kept and written once; placement sees the base rows only"

# nangate_lef_once: read_config_file reads a LEF listed twice only once
# (lefonce/lefonce.config lists Nangate's LEF and rowstart/tall.lef under two
# VT keys).  Once per mode, though: Nangate's one LEF is the tech LEF and the
# cell LEF both, and must still be read as each.  Checks: three read_lef
# commands, not five; two repeats reported; write_lef byte-identical to three
# plain read_lefs (lefonce/plain.tcl), both with the hash seed pinned:
# write_lef walks a hash.  A few seconds.
nangate_lef_once:
	mkdir -p workarea/lefonce
	cd workarea && PATH=/usr/bin:$$PATH PERL_HASH_SEED=0 PERL_PERTURB_KEYS=0 $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../lefonce/once.tcl > lefonce/once.log 2>&1
	cd workarea && PATH=/usr/bin:$$PATH PERL_HASH_SEED=0 PERL_PERTURB_KEYS=0 $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../lefonce/plain.tcl > lefonce/plain.log 2>&1
	grep -q "Generated load_lefs.tcl with 3 read_lef commands" workarea/lefonce/once.log || { echo "nangate_lef_once: not three read_lef commands"; grep "Generated load_lefs" workarea/lefonce/once.log; exit 1; }
	grep -q "INFO-PAR-CONFIG : 021 : 2 LEF(s) listed more than once in the config, read once" workarea/lefonce/once.log || { echo "nangate_lef_once: the repeats were not reported"; exit 1; }
	test -s workarea/lefonce/once.lef && cmp -s workarea/lefonce/once.lef workarea/lefonce/plain.lef || { echo "nangate_lef_once: write_lef differs from three plain read_lefs"; exit 1; }
	@echo "nangate_lef_once: all expected results"

# Boundary cells and well taps from the cell family's physical-cells recipe
# (physcells/physcells.config, physcells/phys.lef's stand-ins for a library's
# one-row and two-row boundary cells and two-row taps), on rows a placement
# blockage cuts in two: add_endcap closes both ends of every row segment in
# the recipe's 4-row pattern, add_wellties lays its staggered taps and fills
# the holes the pattern leaves below the blockage; run twice, the second
# replaces the first.  check_physcells.py checks the DEF without electron:
# every segment closed at both ends, every site within the tap rule of a P- and
# an N-well tap, all FIXED, on grid, in their rows' orientation, no overlaps.
nangate_physcells:
	mkdir -p workarea
	cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../physcells/physcells.tcl > physcells.log 2>&1
	grep -q "INFO-ALG-AD_EC : 008" workarea/physcells.log || { echo "nangate_physcells: add_endcap added nothing, see workarea/physcells.log"; exit 1; }
	test $$(grep -c "INFO-ALG-AD_WT : 002" workarea/physcells.log) -eq 1 || { echo "nangate_physcells: the second add_wellties did not replace the first"; exit 1; }
	grep -q "INFO-ALG-LEGAL : 058 : checked: no overlaps" workarea/physcells.log || { echo "nangate_physcells: legalize_flat left overlaps"; exit 1; }
	python3 physcells/check_physcells.py workarea/physcells.legal.def physcells/physcells.config 10,10,20,20 $(NG_LEF) rowstart/tall.lef physcells/phys.lef
	grep -q "INFO-PAR-DEF : 063 : --floorplan_only" workarea/physcells.log || { echo "nangate_physcells: write_def --floorplan_only said nothing, see workarea/physcells.log"; exit 1; }
	gzip -t workarea/physcells.fp.def.gz || { echo "nangate_physcells: physcells.fp.def.gz is not a gzip file"; exit 1; }
	! zcat workarea/physcells.fp.def.gz | grep -q -E "^(NETS|SPECIALNETS) " || { echo "nangate_physcells: the floorplan DEF has nets"; exit 1; }
	zcat workarea/physcells.fp.def.gz | awk '/^COMPONENTS/{c=1;want=$$2} /^END COMPONENTS/{c=0} c && /^- /{n++} c && /\+ FIXED/{f++} END{if (n != want || f != n || n == 0) {print "nangate_physcells: floorplan DEF has " n " components (header " want "), " f " FIXED"; exit 1}}'
	python3 physcells/check_physcells.py workarea/physcells.fp.def.gz physcells/physcells.config 10,10,20,20 $(NG_LEF) rowstart/tall.lef physcells/phys.lef
	for d in workarea/physcells.legal.def workarea/physcells.fp.def.gz; do \
	  zcat -f $$d | awk '/^BLOCKAGES/{b=NR} /^PINS/{p=NR} /^(SPECIALNETS|NETS) /&&!s{s=NR} /RECT \( 40000 40000 \) \( 80000 80000 \)/{r=NR} END{exit !(b && r > b && b > p && (!s || b < s))}' \
	  || { echo "nangate_physcells: $$d has no BLOCKAGES section after PINS holding the blockage"; exit 1; }; done
	@echo "nangate_physcells:$$(grep -o '[0-9]* endcap(s) FIXED' workarea/physcells.log), $$(grep -o '[0-9]* well tap(s) FIXED' workarea/physcells.log | tail -1); the rule holds everywhere"

# 3RDBIN/def_fill on nangate_physcells' legal DEF, from the family's
# physical-cells "fill" recipe (FILLCELL_X16 standing in for a decap, so the
# ladder's decap step runs too).  check_fill.py checks it with a site bitmap,
# not def_fill's intervals: every row site covered once outside the placement
# blockage write_def wrote (none inside it), the fillers
# FIXED on their rows, the input's components unchanged.  Filled again from
# its own output it must come out byte for byte the same (a refill drops the
# earlier efill_* first).
nangate_fill: nangate_physcells
	cd workarea && python3 $(ELECTRON)/3RDBIN/def_fill physcells.legal.def physcells.filled.def.gz --lef ../$(NG_LEF) --lef ../rowstart/tall.lef --lef ../physcells/phys.lef --config ../physcells/physcells.config --family ng45 > fill.log
	grep -q "def_fill: .* decap(s), .* filler(s)), .* (100.00%)" workarea/fill.log || { echo "nangate_fill: not every free site filled, see workarea/fill.log"; exit 1; }
	grep -q "def_fill: .*, 1 hard placement blockage(s)" workarea/fill.log || { echo "nangate_fill: def_fill did not see write_def's placement blockage, see workarea/fill.log"; exit 1; }
	gzip -t workarea/physcells.filled.def.gz || { echo "nangate_fill: physcells.filled.def.gz is not a gzip file"; exit 1; }
	python3 physcells/check_fill.py workarea/physcells.legal.def workarea/physcells.filled.def.gz NCSU_FreePDK_45nm efill_ $(NG_LEF) rowstart/tall.lef physcells/phys.lef
	cd workarea && python3 $(ELECTRON)/3RDBIN/def_fill physcells.filled.def.gz physcells.refill.def --lef ../$(NG_LEF) --lef ../rowstart/tall.lef --lef ../physcells/phys.lef --config ../physcells/physcells.config --family ng45 > refill.log
	zcat workarea/physcells.filled.def.gz | cmp -s - workarea/physcells.refill.def || { echo "nangate_fill: a refill came out different"; exit 1; }
	@echo "nangate_fill: $$(grep -o '[0-9]* cell(s) in [0-9]* gap(s)' workarea/fill.log), every site covered once; a refill is identical"

# write_klayout: the files to open an electron DEF in KLayout.  Node files,
# made once per node and cell family and named in the family's "klayout" key:
# a technology (.lyt: the LEFs, LEF macro geometry, a layer map pinning the
# reader's layer numbers, LEF pins apart from DEF pins) and the palette (.lyp,
# cell interiors hidden).  Per design, an overlay GDS of what KLayout's DEF
# reader leaves out: cell outlines by role, rows, tracks; and a tile .lyt
# adding the tile's macro LEF (and not again one the node has).  The node's
# tech LEF is a .tlef (the Nangate LEF's technology half): before, a .lyt
# left it out.  On nangate_physwall's floorplan (every
# physical-cell role, rows cut around a block), placed and filled by
# def_fill; the config gets a "display" block and the "klayout" key.  The
# node and overlay steps read only the config and the LEFs; the overlay step
# gives no -lyt/-lyp, and a config without the key must be refused.
# check_klayout.py parses the files itself (the GDS record by record) and
# checks them against the DEF, the LEFs and the recipe.  KLayout is not in
# the image; the files were opened in KLayout 0.30.5 by hand (see
# PARSER/make_write_klayout).  On the released tools write_klayout does not
# exist.
nangate_klayout:
	mkdir -p workarea/klayout_node
	awk '/^MACRO/{exit} {print} END{print "END LIBRARY"}' $(NG_LEF) > workarea/klayout_node/ng45.tlef
	python3 -c "import json; c = json.load(open('physwall/physwall.config')); g = c['nangate']['node'][0]['files'][0]; g['tech'] = '\$$ELECTRON_HOME/TESTS/workarea/klayout_node/ng45.tlef'; g['display'] = {'hide': ['*.LABEL'], 'group': {'lower': ['metal1', 'via1', 'metal2']}}; g['cell-families']['ng45']['klayout'] = {'lyt': '\$$ELECTRON_HOME/TESTS/workarea/klayout_node/ng45.lyt', 'lyp': '\$$ELECTRON_HOME/TESTS/workarea/klayout_node/ng45.lyp'}; json.dump(c, open('workarea/klayout.config', 'w'), indent=1)"
	cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../klayout/klayout.tcl > klayout.log 2>&1
	grep -q "INFO-ALG-LEGAL : 058 : checked: no overlaps" workarea/klayout.log || { echo "nangate_klayout: the placement did not legalize, see workarea/klayout.log"; exit 1; }
	cd workarea && python3 $(ELECTRON)/3RDBIN/def_fill klayout.def klayout.filled.def.gz --lef ../$(NG_LEF) --lef ../rowstart/tall.lef --lef ../physcells/phys.lef --lef ../physwall/wall.lef --config klayout.config --family ng45 > klayout_fill.log
	rm -f workarea/klayout_node/ng45.lyt workarea/klayout_node/ng45.lyp workarea/klayout.overlay.gds workarea/klayout.tile.lyt workarea/klayout.refused.gds
	cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../klayout/klayout_node.tcl > klayout_node.log 2>&1
	grep -q "INFO-PAR-WR_KL : 006 : klayout_node/ng45.lyp: 10 routing and 9 cut layer(s), with the config's display exceptions, cell interiors hidden" workarea/klayout_node.log || { echo "nangate_klayout: no .lyp, or the display block was not read, see workarea/klayout_node.log"; exit 1; }
	grep -q "INFO-PAR-WR_KL : 010 : klayout_node/ng45.lyt: 5 LEF(s), LEF macro geometry on, 163 layer(s) mapped, DBU 0.00025 um" workarea/klayout_node.log || { echo "nangate_klayout: no .lyt, or not every layer mapped, see workarea/klayout_node.log"; exit 1; }
	cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../klayout/klayout_view.tcl > klayout_view.log 2>&1
	grep -q "INFO-PAR-WR_KL : 015 : klayout.overlay.gds: 42 stdcell, 1 block, 152 boundary, 8 corner, 58 tap, 35 wall, [1-9][0-9]* fill, 102 rows, 1434 tracks$$" workarea/klayout_view.log || { echo "nangate_klayout: the overlay is not what nangate_physwall's floorplan holds, see workarea/klayout_view.log"; grep WR_KL workarea/klayout_view.log; exit 1; }
	grep -q "INFO-PAR-WR_KL : 024 : overlay only; node files from the config" workarea/klayout_view.log || { echo "nangate_klayout: the overlay step did not take the config's node files"; exit 1; }
	grep -q "INFO-PAR-WR_KL : 028 : klayout.tile.lyt: .* plus 1 LEF(s), 1 already listed and left out" workarea/klayout_view.log || { echo "nangate_klayout: the tile .lyt did not drop the LEF the node already has"; exit 1; }
	grep -qF 'INFO-PAR-WR_KL : 007 : open: apptainer exec --cleanenv --env DISPLAY=$$DISPLAY --env XAUTHORITY=$${XAUTHORITY:-$$HOME/.Xauthority} --env QT_X11_NO_MITSHM=1 --env QT_XCB_GL_INTEGRATION=none --env HOME=/tmp --bind /tmp/.X11-unix,/proj_pd ' workarea/klayout_view.log || { echo "nangate_klayout: the open command lacks the clean X environment"; grep "WR_KL : 007" workarea/klayout_view.log; exit 1; }
	grep -q "INFO-PAR-WR_KL : 007 : open: apptainer exec .*klayout.sif klayout -nn klayout.tile.lyt -l .*/klayout_node/ng45.lyp -s klayout.filled.def.gz klayout.overlay.gds$$" workarea/klayout_view.log || { echo "nangate_klayout: the command line to open it was not printed"; grep "WR_KL : 007" workarea/klayout_view.log; exit 1; }
	! grep -E "WARN-PAR-WR_KL|ERROR-PAR-WR_KL" workarea/klayout_node.log workarea/klayout_view.log || { echo "nangate_klayout: write_klayout warned"; exit 1; }
	cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../klayout/klayout_refuse.tcl > klayout_refuse.log 2>&1
	grep -q "ERROR-PAR-WR_KL : 021 : no -lyt/-lyp and the cell family has no" workarea/klayout_refuse.log || { echo "nangate_klayout: a config with no klayout key was not refused"; exit 1; }
	test ! -e workarea/klayout.refused.gds || { echo "nangate_klayout: refused, but wrote an overlay"; exit 1; }
	python3 klayout/check_klayout.py workarea/klayout_node/ng45.lyt workarea/klayout_node/ng45.lyp workarea/klayout.overlay.gds workarea/klayout.filled.def.gz workarea/klayout.config ng45 workarea/klayout.tile.lyt fixed_fp/testram.lef workarea/klayout_node/ng45.tlef $(NG_LEF) rowstart/tall.lef physcells/phys.lef physwall/wall.lef

# The power grid's input and, with PYSPARK, the grid itself.  write_sgraph
# --physical_only on nangate_l_die's placement (rows, both fixed macros, every
# placed instance, the routing layers, no NETS rows); then Photon's Powerline builds
# pg/nangate.pg.json's grid from it -- rails, stubs on the rails and between
# them, stripes, a three-via stack -- as a DEF of its own, and check_pg.py
# checks that DEF without Powerline: every row edge railed with the right net,
# nothing within the margin of a macro on the cut layers, no shorts, a via
# stack at every same-net crossing and nowhere else.
nangate_pg: nangate_l_die
	cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../pg/pg.tcl > pg.log 2>&1
	test -s workarea/pg.phys.sgraph || { echo "nangate_pg: write_sgraph wrote nothing, see workarea/pg.log"; exit 1; }
	! grep -q "^NETS " workarea/pg.phys.sgraph || { echo "nangate_pg: --physical_only wrote NETS rows"; exit 1; }
	test $$(grep -c "^INST .* TESTRAM " workarea/pg.phys.sgraph) -eq 2 || { echo "nangate_pg: the two macros are not INST lines"; exit 1; }
	grep -q "^LAYER metal5 " workarea/pg.phys.sgraph || { echo "nangate_pg: no LAYER lines"; exit 1; }
	test "$$(grep '^MOBS ' workarea/pg.phys.sgraph | awk '{print $$3}' | sort | uniq -c | awk '{printf "%s:%s ", $$2, $$1}')" = "metal1:2 metal2:2 metal4:2 " \
	  || { echo "nangate_pg: MOBS is not one box per macro on each of metal1, metal2, metal4 (TESTRAM's OBS and pins)"; grep '^MOBS' workarea/pg.phys.sgraph; exit 1; }
	@if [ -n "$(PYSPARK)" ] && jar tf $(PYSPARK)/scala/build/photon.jar 2>/dev/null | grep -q "^Powerline.class$$"; then \
	  J=$$(python3 -c "import pyspark,os;print(os.path.join(os.path.dirname(pyspark.__file__),'jars'))"); \
	  java -cp $(PYSPARK)/scala/build/photon.jar:$$(ls $$J/scala-library-*.jar | head -1) Powerline --spec pg/nangate.pg.json \
	    --phys workarea/pg.phys.sgraph --out workarea/pg.pg.def.gz --design vedic_16x16 --band 20 > workarea/powerline.log 2>&1 \
	    || { cat workarea/powerline.log; echo "nangate_pg: Powerline failed"; exit 1; }; \
	  grep "^powerline: " workarea/powerline.log; \
	  python3 pg/check_pg.py workarea/pg.pg.def.gz workarea/l_die.legal.def pg/nangate.pg.json pg/testram_pg.lef; \
	else echo "nangate_pg: physical summary written (PYSPARK=$(PYSPARK) has no Powerline: set PYSPARK to a Photon that has it to build the grid)"; fi

# The same grid with each macro cut by its own LEF ("cut": "lef"): Powerline
# reads write_sgraph's MOBS boxes -- per macro and layer, what its LEF holds
# there -- and builds over a macro on the layers it leaves free (metal3 here)
# and onto its power pins; check_pg.py takes the boxes from the LEF itself.
nangate_pg_lef: nangate_pg
	@if [ -n "$(PYSPARK)" ] && jar tf $(PYSPARK)/scala/build/photon.jar 2>/dev/null | grep -q "^Powerline.class$$"; then \
	  J=$$(python3 -c "import pyspark,os;print(os.path.join(os.path.dirname(pyspark.__file__),'jars'))"); \
	  java -cp $(PYSPARK)/scala/build/photon.jar:$$(ls $$J/scala-library-*.jar | head -1) Powerline --spec pg/nangate_lef.pg.json \
	    --phys workarea/pg.phys.sgraph --out workarea/pg_lef.pg.def.gz --design vedic_16x16 --band 20 > workarea/powerline_lef.log 2>&1 \
	    || { cat workarea/powerline_lef.log; echo "nangate_pg_lef: Powerline failed"; exit 1; }; \
	  grep -q "macros cut by their LEF: 6 MOBS box(es) on 3 layer(s) for 2 macro(s)" workarea/powerline_lef.log \
	    || { grep "^powerline" workarea/powerline_lef.log; echo "nangate_pg_lef: Powerline did not cut by the MOBS boxes"; exit 1; }; \
	  python3 pg/check_pg.py workarea/pg_lef.pg.def.gz workarea/l_die.legal.def pg/nangate_lef.pg.json pg/testram_pg.lef; \
	else echo "nangate_pg_lef: skipped (PYSPARK=$(PYSPARK) has no Powerline with \"cut\": \"lef\")"; fi

# Photon's own trees (repeat.sca), then two rounds of sizing in place: a wire
# of 2000 ohm/um so that this design's short nets need repeaters at all;
# checked like nangate_repeat once electron has applied the ECO -- the overlap
# check is what proves a resized cell only grew into free space.
nangate_photon_repeat: SPARKSTA_CELLS = $(NG_SIZING)
nangate_photon_repeat: SPARKSTA_VTS = any
nangate_photon_repeat: SPARKSTA_WIRE_RC = 2000 0.2
nangate_photon_repeat: SPARKSTA_ADVISE_MEM = 4g
nangate_photon_repeat: SPARKSTA_SIZE_ROUNDS = 2
nangate_photon_repeat: nangate_store $(NG_SIZING)
	test -s workarea/vedic_16x16.legal.def || { echo "nangate_photon_repeat: no legal placement, run nangate_flat"; exit 1; }
	cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../apply/phys.tcl > phys.log 2>&1
	$(call SPARKSTA_REPEAT,workarea/vedic_16x16.phys.sgraph,$(NG_STORE),slow,$(NG_ADVISE_PERIOD),workarea/sta/vedic_16x16.prep)
	@if [ -n "$(PYSPARK)" ]; then \
	  cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../apply/eco.tcl > eco.log 2>&1; cd ..; \
	  b=$$(grep -c '^BUF' workarea/sta/vedic_16x16.prep.eco.tsv); \
	  m=$$(grep -c '^MOVE' workarea/sta/vedic_16x16.prep.eco.tsv); \
	  r=$$(grep -c '^RESIZE' workarea/sta/vedic_16x16.prep.eco.tsv); \
	  grep -q "AP_ECO : 004 : $$b buffer(s) added, $$m cell(s) slid aside, $$r resized" workarea/eco.log || { echo "nangate_photon_repeat: the ECO's $$b buffer(s), $$m move(s) and $$r resize(s) were not applied, see workarea/eco.log"; exit 1; }; \
	  grep -q "LEGAL : 054 : --incremental: [0-9]* cell(s) already legal and kept, 0 moved" workarea/eco.log || { echo "nangate_photon_repeat: Photon placed a buffer somewhere not legal"; grep "LEGAL : 054" workarea/eco.log; exit 1; }; \
	  python3 apply/check_repeat.py workarea/vedic_16x16.legal.def workarea/vedic_16x16.eco.def library/NangateOpenCellLibrary_PDKv1_2_v2008_10.lef || exit 1; \
	  [ "$$(grep -c '^NETS' workarea/vedic_16x16.eco.sgraph)" -eq "$$(grep -c '^NETS' workarea/sta/vedic_16x16.prep.sgraph)" ] || { echo "nangate_photon_repeat: electron's graph after the ECO is not the one Photon timed"; exit 1; }; \
	  echo "nangate_photon_repeat: $$b buffer(s) placed and $$r cell(s) resized by Photon ($$m slid aside), applied by electron, legal, every sink reached"; fi
# The same with SPARKSTA_ROOM: cells grow under a density cap, overlapping
# their neighbours, and legalize_flat --incremental moves those; a second,
# report-only pass and the independent overlap check prove the result legal.
nangate_photon_repeat_density: SPARKSTA_CELLS = $(NG_SIZING)
nangate_photon_repeat_density: SPARKSTA_VTS = any
nangate_photon_repeat_density: SPARKSTA_WIRE_RC = 2000 0.2
nangate_photon_repeat_density: SPARKSTA_ADVISE_MEM = 4g
nangate_photon_repeat_density: SPARKSTA_SIZE_ROUNDS = 2
nangate_photon_repeat_density: SPARKSTA_ROOM = density 0.9 5
nangate_photon_repeat_density: nangate_store $(NG_SIZING)
	test -s workarea/vedic_16x16.phys.sgraph || { echo "nangate_photon_repeat_density: run nangate_photon_repeat first"; exit 1; }
	$(call SPARKSTA_REPEAT,workarea/vedic_16x16.phys.sgraph,$(NG_STORE),slow,$(NG_ADVISE_PERIOD),workarea/sta/vedic_16x16.dens)
	@if [ -n "$(PYSPARK)" ]; then \
	  grep -q "within a 0.9 cap" workarea/sta/vedic_16x16.dens.repeat.txt || { echo "nangate_photon_repeat_density: Photon did not size under the cap"; exit 1; }; \
	  cd workarea && PATH=/usr/bin:$$PATH $(ELECTRON)/electron_hier --nogui --cleanlog --nolog -f ../apply/eco_density.tcl > eco_density.log 2>&1; cd ..; \
	  r=$$(grep -c '^RESIZE' workarea/sta/vedic_16x16.dens.eco.tsv); \
	  grep -q "AP_ECO : 004 : .* $$r resized" workarea/eco_density.log || { echo "nangate_photon_repeat_density: the ECO's $$r resize(s) were not applied, see workarea/eco_density.log"; exit 1; }; \
	  [ "$$(grep -c 'LEGAL : 054' workarea/eco_density.log)" -eq 2 ] || { echo "nangate_photon_repeat_density: legalize_flat did not run twice, see workarea/eco_density.log"; exit 1; }; \
	  grep "LEGAL : 054" workarea/eco_density.log | tail -1 | grep -q "already legal and kept, 0 moved" || { echo "nangate_photon_repeat_density: still not legal after legalize_flat --incremental"; grep "LEGAL : 05[45]" workarea/eco_density.log; exit 1; }; \
	  python3 apply/check_repeat.py workarea/vedic_16x16.legal.def workarea/vedic_16x16.dens.def library/NangateOpenCellLibrary_PDKv1_2_v2008_10.lef || exit 1; \
	  echo "nangate_photon_repeat_density: $$r cell(s) resized under the cap; $$(grep 'LEGAL : 054' workarea/eco_density.log | head -1 | grep -oE '[0-9]+ moved, average move [0-9.]+ um'); legal"; fi
# photon_server against batch Photon on nangate_photon_repeat's graph: the same
# STA, a repeat estimate that undoes cleanly, and -- the point -- the same
# sizing choices as place_opt (sizeBound with the footprint rule).  The server
# decides with place_opt's own functions; this is what keeps it honest.
nangate_photon_server: nangate_store $(NG_SIZING)
	@if [ -z "$(PYSPARK)" ]; then echo "nangate_photon_server: set PYSPARK=<pyspark_cad checkout>"; exit 0; fi; \
	 test -s workarea/vedic_16x16.phys.sgraph -a -s workarea/sta/vedic_16x16.prep.eco.tsv || { echo "nangate_photon_server: run nangate_photon_repeat first"; exit 1; }; \
	 bash apply/server_parity.sh $(PYSPARK) $(NG_STORE) $(abspath $(NG_SIZING))

nangate_repeat_sta: nangate_store
	$(call SPARKSTA,workarea/vedic_16x16.repeated.sgraph,$(NG_STORE),slow,$(NG_PERIOD),workarea/sta/vedic_16x16.repeated.seg.tsv)
