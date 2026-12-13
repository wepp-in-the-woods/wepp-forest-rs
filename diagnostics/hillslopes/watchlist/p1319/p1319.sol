9002
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2026-04-26 00:30:11.313502
# Source Data: Surgo
# 
# Mukey: 2508509
# Major Component: 26614647 (comppct_r = 100.0)
# Texture: sand loam
# 
# Chkey   hzname  mask hzdepb_r  ksat_r fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 79434970   A              38.0    28.0        0.0         0.0          1.3     5.0    70.0    12.9    10.0
# 79434971   Bw             51.0    28.0        0.0        10.0          1.3     5.0    70.0    12.9     2.0
# 79434969   C             152.0   423.0        0.0        70.0          1.6     2.0    95.0     7.1     0.5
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
# 79434970::wilt_pt estimated from wfifteenbar_r and rock
# 79434970::field_cap estimated from wthirdbar_r and rock
# 79434971::wilt_pt estimated from wfifteenbar_r and rock
# 79434971::field_cap estimated from wthirdbar_r and rock
# 79434969::wilt_pt estimated from wfifteenbar_r and rock
# 79434969::field_cap estimated from wthirdbar_r and rock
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
# Build Date: 2026-04-26 00:30:24.629112
# Source File: :/wc1/runs/un/unveiled-grinder/soils/2508509.sol
# 
# Replacements
# --------------------------
# luse -> agriculture crops
# stext -> sand loam
# ki ->
# kr ->
# shcrit ->
# avke ->
# bd ->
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
# plant.data.decfct ->
# plant.data.dropfc ->
# 
# h0_min_depth = None
# h0_max_om = None
# 
# wepppy.wepp.soils.utils.WeppSoilUtil::modify_initial_sat(initial_sat=0.75)
Any comments:
1 1
0	 'agriculture crops'	 'sand loam'	 0 	 0
'Spanaway gravelly sandy loam, 0 to 3 percent slopes'	 'GR-SL'	 4	 0.09	 0.75	 5206090.0	 0.0058	 2.2468
	200.0	 1.3	 100.8	 10.0	 0.2333	 0.1317	 70.0	 5.0	 10.0	 32.0	 40.0	 0.05944	 0.4105	 0.01535	 1.58	 116.7	 0.07442	 0.1744
	380.0	 1.3	 100.8	 10.0	 0.2333	 0.1317	 70.0	 5.0	 10.0	 32.0	 40.0	 0.05944	 0.4105	 0.01535	 1.58	 116.7	 0.07442	 0.1744
	510.0	 1.3	 100.8	 1.0	 0.1	 0.028	 70.0	 5.0	 2.0	 10.0	 73.0	 0.05944	 0.4105	 0.01535	 1.58	 116.7	 0.07442	 0.1744
	1600.0	 1.6	 1522.8	 1.0	 0.036	 0.01	 95.0	 2.0	 0.5	 2.0	 92.5	 0.04867	 0.3513	 0.03432	 3.148	 677.2	 0.04868	 0.05957
1 10000.0 0.01
