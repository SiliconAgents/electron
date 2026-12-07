# nangate_hp_args: what hier_place and hier_place_cells pass to the placer
# when -args carries a value that starts with a dash.  The placer is
# hp_args/echo_placer, which prints its command line and saves its input
# unchanged, so every case runs in a second and the log says exactly what the
# placer was given.  The real placer receiving a keepout is nangate_fixed_fp.
#
#   cd TESTS && make nangate_hp_args
read_config_file -config ../../CONFIG/library.config -foundary nangate -technode 45nm -layer 6
read_verilog -v vedic_filter.vg
set TOP_MODULE vedic_16x16
elaborate
set_floorplan_parameters -ASPECT_RATIO 1 -UTILIZATION 50
set_floorplan
edit_module --top
# hier_place_all's argument for the top under set_placement_blockage
hier_place_cells -module vedic_16x16 -placer ../hp_args/echo_placer -batch 5 -args --keepout,98,47,110,63
# a value spelled like the command's own switches: passed on, not obeyed
hier_place_cells -module vedic_16x16 -placer ../hp_args/echo_placer -batch 5 -args --write_only
hier_place_cells -module vedic_16x16 -placer ../hp_args/echo_placer -batch 5 -args --keep
hier_place -module vedic_16x16 -placer ../hp_args/echo_placer -batch 5 -args --write_only
hier_place -module vedic_16x16 -placer ../hp_args/echo_placer -batch 5 -args --keep
exit
