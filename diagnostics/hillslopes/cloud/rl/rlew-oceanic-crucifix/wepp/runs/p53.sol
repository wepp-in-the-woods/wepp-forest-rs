9002
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2025-09-26 10:00:56.631983
# Source Data: Surgo
# 
# Mukey: 3417689
# Major Component: 25092460 (comppct_r = 55.0)
# Texture: sand loam
# 
# Chkey   hzname  mask hzdepb_r  ksat_r fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 74841166   Oi     X        5.0   350.0        0.0         0.0          0.2     7.0    66.8    10.0    75.0
# 74841170   A              18.0    30.0        0.0         0.0         1.03     7.0    69.0    12.0     4.9
# 74841169   Bw             49.0     7.5        0.0         0.0         1.51     6.0    78.0    15.1    4.57
# 74841168   C1             85.0    30.0        0.0        18.0         1.55     3.0    80.0    15.4     1.0
# 74841167   C2            134.0    30.0        0.0         0.0         1.57     2.0    81.0    15.5    0.74
# 74841165   Cr     R      159.0     0.2         -           -        1.5196     7.0    66.8    10.0     7.0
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
# 74841170::wilt_pt estimated from wfifteenbar_r and rock
# 74841170::field_cap estimated from wthirdbar_r and rock
# 74841169::wilt_pt estimated from wfifteenbar_r and rock
# 74841169::field_cap estimated from wthirdbar_r and rock
# 74841168::wilt_pt estimated from wfifteenbar_r and rock
# 74841168::field_cap estimated from wthirdbar_r and rock
# 74841167::wilt_pt estimated from wfifteenbar_r and rock
# 74841167::field_cap estimated from wthirdbar_r and rock
# 74841165::using default rock content of 55.5%
# 74841165::wilt_pt estimated from rosetta2
# 74841165::field_cap estimated from rosetta2
# 74841165::bd estimated from sand, vfs, and clay
# res_lyr_i 5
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
# Build Date: 2025-09-26 10:01:01.590644
# Source File: :/wc1/runs/rl/rlew-oceanic-crucifix/soils/3417689.sol
# 
# Replacements
# --------------------------
# luse -> tall grass
# stext -> sand loam
# ki -> 400000
# kr -> 0.0001
# shcrit -> 2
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
0	 'tall grass'	 'sand loam'	 1.5 	 0.3
'Vitrandic Humixerepts family, deep-Vitrandic Humixerepts family-Vitrandic Haploxerolls family complex, 35 to 75 percent slopes'	 'GR-ASHY-SL'	 5	 0.09	 0.75	 400000	 0.0001	 2
	180.0	 1.03	 30	 10.0	 0.2463	 0.1111	 69.0	 7.0	 4.9	 15.2	 46.0	 0.06922	 0.4783	 0.01192	 1.522	 207.2	 0.09651	 0.207
	200.0	 1.51	 30	 10.0	 0.2491	 0.1316	 78.0	 6.0	 4.57	 14.3	 43.0	 0.05701	 0.3716	 0.02176	 1.686	 98.88	 0.06294	 0.1469
	490.0	 1.51	 27.0	 10.0	 0.2491	 0.1316	 78.0	 6.0	 4.57	 14.3	 43.0	 0.05701	 0.3716	 0.02176	 1.686	 98.88	 0.06294	 0.1469
	850.0	 1.55	 108.0	 1.0	 0.126	 0.036	 80.0	 3.0	 1.0	 5.0	 62.28	 0.05151	 0.3577	 0.02415	 1.789	 121.9	 0.05445	 0.1251
	1400.0	 1.57	 108.0	 1.0	 0.128	 0.03	 81.0	 2.0	 0.74	 4.0	 53.0	 0.04967	 0.3517	 0.02534	 1.841	 133.2	 0.05172	 0.1164
1 10000.0 0.00072
