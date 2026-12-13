9002
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2026-07-21 17:56:22.778205
# Source Data: Surgo
# 
# Mukey: 536472
# Major Component: 27328607 (comppct_r = 51.0)
# Texture: loam
# 
# Chkey   hzname  mask hzdepb_r(cm) ksat_r(um/s) fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 81565439   H1             18.0   28.23        3.0         8.0         1.35    15.0    44.3    12.5     3.5
# 81565440   H2             53.0   91.74        0.0        23.0         1.35    12.5    45.7    12.9    0.25
# 81565441   H3             71.0   91.74        1.0        30.0         1.35    10.0    46.0    12.9    0.25
# 81565442   H4             76.0   28.23         -           -        1.5196     7.0    66.8    10.0     7.0
# 
# Restricting Layer:
# ksat threshold (um/s): 2.00000
# type: -
# ksat: -
# 
# defaults applied to missing chorizon data:
# sandtotal_r  ->      66.800
# claytotal_r  ->       7.000
# om_r         ->       7.000
# cec7_r       ->      11.300
# sandvf_r     ->      10.000
# smr          ->      55.500
# 
# Build Notes:
# 81565439::wilt_pt estimated from wfifteenbar_r and rock
# 81565439::field_cap estimated from wthirdbar_r and rock
# 81565440::wilt_pt estimated from wfifteenbar_r and rock
# 81565440::field_cap estimated from wthirdbar_r and rock
# 81565441::wilt_pt estimated from wfifteenbar_r and rock
# 81565441::field_cap estimated from wthirdbar_r and rock
# 81565442::using default rock content of 55.5%
# 81565442::wilt_pt estimated from rosetta2
# 81565442::field_cap estimated from rosetta2
# 81565442::bd estimated from sand, silt, and clay
# res_lyr_i None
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
# 
# If you change the original contexts of this file please
# indicate it by putting an 'X' in the box here -> [ ]
# 
# 
# 
# wepppy.wepp.soils.utils.WeppSoilUtil::9002.0migration
# Build Date: 2026-07-21 17:56:27.242268
# Source File: :/wc1/runs/pl/plastic-bundling/soils/536472.sol
# 
# Replacements
# --------------------------
# luse -> deciduous forest
# stext -> loam
# ki -> 400000
# kr -> 3.00E-05
# shcrit -> 1
# avke -> 50
# bd ->
# ksflag -> 0
# ksatadj -> 0
# ksatfac -> 1.5
# ksatrec -> 0.3
# pmet_kcb -> 0.95
# pmet_rawp -> 0.8
# rdmax -> 2
# xmxlai -> 5
# keffflag -> 0
# lkeff -> -9999
# plant.data.decfct -> 0.2
# plant.data.dropfc -> 0.2
# 
# h0_min_depth = None
# h0_max_om = None
# 
# wepppy.wepp.soils.utils.WeppSoilUtil::modify_initial_sat(initial_sat=0.75)
Any comments:
1 0
0	 'deciduous forest'	 'loam'	 1.5 	 0.3
'Dekalb and Gilpin stony soils, 25 to 70 percent slopes'	 'ST-L'	 5	 0.23	 0.75	 400000	 3e-05	 1
	180.0	 1.35	 50	 10.0	 0.3379	 0.1519	 44.3	 15.0	 3.5	 11.3	 35.48	 0.07666	 0.4056	 0.007536	 1.453	 27.73	 0.1152	 0.2286
	200.0	 1.35	 50	 1.0	 0.242	 0.076	 45.7	 12.5	 0.25	 11.3	 63.43	 0.07169	 0.4009	 0.007721	 1.471	 32.76	 0.1068	 0.2175
	530.0	 1.35	 330.264	 1.0	 0.242	 0.076	 45.7	 12.5	 0.25	 11.3	 63.43	 0.07169	 0.4009	 0.007721	 1.471	 32.76	 0.1068	 0.2175
	710.0	 1.35	 330.264	 1.0	 0.208	 0.056	 46.0	 10.0	 0.25	 11.3	 67.22	 0.0669	 0.3961	 0.007677	 1.493	 38.59	 0.09863	 0.2059
	800.0	 1.52	 101.628	 1.0	 0.1958	 0.0815	 66.8	 7.0	 7.0	 11.3	 55.5	 0.05875	 0.3645	 0.01673	 1.516	 46.72	 0.07638	 0.181
1 10000.0 0.01
