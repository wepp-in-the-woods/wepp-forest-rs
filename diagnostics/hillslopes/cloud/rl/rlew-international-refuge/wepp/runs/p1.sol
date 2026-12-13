9002
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2025-11-04 16:06:58.691728
# Source Data: Surgo
# 
# Mukey: 1689271
# Major Component: 24981831 (comppct_r = 60.0)
# Texture: silt loam
# 
# Chkey   hzname  mask hzdepb_r  ksat_r fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 74434150   Oi     X        2.0   373.0        0.0         0.0          0.2    15.0    35.0     5.0    75.0
# 74434154   A              25.0    24.0        0.0         0.0         0.85     8.0    28.0     8.7     3.0
# 74434155   BA             35.0     9.0        0.0         0.0         0.85    20.0    26.5     8.8    1.07
# 74434156   Bt1            66.0     9.0        0.0         0.0         1.46    23.0    21.9     8.8     0.8
# 74434152   2Bt2          109.0     9.0        0.0         0.0         1.46    24.0    34.4    10.2    0.38
# 74434151   2BCt          129.0     9.0        0.0         0.0         1.46    18.0    43.2    12.4    0.26
# 74434153   2C            152.0     9.0        0.0         0.0         1.34     5.0    65.6    12.1    0.26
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
# 74434154::wilt_pt estimated from wfifteenbar_r and rock
# 74434154::field_cap estimated from wthirdbar_r and rock
# 74434155::wilt_pt estimated from wfifteenbar_r and rock
# 74434155::field_cap estimated from wthirdbar_r and rock
# 74434156::wilt_pt estimated from wfifteenbar_r and rock
# 74434156::field_cap estimated from wthirdbar_r and rock
# 74434152::wilt_pt estimated from wfifteenbar_r and rock
# 74434152::field_cap estimated from wthirdbar_r and rock
# 74434151::wilt_pt estimated from wfifteenbar_r and rock
# 74434151::field_cap estimated from wthirdbar_r and rock
# 74434153::wilt_pt estimated from wfifteenbar_r and rock
# 74434153::field_cap estimated from wthirdbar_r and rock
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
# Build Date: 2025-11-04 16:07:05.770051
# Source File: :/wc1/runs/in/intensifying-wallow/soils/1689271.sol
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
'Kruse-Brodeer complex, 15 to 45 percent slopes'	 'ASHY-SIL'	 7	 0.23	 0.75	 1000000	 5e-05	 1.5
	200.0	 0.85	 40	 10.0	 0.2104	 0.0531	 28.0	 8.0	 3.0	 12.0	 4.0	 0.07671	 0.5192	 0.002897	 1.617	 283.8	 0.1199	 0.1993
	250.0	 0.85	 86.4	 10.0	 0.2104	 0.0531	 28.0	 8.0	 3.0	 12.0	 4.0	 0.07671	 0.5192	 0.002897	 1.617	 283.8	 0.1199	 0.1993
	350.0	 0.85	 32.4	 10.0	 0.2406	 0.0781	 26.5	 20.0	 1.07	 13.2	 4.0	 0.09699	 0.5482	 0.003529	 1.503	 193.1	 0.1582	 0.2552
	660.0	 1.46	 32.4	 1.0	 0.3011	 0.1484	 21.9	 23.0	 0.8	 12.9	 5.0	 0.09118	 0.3998	 0.004994	 1.427	 9.9	 0.14	 0.254
	1090.0	 1.46	 32.4	 1.0	 0.3066	 0.1516	 34.4	 24.0	 0.38	 11.6	 9.0	 0.09251	 0.3968	 0.006878	 1.387	 10.1	 0.1432	 0.2614
	1290.0	 1.46	 32.4	 1.0	 0.2769	 0.1132	 43.2	 18.0	 0.26	 8.9	 9.0	 0.08076	 0.387	 0.008204	 1.41	 15.03	 0.1232	 0.2398
	1600.0	 1.34	 32.4	 1.0	 0.1338	 0.0365	 65.6	 5.0	 0.26	 4.0	 26.0	 0.05858	 0.3984	 0.01405	 1.551	 87.74	 0.07641	 0.1789
1 10000.0 0.01
