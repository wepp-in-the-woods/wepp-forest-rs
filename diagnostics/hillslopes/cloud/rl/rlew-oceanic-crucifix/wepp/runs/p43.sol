9002
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2025-09-26 10:00:56.465353
# Source Data: Surgo
# 
# Mukey: 3332311
# Major Component: 24909690 (comppct_r = 40.0)
# Texture: loam
# 
# Chkey   hzname  mask hzdepb_r  ksat_r fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 74186339   Oi     X        2.0   350.0        0.0         0.0          0.2     7.0    66.8    10.0    75.0
# 74186340   Oe     X        3.0   100.0        0.0         0.0          0.2     7.0    66.8    10.0    70.0
# 74186343   A              18.0    30.0        0.0        11.0         1.08     8.0    47.0    13.1     4.5
# 74186342   Bw1            40.0    30.0        0.0         0.0         1.14     9.0    46.0    12.9     2.0
# 74186344   2Bw2           75.0    30.0        0.0         0.0         1.57     7.0    69.0    12.0    0.75
# 74186341   2C            145.0    30.0        0.0         0.0         1.57     5.0    66.0    12.1     0.2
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
# 74186343::wilt_pt estimated from wfifteenbar_r and rock
# 74186343::field_cap estimated from wthirdbar_r and rock
# 74186342::wilt_pt estimated from wfifteenbar_r and rock
# 74186342::field_cap estimated from wthirdbar_r and rock
# 74186344::wilt_pt estimated from wfifteenbar_r and rock
# 74186344::field_cap estimated from wthirdbar_r and rock
# 74186341::wilt_pt estimated from wfifteenbar_r and rock
# 74186341::field_cap estimated from wthirdbar_r and rock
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
# Build Date: 2025-09-26 10:01:03.065560
# Source File: :/wc1/runs/rl/rlew-oceanic-crucifix/soils/3332311.sol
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
'Humic Vitrixerands-Vitrandic Haploxerepts-Vitrandic Humixerepts families complex, 25 to 70 percent slopes'	 'ASHY-L'	 5	 0.06	 0.75	 1000000	 6e-05	 1
	180.0	 1.08	 30	 10.0	 0.2562	 0.0876	 47.0	 8.0	 4.5	 14.0	 11.0	 0.06861	 0.4517	 0.005834	 1.538	 118.7	 0.1032	 0.2024
	200.0	 1.14	 30	 10.0	 0.2494	 0.0722	 46.0	 9.0	 2.0	 9.3	 21.0	 0.06909	 0.4397	 0.006075	 1.528	 89.34	 0.1034	 0.2048
	400.0	 1.14	 108.0	 10.0	 0.2494	 0.0722	 46.0	 9.0	 2.0	 9.3	 21.0	 0.06909	 0.4397	 0.006075	 1.528	 89.34	 0.1034	 0.2048
	750.0	 1.57	 108.0	 1.0	 0.184	 0.07	 69.0	 7.0	 0.75	 5.3	 53.0	 0.05793	 0.3546	 0.01828	 1.52	 43.21	 0.07394	 0.1769
	1600.0	 1.57	 108.0	 1.0	 0.148	 0.044	 66.0	 5.0	 0.2	 2.8	 53.0	 0.05478	 0.3497	 0.01726	 1.518	 42.6	 0.07134	 0.1736
1 10000.0 0.01
