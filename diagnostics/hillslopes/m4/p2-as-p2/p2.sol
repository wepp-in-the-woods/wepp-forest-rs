9003
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2026-03-31 17:26:11.943974
# Source Data: Surgo
# 
# Mukey: 762961
# Major Component: 26663516 (comppct_r = 50.0)
# Texture: sand loam
# 
# Chkey   hzname  mask hzdepb_r  ksat_r fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 79608187   A              20.0   28.22        0.0        13.0         1.52     9.0    75.0    13.1     2.0
# 79608188   Bw             46.0   28.22        0.0        13.0          1.5    14.0    66.0    10.5     1.0
# 79608189   Cr     R       71.0    0.21         -           -        1.5196     7.0    66.8    10.0     7.0
# 
# Restricting Layer:
# ksat threshold: 2.00000
# type: Paralithic bedrock
# ksat: 0.21000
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
# 79608187::wilt_pt estimated from wfifteenbar_r and rock
# 79608187::field_cap estimated from wthirdbar_r and rock
# 79608188::wilt_pt estimated from wfifteenbar_r and rock
# 79608188::field_cap estimated from wthirdbar_r and rock
# 79608189::using default rock content of 55.5%
# 79608189::wilt_pt estimated from rosetta2
# 79608189::field_cap estimated from rosetta2
# 79608189::bd estimated from sand, vfs, and clay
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
# Build Date: 2026-03-31 17:26:19.804465
# Source File: :/wc1/runs/de/delicate-game/soils/762961.sol
# 
# Replacements
# --------------------------
# luse -> shrub low sev fire
# stext -> sand loam
# ki -> 400000
# kr -> 0.00012
# shcrit -> 2
# avke -> 20
# ksflag -> 0
# ksatadj -> 0
# ksatfac -> 1.3
# ksatrec -> 0.3
# pmet_kcb -> 0.95
# pmet_rawp -> 0.8
# rdmax -> 0.2
# xmxlai -> 2
# keffflag -> 1
# lkeff -> 10
# plant.data.decfct ->
# plant.data.dropfc ->
# 
# h0_min_depth = None
# h0_max_om = None
# 
# wepppy.wepp.soils.utils.WeppSoilUtil::modify_initial_sat(initial_sat=0.75)
# wepppy.wepp.soils.utils.WeppSoilUtil::modify_kslast(kslast=0.001)
# wepppy.wepp.soils.utils.WeppSoilUtil::clip_soil_depth(max_depth=395)
Any comments:
1 0
0	 'shrub low sev fire'	 201	 'sand loam'	 10
'Ratake-Cathedral families-Rock outcrop complex, 40 to 150 percent slopes'	 'GRV-SL'	 2	 0.16	 0.75	 400000	 0.00012	 2
	200.0	 1.52	 20	 10.0	 0.202	 0.094	 75.0	 9.0	 2.0	 9.2	 59.11	 0.06208	 0.3735	 0.01991	 1.584	 66.09	 0.07327	 0.1707
	395	 1.5	 101.592	 10.0	 0.218	 0.112	 66.0	 14.0	 1.0	 12.0	 59.11	 0.07192	 0.3827	 0.01558	 1.45	 34.0	 0.09857	 0.2133
1 10000.0 0.001
