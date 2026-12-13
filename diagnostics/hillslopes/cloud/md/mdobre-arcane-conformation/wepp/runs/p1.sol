9002
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2025-07-08 12:02:46.411323
# Source Data: Surgo
# 
# Mukey: 3120525
# Major Component: 25455531 (comppct_r = 40.0)
# Texture: silt loam
# 
# Chkey   hzname  mask hzdepb_r  ksat_r fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 75981036   A               8.0     9.0        0.0         0.0          0.8    10.0    21.2    13.6     4.0
# 75981033   Bw             36.0     9.0        0.0         0.0          0.9    10.0    21.2    13.6     3.0
# 75981034   2Btb1          56.0     9.0       10.0        25.0          1.4    21.5    36.6    28.2     2.0
# 75981035   2Btb2          71.0     2.7       10.0        30.0         1.45    28.0    27.1    17.3     1.0
# 75981032   2R             97.016.6315013663102         -           -        1.5196     7.0    66.8    10.0     7.0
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
# 75981036::wilt_pt estimated from wfifteenbar_r and rock
# 75981036::field_cap estimated from wthirdbar_r and rock
# 75981033::wilt_pt estimated from wfifteenbar_r and rock
# 75981033::field_cap estimated from wthirdbar_r and rock
# 75981034::wilt_pt estimated from wfifteenbar_r and rock
# 75981034::field_cap estimated from wthirdbar_r and rock
# 75981035::wilt_pt estimated from wfifteenbar_r and rock
# 75981035::field_cap estimated from wthirdbar_r and rock
# 75981032::using default rock content of 55.5%
# 75981032::ksat_r estimated from rosetta2
# 75981032::wilt_pt estimated from rosetta2
# 75981032::field_cap estimated from rosetta2
# 75981032::bd estimated from sand, vfs, and clay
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
# Build Date: 2025-07-08 12:03:16.971472
# Source File: :/geodata/wc1/runs/md/mdobre-barbaric-frock/soils/3120525.sol
# 
# Replacements
# --------------------------
# luse -> forest high sev fire
# stext -> silt loam
# ki -> 1000000
# kr -> 0.00012
# shcrit -> 1.5
# avke -> 10
# ksflag -> 0
# ksatadj -> 1
# ksatfac -> 100
# ksatrec -> 0.3
# pmet_kcb -> 0.95
# pmet_rawp -> 0.8
# rdmax -> 0.3
# xmxlai -> 2
# keffflag -> 1
# lkeff -> 0.1
# 
# h0_min_depth = None
# h0_max_om = None
# 
# wepppy.wepp.soils.utils.WeppSoilUtil::modify_initial_sat(initial_sat=0.75)
Any comments:
1 0
1	 'forest high sev fire'	 'silt loam'	 100 	 0.3
'Syrupcreek-Limberjim-Larabee complex, 30 to 60 percent slopes'	 'ASHY-SIL'	 6	 0.23	 0.75	 1000000	 0.00012	 1.5
	80.0	 0.8	 10	 10.0	 0.2653	 0.076	 21.2	 10.0	 4.0	 25.0	 25.0	 0.08347	 0.5452	 0.002596	 1.615	 315.0	 0.1319	 0.2101
	200.0	 0.9	 10	 10.0	 0.2512	 0.0712	 21.2	 10.0	 3.0	 15.0	 20.0	 0.07964	 0.516	 0.002748	 1.618	 216.4	 0.1234	 0.2044
	360.0	 0.9	 32.4	 10.0	 0.2512	 0.0712	 21.2	 10.0	 3.0	 15.0	 20.0	 0.07964	 0.516	 0.002748	 1.618	 216.4	 0.1234	 0.2044
	560.0	 1.4	 32.4	 1.0	 0.28	 0.14	 36.6	 21.5	 2.0	 15.0	 67.5	 0.08867	 0.4062	 0.006765	 1.412	 14.86	 0.136	 0.2534
	710.0	 1.45	 9.72	 1.0	 0.302	 0.174	 27.1	 28.0	 1.0	 15.0	 67.0	 0.09977	 0.4074	 0.006091	 1.38	 8.727	 0.1552	 0.2741
	1000.0	 1.52	 59.8734	 1.0	 0.188	 0.09	 66.8	 7.0	 7.0	 11.3	 55.5	 0.05875	 0.3645	 0.01673	 1.516	 46.72	 0.07638	 0.181
1 10000.0 0.01
