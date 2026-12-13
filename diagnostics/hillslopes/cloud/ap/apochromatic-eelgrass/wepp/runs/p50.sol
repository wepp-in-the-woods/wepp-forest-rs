9003
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2025-11-12 18:00:20.355182
# Source Data: Surgo
# 
# Mukey: 763004
# Major Component: 26663397 (comppct_r = 60.0)
# Texture: sand loam
# 
# Chkey   hzname  mask hzdepb_r  ksat_r fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 79607903   Oi     X        3.0   300.0        0.0         0.0          0.5    15.0    35.0     5.0    85.0
# 79607902   A              11.0   28.22        0.0        21.0         1.35    10.0    66.9    11.8     1.5
# 79607900   AC             28.0   28.22        6.0        19.0         1.52    15.0    70.0    11.0     0.5
# 79607901   C              44.0   28.22       11.0        33.0          1.5    12.0    70.0    11.0     0.0
# 79607904   R      R       69.0    0.05         -           -        1.5196     7.0    66.8    10.0     7.0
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
# 79607902::wilt_pt estimated from wfifteenbar_r and rock
# 79607902::field_cap estimated from wthirdbar_r and rock
# 79607900::wilt_pt estimated from wfifteenbar_r and rock
# 79607900::field_cap estimated from wthirdbar_r and rock
# 79607901::wilt_pt estimated from wfifteenbar_r and rock
# 79607901::field_cap estimated from wthirdbar_r and rock
# 79607904::using default rock content of 55.5%
# 79607904::wilt_pt estimated from rosetta2
# 79607904::field_cap estimated from rosetta2
# 79607904::bd estimated from sand, vfs, and clay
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
# Build Date: 2025-11-12 18:00:45.992609
# Source File: :/geodata/wc1/runs/bi/biogeographic-six/soils/763004.sol
# 
# Replacements
# --------------------------
# luse -> forest low sev fire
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
# rdmax -> 0.3
# xmxlai -> 4
# keffflag -> 1
# lkeff -> 10
# 
# h0_min_depth = None
# h0_max_om = None
# 
# wepppy.wepp.soils.utils.WeppSoilUtil::modify_initial_sat(initial_sat=0.75)
# wepppy.wepp.soils.utils.WeppSoilUtil::modify_kslast(kslast=0.25)
# wepppy.wepp.soils.utils.WeppSoilUtil::clip_soil_depth(max_depth=395)
Any comments:
1 0
0	 'forest low sev fire'	 301	 'sand loam'	 10
'Lithic Cryorthents, subalpine-Rubble land complex, 5 to 40 percent slopes'	 'GRV-SL'	 4	 0.16	 0.75	 400000	 0.00012	 2
	110.0	 1.35	 20	 10.0	 0.208	 0.092	 66.9	 10.0	 1.5	 8.0	 56.55	 0.06733	 0.4088	 0.01456	 1.508	 70.43	 0.08943	 0.1996
	200.0	 1.52	 20	 10.0	 0.2	 0.104	 70.0	 15.0	 0.5	 10.5	 63.25	 0.07354	 0.3828	 0.01711	 1.463	 37.04	 0.09722	 0.2104
	280.0	 1.52	 101.592	 10.0	 0.2	 0.104	 70.0	 15.0	 0.5	 10.5	 63.25	 0.07354	 0.3828	 0.01711	 1.463	 37.04	 0.09722	 0.2104
	395	 1.5	 101.592	 10.0	 0.088	 0.038	 70.0	 12.0	 0.0	 6.6	 83.76	 0.06806	 0.3811	 0.01722	 1.496	 45.45	 0.088	 0.1975
1 10000.0 0.25
