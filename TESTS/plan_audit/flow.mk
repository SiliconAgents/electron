# a stand-in for the tile kit's flow, for nangate_plan_verify: place and
# place_opt say what they were given, sta prints a Photon summary whose TNS
# follows block A's target (plan_audit/flow_tns.py)
ELECTRON ?= none
place: ; @echo "place: BLOCK_TARGETS=$(BLOCK_TARGETS)"; test -d workarea/synth
place_opt: ; @echo "place_opt: ELECTRON=$(ELECTRON)"
sta: ; @python3 $(dir $(lastword $(MAKEFILE_LIST)))flow_tns.py $(BLOCK_TARGETS)
