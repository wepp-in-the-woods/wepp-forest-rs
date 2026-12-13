9002
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2025-10-03 07:12:50.704463
# Source Data: Surgo
# 
# Mukey: 1389858
# Major Component: 26394036 (comppct_r = 45.0)
# Texture: silt loam
# 
# Chkey   hzname  mask hzdepb_r  ksat_r fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 78744474   Ap             20.0     2.7        0.0         0.0          1.2    20.0    11.0     8.0     3.0
# 78744477   A              43.0     9.0        0.0         0.0         1.25    22.0     7.0     5.0     2.0
# 78744475   BA             66.0     9.0        0.0         0.0         1.25    24.0     7.0     5.0    0.75
# 78744476   Bt1           155.0     9.0        0.0         0.0          1.4    32.0     6.0     5.0    0.25
# 78744473   Bt2           203.0     9.0        0.0         0.0          1.4    30.0     7.0     5.0    0.25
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
# 78744474::wilt_pt estimated from wfifteenbar_r and rock
# 78744474::field_cap estimated from wthirdbar_r and rock
# 78744477::wilt_pt estimated from wfifteenbar_r and rock
# 78744477::field_cap estimated from wthirdbar_r and rock
# 78744475::wilt_pt estimated from wfifteenbar_r and rock
# 78744475::field_cap estimated from wthirdbar_r and rock
# 78744476::wilt_pt estimated from wfifteenbar_r and rock
# 78744476::field_cap estimated from wthirdbar_r and rock
# 78744473::wilt_pt estimated from wfifteenbar_r and rock
# 78744473::field_cap estimated from wthirdbar_r and rock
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
# Build Date: 2025-10-03 07:13:14.242542
# Source File: :/wc1/runs/du/dumbfounded-patentee/soils/1389858.sol
# 
# Replacements
# --------------------------
# luse -> agriculture crops
# stext -> silt loam
# ki ->
# kr ->
# shcrit ->
# avke ->
# ksflag -> 1
# ksatadj -> 0
# ksatfac -> 0
# ksatrec -> 0
# pmet_kcb -> 0.95
# pmet_rawp -> 0.8
# rdmax ->
# xmxlai ->
# keffflag -> 0
# lkeff -> -9999
# 
# h0_min_depth = None
# h0_max_om = None
# 
# wepppy.wepp.soils.utils.WeppSoilUtil::modify_initial_sat(initial_sat=0.75)
Any comments:
1 0
0	 'agriculture crops'	 'silt loam'	 0 	 0
'Naff-Thatuna complex, 8 to 25 percent slopes'	 'SIL'	 5	 0.16	 0.75	 4951400.0	 0.0094	 3.5
	200.0	 1.2	 9.72	 10.0	 0.282	 0.129	 11.0	 20.0	 3.0	 17.3	 0.0	 0.09081	 0.4667	 0.003284	 1.529	 38.26	 0.1386	 0.2417
	430.0	 1.25	 32.4	 10.0	 0.285	 0.133	 7.0	 22.0	 2.0	 18.6	 0.0	 0.09429	 0.4623	 0.003341	 1.512	 27.12	 0.1438	 0.2512
	660.0	 1.25	 32.4	 1.0	 0.282	 0.128	 7.0	 24.0	 0.75	 19.3	 0.0	 0.09768	 0.4648	 0.003422	 1.497	 24.93	 0.1495	 0.2591
	1550.0	 1.4	 32.4	 1.0	 0.319	 0.182	 6.0	 32.0	 0.25	 24.0	 0.0	 0.1091	 0.4394	 0.004193	 1.415	 9.051	 0.1682	 0.2875
	2200.0	 1.4	 32.4	 1.0	 0.312	 0.171	 7.0	 30.0	 0.25	 22.7	 0.0	 0.1058	 0.4358	 0.004091	 1.427	 9.673	 0.1627	 0.2804
1 10000.0 0.01
