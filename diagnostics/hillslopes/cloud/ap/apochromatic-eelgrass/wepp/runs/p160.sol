9003
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2025-11-12 18:00:17.258976
# Source Data: Surgo
# 
# Mukey: 763012
# Major Component: 26663718 (comppct_r = 40.0)
# Texture: sand loam
# 
# Chkey   hzname  mask hzdepb_r  ksat_r fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 79608630   A              20.0   28.22       27.0        13.0         1.46    10.0    60.0    14.7     2.0
# 79608629   Bw             33.0   28.22       13.0        20.0         1.48    12.0    68.3    10.8     1.0
# 79608627   C1             69.0   28.22        6.0        32.0         1.48    15.0    60.0     9.9     0.5
# 79608628   C2            107.0   28.22       13.0        13.0         1.46    10.0    65.0    11.5     0.0
# 79608631   Cr     R      132.0    0.21         -           -        1.5196     7.0    66.8    10.0     7.0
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
# 79608630::wilt_pt estimated from wfifteenbar_r and rock
# 79608630::field_cap estimated from wthirdbar_r and rock
# 79608629::wilt_pt estimated from wfifteenbar_r and rock
# 79608629::field_cap estimated from wthirdbar_r and rock
# 79608627::wilt_pt estimated from wfifteenbar_r and rock
# 79608627::field_cap estimated from wthirdbar_r and rock
# 79608628::wilt_pt estimated from wfifteenbar_r and rock
# 79608628::field_cap estimated from wthirdbar_r and rock
# 79608631::using default rock content of 55.5%
# 79608631::wilt_pt estimated from rosetta2
# 79608631::field_cap estimated from rosetta2
# 79608631::bd estimated from sand, vfs, and clay
# res_lyr_i 4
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
# Build Date: 2025-11-12 18:00:45.310680
# Source File: :/geodata/wc1/runs/bi/biogeographic-six/soils/763012.sol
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
# wepppy.wepp.soils.utils.WeppSoilUtil::modify_kslast(kslast=0.25)
# wepppy.wepp.soils.utils.WeppSoilUtil::clip_soil_depth(max_depth=395)
Any comments:
1 0
0	 'tall grass'	 400	 'sand loam'	 -9999
'Moran family-Lithic Cryorthents-Leighcan family complex, 40 to 75 percent slopes'	 'STV-FSL'	 3	 0.02	 0.75	 400000	 0.0001	 2
	200.0	 1.46	 30	 10.0	 0.232	 0.114	 60.0	 10.0	 2.0	 9.1	 53.8	 0.06503	 0.3797	 0.01322	 1.469	 37.47	 0.09132	 0.2029
	330.0	 1.48	 101.592	 10.0	 0.232	 0.114	 68.3	 12.0	 1.0	 10.5	 53.77	 0.06844	 0.3846	 0.01637	 1.486	 44.71	 0.09022	 0.2012
	395	 1.48	 101.592	 1.0	 0.196	 0.1	 60.0	 15.0	 0.5	 12.5	 64.04	 0.07422	 0.3856	 0.01331	 1.424	 27.22	 0.1071	 0.2244
1 10000.0 0.25
