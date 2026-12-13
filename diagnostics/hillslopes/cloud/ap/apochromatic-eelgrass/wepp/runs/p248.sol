9003
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2025-11-12 18:00:18.914908
# Source Data: Surgo
# 
# Mukey: 763002
# Major Component: 26663667 (comppct_r = 40.0)
# Texture: loam
# 
# Chkey   hzname  mask hzdepb_r  ksat_r fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 79608493   Oi     X        3.0   300.0        0.0         0.0          0.5    15.0    35.0     5.0    85.0
# 79608496   A1              4.0   28.22        0.0         8.0         1.32    12.0    48.0    13.5     1.5
# 79608497   A2             13.0   28.22        0.0        19.0          1.5    12.0    73.0    11.5     1.0
# 79608499   Bw             28.0   28.22        0.0        28.0          1.5    12.0    68.3    10.8     0.5
# 79608498   C              39.0   28.22        0.0        28.0         1.48    10.0    70.0    12.3     0.0
# 79608494   Cr     R       66.0    0.21         -           -        1.5196     7.0    66.8    10.0     7.0
# 79608495   R              91.0    0.05         -           -        1.5196     7.0    66.8    10.0     7.0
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
# 79608496::wilt_pt estimated from wfifteenbar_r and rock
# 79608496::field_cap estimated from wthirdbar_r and rock
# 79608497::wilt_pt estimated from wfifteenbar_r and rock
# 79608497::field_cap estimated from wthirdbar_r and rock
# 79608499::wilt_pt estimated from wfifteenbar_r and rock
# 79608499::field_cap estimated from wthirdbar_r and rock
# 79608498::wilt_pt estimated from wfifteenbar_r and rock
# 79608498::field_cap estimated from wthirdbar_r and rock
# 79608494::using default rock content of 55.5%
# 79608494::wilt_pt estimated from rosetta2
# 79608494::field_cap estimated from rosetta2
# 79608494::bd estimated from sand, vfs, and clay
# 79608495::using default rock content of 55.5%
# 79608495::wilt_pt estimated from rosetta2
# 79608495::field_cap estimated from rosetta2
# 79608495::bd estimated from sand, vfs, and clay
# res_lyr_i 5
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
# Build Date: 2025-11-12 18:00:41.895301
# Source File: :/geodata/wc1/runs/bi/biogeographic-six/soils/763002.sol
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
'Catamount, moist-Leighcan families-Rock outcrop complex, 5 to 40 percent slopes'	 'GR-L'	 5	 0.23	 0.75	 1000000	 8e-05	 1
	40.0	 1.32	 20	 10.0	 0.301	 0.1037	 48.0	 12.0	 1.5	 9.0	 40.2	 0.07129	 0.4071	 0.008039	 1.475	 39.23	 0.1057	 0.2165
	130.0	 1.5	 20	 10.0	 0.188	 0.09	 73.0	 12.0	 1.0	 8.5	 63.55	 0.06807	 0.3832	 0.01838	 1.526	 54.02	 0.08448	 0.1904
	200.0	 1.5	 20	 10.0	 0.108	 0.05	 68.3	 12.0	 0.5	 7.7	 80.56	 0.06805	 0.38	 0.01658	 1.482	 41.6	 0.08985	 0.2007
	280.0	 1.5	 101.592	 10.0	 0.108	 0.05	 68.3	 12.0	 0.5	 7.7	 80.56	 0.06805	 0.38	 0.01658	 1.482	 41.6	 0.08985	 0.2007
	395	 1.48	 101.592	 10.0	 0.08	 0.032	 70.0	 10.0	 0.0	 4.3	 84.16	 0.06469	 0.3815	 0.01722	 1.519	 53.57	 0.08241	 0.189
1 10000.0 0.25
