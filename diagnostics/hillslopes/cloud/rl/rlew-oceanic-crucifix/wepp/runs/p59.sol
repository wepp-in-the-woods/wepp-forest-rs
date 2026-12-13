9002
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2025-09-26 10:00:57.277478
# Source Data: Surgo
# 
# Mukey: 3417697
# Major Component: 25092433 (comppct_r = 45.0)
# Texture: silt loam
# 
# Chkey   hzname  mask hzdepb_r  ksat_r fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 74841016   Oi     X        3.0   350.0        0.0         0.0          0.2     7.0    66.8    10.0    65.0
# 74841022   A              13.0    30.0        0.0         0.0         1.07    10.0    33.0    10.1     4.9
# 74841023   Bw1            38.0    30.0        0.0         0.0         1.07    10.0    33.0    10.1     2.5
# 74841021   2Bw2           63.0     3.0        0.0         0.0         1.47    16.0    30.0     9.5     0.8
# 74841019   2Bw3           76.0     3.0        0.0         0.0         1.47    16.0    44.0    12.3     0.8
# 74841018   2BC            88.0     3.0        0.0         0.0         1.47    15.0    44.0    12.5    0.65
# 74841020   2C            128.0     3.0        0.0         0.0         1.39    16.0    30.0     9.5     0.5
# 74841017   2R     R      150.0     0.4         -           -        1.5196     7.0    66.8    10.0     7.0
# 
# Restricting Layer:
# ksat threshold: 2.00000
# type: Lithic bedrock
# ksat: 0.40000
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
# 74841022::wilt_pt estimated from wfifteenbar_r and rock
# 74841022::field_cap estimated from wthirdbar_r and rock
# 74841023::wilt_pt estimated from wfifteenbar_r and rock
# 74841023::field_cap estimated from wthirdbar_r and rock
# 74841021::wilt_pt estimated from wfifteenbar_r and rock
# 74841021::field_cap estimated from wthirdbar_r and rock
# 74841019::wilt_pt estimated from wfifteenbar_r and rock
# 74841019::field_cap estimated from wthirdbar_r and rock
# 74841018::wilt_pt estimated from wfifteenbar_r and rock
# 74841018::field_cap estimated from wthirdbar_r and rock
# 74841020::wilt_pt estimated from wfifteenbar_r and rock
# 74841020::field_cap estimated from wthirdbar_r and rock
# 74841017::using default rock content of 55.5%
# 74841017::wilt_pt estimated from rosetta2
# 74841017::field_cap estimated from rosetta2
# 74841017::bd estimated from sand, vfs, and clay
# res_lyr_i 7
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
# Build Date: 2025-09-26 10:01:02.279668
# Source File: :/wc1/runs/rl/rlew-oceanic-crucifix/soils/3417697.sol
# 
# Replacements
# --------------------------
# luse -> forest
# stext -> silt loam
# ki -> 1000000
# kr -> 5.00E-05
# shcrit -> 1.5
# avke -> 40
# ksflag -> 0
# ksatadj -> 0
# ksatfac -> 1.5
# ksatrec -> 0.3
# pmet_kcb -> 0.95
# pmet_rawp -> 0.8
# rdmax -> 2
# xmxlai -> 14
# keffflag -> 0
# lkeff -> -9999
# 
# h0_min_depth = None
# h0_max_om = None
# 
# wepppy.wepp.soils.utils.WeppSoilUtil::modify_initial_sat(initial_sat=0.75)
Any comments:
1 0
0	 'forest'	 'silt loam'	 1.5 	 0.3
'Andic Humixerepts-Humic Vitrixerands-Vitrandic Haploxerolls families complex, 10 to 30 percent slopes'	 'ASHY-SIL'	 7	 0.16	 0.75	 1000000	 5e-05	 1.5
	130.0	 1.07	 40	 10.0	 0.2624	 0.0968	 33.0	 10.0	 4.9	 18.3	 7.0	 0.07287	 0.4611	 0.003927	 1.572	 110.4	 0.1105	 0.2024
	200.0	 1.07	 40	 10.0	 0.2355	 0.071	 33.0	 10.0	 2.5	 13.1	 7.0	 0.07287	 0.4611	 0.003927	 1.572	 110.4	 0.1105	 0.2024
	380.0	 1.07	 108.0	 10.0	 0.2355	 0.071	 33.0	 10.0	 2.5	 13.1	 7.0	 0.07287	 0.4611	 0.003927	 1.572	 110.4	 0.1105	 0.2024
	630.0	 1.47	 10.8	 1.0	 0.2843	 0.1133	 30.0	 16.0	 0.8	 11.3	 17.0	 0.07685	 0.3837	 0.005692	 1.458	 14.55	 0.1169	 0.2269
	760.0	 1.47	 10.8	 1.0	 0.2875	 0.115	 44.0	 16.0	 0.8	 11.3	 20.0	 0.07653	 0.3814	 0.008367	 1.422	 16.34	 0.1163	 0.2312
	880.0	 1.47	 10.8	 1.0	 0.2855	 0.1092	 44.0	 15.0	 0.65	 10.8	 24.0	 0.07452	 0.3796	 0.008327	 1.43	 17.33	 0.1129	 0.2269
	1400.0	 1.39	 10.8	 1.0	 0.288	 0.108	 30.0	 16.0	 0.5	 10.2	 25.0	 0.07808	 0.4008	 0.005276	 1.478	 20.34	 0.1181	 0.2268
1 10000.0 0.00144
