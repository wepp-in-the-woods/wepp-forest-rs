9003
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2025-10-17 16:47:07.646161
# Source Data: Surgo
# 
# Mukey: 762958
# Major Component: 26663509 (comppct_r = 40.0)
# Texture: sand loam
# 
# Chkey   hzname  mask hzdepb_r  ksat_r fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 79608181   A              10.0   28.22        0.0         0.0         1.52    10.0    75.0     8.7     1.0
# 79608182   Bw             25.0   28.22        0.0         0.0         1.52    10.0    75.0     8.7     0.5
# 79608180   R      R       50.0    0.05         -           -        1.5196     7.0    66.8    10.0     7.0
# 
# Restricting Layer:
# ksat threshold: 2.00000
# type: Lithic bedrock
# ksat: 0.05000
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
# 79608181::wilt_pt estimated from wfifteenbar_r and rock
# 79608181::field_cap estimated from wthirdbar_r and rock
# 79608182::wilt_pt estimated from wfifteenbar_r and rock
# 79608182::field_cap estimated from wthirdbar_r and rock
# 79608180::using default rock content of 55.5%
# 79608180::wilt_pt estimated from rosetta2
# 79608180::field_cap estimated from rosetta2
# 79608180::bd estimated from sand, vfs, and clay
# res_lyr_i 2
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
# wepppy.wepp.soils.utils.WeppSoilUtil::9003.0migration
# Build Date: 2025-10-17 16:47:27.955675
# Source File: :/geodata/wc1/runs/sa/sacerdotal-calliope/soils/762958.sol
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
# wepppy.wepp.soils.utils.WeppSoilUtil::modify_kslast(kslast=0.12)
# wepppy.wepp.soils.utils.WeppSoilUtil::clip_soil_depth(max_depth=395)
Any comments:
1 0
0	 'tall grass'	 400	 'sand loam'	 -9999
'Cypher-Ratake families complex, 5 to 40 percent slopes'	 'GRV-COSL'	 3	 0.16	 0.75	 400000	 0.0001	 2
	100.0	 1.52	 30	 10.0	 0.216	 0.1	 75.0	 10.0	 1.0	 8.9	 54.0	 0.06389	 0.3756	 0.01972	 1.571	 62.89	 0.07597	 0.1752
	200.0	 1.52	 30	 10.0	 0.206	 0.09	 75.0	 10.0	 0.5	 8.6	 54.0	 0.06389	 0.3756	 0.01972	 1.571	 62.89	 0.07597	 0.1752
	395	 1.52	 101.592	 10.0	 0.206	 0.09	 75.0	 10.0	 0.5	 8.6	 54.0	 0.06389	 0.3756	 0.01972	 1.571	 62.89	 0.07597	 0.1752
1 10000.0 0.12
