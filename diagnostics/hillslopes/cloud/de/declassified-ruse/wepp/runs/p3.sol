7778
# 
# WEPPcloud (c) University of Idaho
# 
# Build Date: 2026-11-20 12:12:51.621163
# Source Data: ESDAC ESDB, EU Soil Hydro Grids v1.0
# 
# 
# THIS FILE AND THE CONTAINED DATA IS PROVIDED BY THE UNIVERSITY OF IDAHO
# 'AS IS' AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED
# TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A
# PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL UNIVERSITY OF IDAHO
# BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR
# CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF
# SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS
# INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHERE IN
# CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE)
# ARISING IN ANY WAY OUT OF THE USE OF THIS FILE, EVEN IF ADVISED OF THE
# POSSIBILITY OF SUCH DAMAGE.
# 
# ESDAC ESDB Soil Parameters
# 
# Attribute           PX    Abbr  Long Desc.
# ------------------------------------------------------------------------------------------------------------------------
# fao90lev1           8     LP    Leptosol
# usedom              5     5     Forest, coppice
# textdepchg          5     5     No textural change between 20 and 120 cm depth
# il                  1     1     No impermeable layer within 150 cm
# cectop              2     L     Low ( < 15 cmol(+)/kg)
# cecsub              2     L     Low ( < 15 cmol(+)/kg)
# dgh                 2     V     Very deep ( > 120 cm)
# dimp                1     D     Deep ( > 80 cm)
# dr                  4     S     Shallow ( < 40 cm)
# 
# ESDAC STU Soil Parameters
# 
# Attribute        Top       Sub
# ------------------------------------------------------------------------------------------------------------------------
# CLAY            21.0      23.0
# SAND            36.0      34.0
# SILT            43.0      43.0
# OC               0.6       0.4
# BD               1.4       1.4
# GRAVEL           6.0      10.0
# 
# Rosetta Soil Parameter Estimates Based on ESDAC
# 
# Attribute        Top       Sub
# ------------------------------------------------------------------------------------------------------------------------
# theta_r          0.1       0.1
# theta_s          0.4       0.4
# alpha            0.0       0.0
# npar             1.4       1.4
# ks              15.7      15.0
# wp               0.1       0.1
# fc               0.3       0.3
# + ks, wp, and fc used for WEPP soil parameters
# 
# Land IS Forest
# salb = 0.06
# ini_sat = 0.5
# 
# EU Soil Hydro Grids
# 
# Code	Depth	ksat
# ------------------------------------------------------------------------------------------------------------------------
# sl1  	0  	0.254166687
# sl2  	5  	0.254166687
# sl3  	15  	27.300002184
# sl4  	30  	22.037501762999998
# sl5  	60  	5.662500453
# sl6  	100  	5.662500453
# sl7  	200  	5.662500453
# 
# res_lyr_ksat_threshold = 2.0
# res_lyr_i = 1
# ksat_last = 5.662500453
# 
# 
# wepppy.wepp.soils.utils.WeppSoilUtil::7778disturbed_migration
# Build Date: 2026-11-20 12:13:07.248799
# Source File: :/wc1/runs/on/ontological-swing/soils/LP_5_5_1_L_L_V_D_S_21,43,36,1-965072858669901690fdc844f5793cb7e07b25527e099be98380e46dbc2d179f.sol
# 
# Replacements
# --------------------------
# luse -> agriculture crops
# stext -> loam
# ki ->
# kr ->
# shcrit ->
# avke ->
# bd ->
# pmet_kcb -> 0.95
# pmet_rawp -> 0.8
# rdmax ->
# xmxlai ->
# keffflag -> 0
# lkeff -> -9999
# plant.data.decfct ->
# plant.data.dropfc ->
# 
# h0_min_depth = None
# h0_max_om = None
# 
# wepppy.wepp.soils.utils.WeppSoilUtil::modify_initial_sat(initial_sat=0.75)
Any comments:
1 0
'Leptosol'	 'loam'	 3	 0.06	 0.75	 10412000.0	 0.0257	 1.715
	200.0	 1.39	 15.7326	 1.0	 0.2513	 0.1346	 36.0	 21.0	 0.65	 10.0	 6.0
	1200.0	 1.39	 15.7326	 1.0	 0.2513	 0.1346	 36.0	 21.0	 0.65	 10.0	 6.0
	1500.0	 1.38	 14.9503	 1.0	 0.2588	 0.1411	 34.0	 23.0	 0.43	 10.0	 10.0
1 10000.0 0.915
