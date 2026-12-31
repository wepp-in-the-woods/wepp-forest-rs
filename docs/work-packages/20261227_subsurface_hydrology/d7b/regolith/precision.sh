# Only in an extracted scratch copy of 0a3e2a4f. Match ssizgrd's REAL(8) output.
set -eu
cd "$1/usgs/src"
sed -i -e 's/chek_col, chek_celsiz, chek_imax/chek_col, chek_imax/' -e 's/:: no_data_64,celsiz, chek_nodat/:: no_data_64,celsiz, chek_nodat, chek_celsiz/' regolith_main.f95
make
