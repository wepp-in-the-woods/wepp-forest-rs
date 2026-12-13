9003
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2025-11-12 18:00:28.722413
# Source Data: Surgo
# 
# Mukey: 766672
# Major Component: 26663589 (comppct_r = 55.0)
# Texture: loam
# 
# Chkey   hzname  mask hzdepb_r  ksat_r fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 79608334   Oi     X        2.0   300.0        0.0         0.0          0.5    15.0    35.0     5.0    85.0
# 79608335   Oe     X        5.0   300.0        0.0         0.0          0.5    15.0    35.0     5.0    85.0
# 79608331   A/E            20.0    9.17        0.0         0.0         1.25    25.0    38.5    11.4     1.5
# 79608333   E              36.0   28.22        0.0         0.0         1.48    15.0    60.0     9.9     1.5
# 79608329   Bg             51.0   28.22        0.0         0.0         1.51    10.0    70.0    12.3     0.5
# 79608332   BCg            79.0   28.22        0.0         0.0         1.52    10.0    72.0    12.7     0.5
# 79608330   Cg            127.0   28.22        0.0         0.0         1.48     5.0    72.0    13.2     0.0
# 79608336   Cr     R      157.0    0.21         -           -        1.5196     7.0    66.8    10.0     7.0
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
# 79608331::wilt_pt estimated from wfifteenbar_r and rock
# 79608331::field_cap estimated from wthirdbar_r and rock
# 79608333::wilt_pt estimated from wfifteenbar_r and rock
# 79608333::field_cap estimated from wthirdbar_r and rock
# 79608329::wilt_pt estimated from wfifteenbar_r and rock
# 79608329::field_cap estimated from wthirdbar_r and rock
# 79608332::wilt_pt estimated from wfifteenbar_r and rock
# 79608332::field_cap estimated from wthirdbar_r and rock
# 79608330::wilt_pt estimated from wfifteenbar_r and rock
# 79608330::field_cap estimated from wthirdbar_r and rock
# 79608336::using default rock content of 55.5%
# 79608336::wilt_pt estimated from rosetta2
# 79608336::field_cap estimated from rosetta2
# 79608336::bd estimated from sand, vfs, and clay
# res_lyr_i 7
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
# Build Date: 2025-11-12 18:00:43.648064
# Source File: :/geodata/wc1/runs/bi/biogeographic-six/soils/766672.sol
# 
# Replacements
# --------------------------
# luse -> forest moderate sev fire
# stext -> loam
# ki -> 1000000
# kr -> 8.00E-05
# shcrit -> 1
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
# lkeff -> 1
# 
# h0_min_depth = None
# h0_max_om = None
# 
# wepppy.wepp.soils.utils.WeppSoilUtil::modify_initial_sat(initial_sat=0.75)
# wepppy.wepp.soils.utils.WeppSoilUtil::modify_kslast(kslast=0.25)
# wepppy.wepp.soils.utils.WeppSoilUtil::clip_soil_depth(max_depth=395)
Any comments:
1 0
0	 'forest moderate sev fire'	 302	 'loam'	 1
'Cryaquepts-Cryaquolls complex, 0 to 15 percent slopes'	 'GR-L'	 3	 0.16	 0.75	 1000000	 8e-05	 1
	200.0	 1.25	 20	 10.0	 0.3515	 0.1706	 38.5	 25.0	 1.5	 16.1	 32.0	 0.09681	 0.4507	 0.006946	 1.405	 27.47	 0.1508	 0.2723
	360.0	 1.48	 101.592	 10.0	 0.2492	 0.1365	 60.0	 15.0	 1.5	 10.7	 37.0	 0.07422	 0.3856	 0.01331	 1.424	 27.22	 0.1071	 0.2244
	395	 1.51	 101.592	 1.0	 0.208	 0.088	 70.0	 10.0	 0.5	 6.7	 52.0	 0.06412	 0.3746	 0.01756	 1.514	 48.25	 0.08186	 0.1883
1 10000.0 0.25
