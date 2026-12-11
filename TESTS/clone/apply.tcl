# nangate_clone, step 2: the refusals, the clones, the check, a broken clone
read_config_file -config ../../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_verilog -v ../../clone/clone_t.v
set TOP_MODULE clone_t
elaborate
read_def -def pre.def --floorplan --components
# each refused whole: nothing below may see a trace of them
apply_eco -eco eco/bad_noinst.eco.tsv
apply_eco -eco eco/bad_comb.eco.tsv
apply_eco -eco eco/bad_latch.eco.tsv
apply_eco -eco eco/bad_icg.eco.tsv
apply_eco -eco eco/bad_donttouch.eco.tsv
apply_eco -eco eco/bad_name.eco.tsv
apply_eco -eco eco/bad_net.eco.tsv
apply_eco -eco eco/bad_outpin.eco.tsv
apply_eco -eco eco/bad_conn.eco.tsv
apply_eco -eco eco/bad_resize.eco.tsv
# the clones sit on their registers; the legalizer moves them
apply_eco -eco eco/good.eco.tsv -clones clone_t.clones.tsv
legalize_flat --incremental
write_def -output post.def --overwrite
clone_check -clones clone_t.clones.tsv
clone_check -clones clone_t.clones.tsv -ref pre.def
clone_check -clones clone_t.clones.tsv -ref pre.def --no_cells
# r0's clone's D onto another net: no longer a copy
apply_eco -eco eco/broken.eco.tsv
write_def -output broken.def --overwrite
clone_check -clones clone_t.clones.tsv -ref pre.def --no_cells
exit
