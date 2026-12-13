9002
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2026-03-17 19:13:41.540750
# Source Data: Surgo
# 
# Mukey: 2711250
# Major Component: 27422895 (comppct_r = 85.0)
# Texture: silt loam
# 
# Chkey   hzname  mask hzdepb_r  ksat_r fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 81898008   Oi     X        2.0   373.0        0.0         0.0          0.2    15.0    50.0     5.0    75.0
# 81898009   H1             17.0     9.0        0.0         0.0          0.9    23.5    24.5    10.0     7.5
# 81898010   H2             60.0     9.0        0.0         0.0         0.85    30.0    17.8    10.9     7.5
# 81898011   H3            236.0     9.0        0.0         0.0         1.05    47.5     5.5     2.7     3.5
# 81898012   H4            246.016.631501366310218         -           -        1.5196     7.0    66.8    10.0     7.0
# 
# Restricting Layer:
# ksat threshold: 2.00000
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
# 81898009::wilt_pt estimated from wfifteenbar_r and rock
# 81898009::field_cap estimated from wthirdbar_r and rock
# 81898010::wilt_pt estimated from wfifteenbar_r and rock
# 81898010::field_cap estimated from wthirdbar_r and rock
# 81898011::wilt_pt estimated from wfifteenbar_r and rock
# 81898011::field_cap estimated from wthirdbar_r and rock
# 81898012::using default rock content of 55.5%
# 81898012::ksat_r estimated from rosetta2
# 81898012::wilt_pt estimated from rosetta2
# 81898012::field_cap estimated from rosetta2
# 81898012::bd estimated from sand, vfs, and clay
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
# wepppy.wepp.soils.utils.WeppSoilUtil::9002migration
# Build Date: 2026-10-30 17:47:36.581111
# Source File: :/wc1/runs/cl/clogging-starch/soils/2711250.sol
# 
# Replacements
# --------------------------
# luse -> bare
# stext -> silt loam
# ki -> 1000000
# kr -> 8.00E-05
# shcrit -> 1.5
# avke -> 6
# bd ->
# ksflag -> 0
# ksatadj -> 1
# ksatfac -> 100
# ksatrec -> 0.3
# pmet_kcb -> 0.95
# pmet_rawp -> 0.8
# rdmax -> 0.2
# xmxlai -> 9
# keffflag -> 1
# lkeff -> 0.1
# plant.data.decfct -> 1
# plant.data.dropfc -> 1
# 
# h0_min_depth = None
# h0_max_om = None
# 
# wepppy.wepp.soils.utils.WeppSoilUtil::modify_initial_sat(initial_sat=0.75)
Any comments:
3 0
0	 'bare'	 'silt loam'	 100 	 0.3
'Astoria silt loam, 5 to 30 percent slopes'	 'SIL'	 5	 0.16	 0.75	 500000	 7.5e-05	 2
	170.0	 0.9	 6	 10.0	 0.2995	 0.1477	 24.5	 23.5	 7.5	 57.5	 2.5	 0.1012	 0.5433	 0.003793	 1.48	 144.1	 0.1648	 0.2676
	200.0	 0.85	 6	 1.0	 0.3087	 0.161	 17.8	 30.0	 7.5	 40.0	 2.5	 0.1131	 0.5784	 0.003977	 1.445	 165.0	 0.1884	 0.2963
	600.0	 0.85	 32.4	 1.0	 0.3087	 0.161	 17.8	 30.0	 7.5	 40.0	 2.5	 0.1131	 0.5784	 0.003977	 1.445	 165.0	 0.1884	 0.2963
	2360.0	 1.05	 32.4	 1.0	 0.3169	 0.2328	 5.5	 47.5	 3.5	 40.0	 2.5	 0.1311	 0.5645	 0.005778	 1.36	 53.67	 0.2181	 0.349
	2600.0	 1.52	 59.8734	 1.0	 0.188	 0.09	 66.8	 7.0	 7.0	 11.3	 55.5	 0.05875	 0.3645	 0.01673	 1.516	 46.72	 0.07638	 0.181
0 10000.0 0.01
1	 'bare'	 'silt loam'	 100 	 0.3
'Astoria silt loam, 5 to 30 percent slopes'	 'SIL'	 5	 0.16	 0.75	 1000000	 8e-05	 1.5
	170.0	 0.9	 6	 10.0	 0.2995	 0.1477	 24.5	 23.5	 7.5	 57.5	 2.5	 0.1012	 0.5433	 0.003793	 1.48	 144.1	 0.1648	 0.2676
	200.0	 0.85	 6	 1.0	 0.3087	 0.161	 17.8	 30.0	 7.5	 40.0	 2.5	 0.1131	 0.5784	 0.003977	 1.445	 165.0	 0.1884	 0.2963
	600.0	 0.85	 32.4	 1.0	 0.3087	 0.161	 17.8	 30.0	 7.5	 40.0	 2.5	 0.1131	 0.5784	 0.003977	 1.445	 165.0	 0.1884	 0.2963
	2360.0	 1.05	 32.4	 1.0	 0.3169	 0.2328	 5.5	 47.5	 3.5	 40.0	 2.5	 0.1311	 0.5645	 0.005778	 1.36	 53.67	 0.2181	 0.349
	2600.0	 1.52	 59.8734	 1.0	 0.188	 0.09	 66.8	 7.0	 7.0	 11.3	 55.5	 0.05875	 0.3645	 0.01673	 1.516	 46.72	 0.07638	 0.181
0 10000.0 0.01
0	 'forest'	 'silt loam'	 1.5 	 0.3
'Astoria silt loam, 5 to 30 percent slopes'	 'SIL'	 5	 0.16	 0.75	 1000000	 5e-05	 1.5
	170.0	 0.9	 40	 10.0	 0.2995	 0.1477	 24.5	 23.5	 7.5	 57.5	 2.5	 0.1012	 0.5433	 0.003793	 1.48	 144.1	 0.1648	 0.2676
	200.0	 0.85	 40	 1.0	 0.3087	 0.161	 17.8	 30.0	 7.5	 40.0	 2.5	 0.1131	 0.5784	 0.003977	 1.445	 165.0	 0.1884	 0.2963
	600.0	 0.85	 32.4	 1.0	 0.3087	 0.161	 17.8	 30.0	 7.5	 40.0	 2.5	 0.1131	 0.5784	 0.003977	 1.445	 165.0	 0.1884	 0.2963
	2360.0	 1.05	 32.4	 1.0	 0.3169	 0.2328	 5.5	 47.5	 3.5	 40.0	 2.5	 0.1311	 0.5645	 0.005778	 1.36	 53.67	 0.2181	 0.349
	2600.0	 1.52	 59.8734	 1.0	 0.188	 0.09	 66.8	 7.0	 7.0	 11.3	 55.5	 0.05875	 0.3645	 0.01673	 1.516	 46.72	 0.07638	 0.181
0 10000.0 0.01
