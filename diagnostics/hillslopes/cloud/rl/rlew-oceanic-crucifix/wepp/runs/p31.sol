9002
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2025-09-26 10:00:56.466054
# Source Data: Surgo
# 
# Mukey: 3332310
# Major Component: 24909860 (comppct_r = 35.0)
# Texture: loam
# 
# Chkey   hzname  mask hzdepb_r  ksat_r fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 74187275   Oi     X        8.0   350.0        0.0         0.0          0.2     7.0    66.8    10.0    75.0
# 74187276   A              30.0     7.5        0.0         0.0         1.35    10.0    46.0    12.9    3.42
# 74187277   Bt             80.0     7.5        0.0         0.0         1.59    17.0    43.0    12.2    0.95
# 74187278   C             120.0     7.5        0.0         0.0         1.52    17.0    43.0    12.2    0.42
# 74187274   Cr     R      150.0     0.2         -           -        1.5196     7.0    66.8    10.0     7.0
# 
# Restricting Layer:
# ksat threshold: 2.00000
# type: Paralithic bedrock
# ksat: 0.20000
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
# 74187276::wilt_pt estimated from wfifteenbar_r and rock
# 74187276::field_cap estimated from wthirdbar_r and rock
# 74187277::wilt_pt estimated from wfifteenbar_r and rock
# 74187277::field_cap estimated from wthirdbar_r and rock
# 74187278::wilt_pt estimated from wfifteenbar_r and rock
# 74187278::field_cap estimated from wthirdbar_r and rock
# 74187274::using default rock content of 55.5%
# 74187274::wilt_pt estimated from rosetta2
# 74187274::field_cap estimated from rosetta2
# 74187274::bd estimated from sand, vfs, and clay
# res_lyr_i 4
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
# Build Date: 2025-09-26 10:00:58.875353
# Source File: :/wc1/runs/rl/rlew-oceanic-crucifix/soils/3332310.sol
# 
# Replacements
# --------------------------
# luse -> tall grass
# stext -> loam
# ki -> 1000000
# kr -> 6.00E-05
# shcrit -> 1
# avke -> 30
# ksflag -> 0
# ksatadj -> 0
# ksatfac -> 1.5
# ksatrec -> 0.3
# pmet_kcb -> 0.95
# pmet_rawp -> 0.8
# rdmax -> 0.4
# xmxlai -> 5
# keffflag -> 0
# lkeff -> -9999
# 
# h0_min_depth = None
# h0_max_om = None
# 
# wepppy.wepp.soils.utils.WeppSoilUtil::modify_initial_sat(initial_sat=0.75)
Any comments:
1 0
0	 'tall grass'	 'loam'	 1.5 	 0.3
'Vitrandic Argixerolls family-Humic Vitrixerands family-Humic Vitrixerands family, gravelly substratum complex 20 to 55 percent slopes'	 'L'	 4	 0.16	 0.75	 1000000	 6e-05	 1
	200.0	 1.35	 30	 10.0	 0.2681	 0.1033	 46.0	 10.0	 3.42	 9.3	 9.0	 0.0669	 0.3961	 0.007677	 1.493	 38.59	 0.09863	 0.2059
	300.0	 1.35	 27.0	 10.0	 0.2681	 0.1033	 46.0	 10.0	 3.42	 9.3	 9.0	 0.0669	 0.3961	 0.007677	 1.493	 38.59	 0.09863	 0.2059
	800.0	 1.59	 27.0	 1.0	 0.2821	 0.1242	 43.0	 17.0	 0.95	 14.3	 5.0	 0.07657	 0.3568	 0.00902	 1.38	 9.303	 0.1199	 0.2344
	1200.0	 1.52	 27.0	 1.0	 0.2816	 0.1161	 43.0	 17.0	 0.42	 13.9	 13.0	 0.07771	 0.372	 0.008516	 1.403	 12.4	 0.1194	 0.2347
1 10000.0 0.00072
