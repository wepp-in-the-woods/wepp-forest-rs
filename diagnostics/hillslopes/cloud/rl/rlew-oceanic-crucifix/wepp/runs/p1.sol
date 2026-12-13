9002
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2025-09-26 10:00:55.960531
# Source Data: Surgo
# 
# Mukey: 2686235
# Major Component: 22461373 (comppct_r = 80.0)
# Texture: loam
# 
# Chkey   hzname  mask hzdepb_r  ksat_r fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 66401406   A              23.0     9.0        0.0         3.0         1.23    17.5    43.0    12.1     3.0
# 66401407   C             152.0     9.0        0.0         6.0         1.43    17.5    43.0    12.1     1.5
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
# 66401406::wilt_pt estimated from wfifteenbar_r and rock
# 66401406::field_cap estimated from wthirdbar_r and rock
# 66401407::wilt_pt estimated from wfifteenbar_r and rock
# 66401407::field_cap estimated from wthirdbar_r and rock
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
# Build Date: 2025-09-26 10:01:00.575160
# Source File: :/wc1/runs/rl/rlew-oceanic-crucifix/soils/2686235.sol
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
'Brower very gravelly loam, 40 to 90 percent slopes'	 'GRV-L'	 3	 0.16	 0.75	 1000000	 6e-05	 1
	200.0	 1.23	 30	 10.0	 0.36	 0.158	 43.0	 17.5	 3.0	 18.0	 53.44	 0.08373	 0.4383	 0.006744	 1.452	 39.42	 0.1277	 0.2422
	230.0	 1.23	 32.4	 10.0	 0.36	 0.158	 43.0	 17.5	 3.0	 18.0	 53.44	 0.08373	 0.4383	 0.006744	 1.452	 39.42	 0.1277	 0.2422
	1600.0	 1.43	 32.4	 1.0	 0.284	 0.124	 43.0	 17.5	 1.5	 13.5	 63.34	 0.08028	 0.3926	 0.007932	 1.421	 17.32	 0.122	 0.2381
1 10000.0 0.01
