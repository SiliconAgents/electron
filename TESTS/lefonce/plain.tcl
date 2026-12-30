read_lef -lef ../library/NangateOpenCellLibrary_PDKv1_2_v2008_10.lef -tech only
read_lef -lef ../library/NangateOpenCellLibrary_PDKv1_2_v2008_10.lef -tech dont
read_lef -lef ../rowstart/tall.lef -tech dont
write_lef -output lefonce/plain.lef
exit
