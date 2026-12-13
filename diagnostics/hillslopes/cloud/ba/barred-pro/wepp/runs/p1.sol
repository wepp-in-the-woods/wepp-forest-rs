9002
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2026-06-25 15:51:54.143111
# Source Data: Surgo
# 
# Mukey: 508164
# Major Component: 26411468 (comppct_r = 70.0)
# Texture: loam
# 
# Chkey   hzname  mask hzdepb_r(cm) ksat_r(um/s) fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 78805083   A1             13.0    9.17        0.0         5.0          1.2    15.0    44.3    12.5     5.0
# 78805084   A2             48.0    9.17        0.0         5.0         1.25    15.0    44.3    12.5     3.5
# 78805085   Bw             91.0    9.17        5.0        33.0          1.3    15.0    44.3    12.5     1.5
# 78805086   C             152.0    9.17        5.0        33.0          1.3    15.0    44.3    12.5     0.5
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
# 78805083::wilt_pt estimated from wfifteenbar_r and rock
# 78805083::field_cap estimated from wthirdbar_r and rock
# 78805084::wilt_pt estimated from wfifteenbar_r and rock
# 78805084::field_cap estimated from wthirdbar_r and rock
# 78805085::wilt_pt estimated from wfifteenbar_r and rock
# 78805085::field_cap estimated from wthirdbar_r and rock
# 78805086::wilt_pt estimated from wfifteenbar_r and rock
# 78805086::field_cap estimated from wthirdbar_r and rock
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
# Build Date: 2026-06-25 15:51:55.592464
# Source File: :/wc1/runs/ba/barred-pro/soils/508164.sol
# 
# Replacements
# --------------------------
# luse -> shrub
# stext -> loam
# ki -> 1000000
# kr -> 5.00E-05
# shcrit -> 1
# avke -> 35
# bd ->
# ksflag -> 0
# ksatadj -> 0
# ksatfac -> 1.5
# ksatrec -> 0.3
# pmet_kcb -> 0.95
# pmet_rawp -> 0.8
# rdmax -> 0.5
# xmxlai -> 5
# keffflag -> 0
# lkeff -> -9999
# plant.data.decfct -> 1
# plant.data.dropfc -> 1
# 
# h0_min_depth = None
# h0_max_om = None
# 
# wepppy.wepp.soils.utils.WeppSoilUtil::modify_initial_sat(initial_sat=0.75)
Any comments:
1 0
0	 'shrub'	 'loam'	 1.5 	 0.3
'Parkcity-Dromedary gravelly loams, 30 to 70 percent slopes'	 'GR-L'	 5	 0.09	 0.75	 1000000	 5e-05	 1
	130.0	 1.2	 35	 10.0	 0.3563	 0.1619	 44.3	 15.0	 5.0	 20.0	 38.25	 0.07944	 0.4396	 0.006582	 1.473	 50.59	 0.1205	 0.2318
	200.0	 1.25	 35	 10.0	 0.3401	 0.1457	 44.3	 15.0	 3.5	 15.0	 38.25	 0.0785	 0.428	 0.006882	 1.467	 41.26	 0.1185	 0.2306
	480.0	 1.25	 33.012	 10.0	 0.3401	 0.1457	 44.3	 15.0	 3.5	 15.0	 38.25	 0.0785	 0.428	 0.006882	 1.467	 41.26	 0.1185	 0.2306
	910.0	 1.3	 33.012	 1.0	 0.294	 0.112	 44.3	 15.0	 1.5	 10.0	 59.7	 0.07758	 0.4167	 0.007201	 1.461	 33.77	 0.1167	 0.2296
	1600.0	 1.3	 33.012	 1.0	 0.28	 0.098	 44.3	 15.0	 0.5	 10.0	 59.7	 0.07758	 0.4167	 0.007201	 1.461	 33.77	 0.1167	 0.2296
1 10000.0 0.01
