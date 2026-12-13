9002
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2026-04-26 02:03:08.805805
# Source Data: Surgo
# 
# Mukey: 74403
# Major Component: 26582993 (comppct_r = 95.0)
# Texture: loam
# 
# Chkey   hzname  mask hzdepb_r  ksat_r fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 79327236   H1             10.0     9.0        0.0         0.0         1.05    10.0    46.0    12.9     5.5
# 79327234   H2             89.0     9.0        0.0         3.0         1.05    10.0    46.0    12.9     2.0
# 79327235   H3            152.0   300.0        0.0        10.0          1.6     1.5    97.0     7.2    0.25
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
# 79327236::wilt_pt estimated from wfifteenbar_r and rock
# 79327236::field_cap estimated from wthirdbar_r and rock
# 79327234::wilt_pt estimated from wfifteenbar_r and rock
# 79327234::field_cap estimated from wthirdbar_r and rock
# 79327235::wilt_pt estimated from wfifteenbar_r and rock
# 79327235::field_cap estimated from wthirdbar_r and rock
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
# Build Date: 2026-04-26 02:03:35.686772
# Source File: :/wc1/runs/ta/taken-brainstem/soils/74403.sol
# 
# Replacements
# --------------------------
# luse -> tall grass
# stext -> loam
# ki -> 1000000
# kr -> 6.00E-05
# shcrit -> 1
# avke -> 30
# bd ->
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
# plant.data.decfct -> 1
# plant.data.dropfc -> 1
# 
# h0_min_depth = None
# h0_max_om = None
# 
# wepppy.wepp.soils.utils.WeppSoilUtil::modify_initial_sat(initial_sat=0.75)
Any comments:
1 0
0	 'tall grass'	 'loam'	 1.5 	 0.3
'Winston gravelly loam, 0 to 8 percent slopes'	 'GR-L'	 4	 0.16	 0.75	 1000000	 6e-05	 1
	100.0	 1.05	 30	 10.0	 0.3246	 0.1231	 46.0	 10.0	 5.5	 25.0	 35.0	 0.07302	 0.4636	 0.005616	 1.523	 119.0	 0.1114	 0.2126
	200.0	 1.05	 30	 1.0	 0.3037	 0.0862	 46.0	 10.0	 2.0	 15.0	 46.65	 0.07302	 0.4636	 0.005616	 1.523	 119.0	 0.1114	 0.2126
	890.0	 1.05	 32.4	 1.0	 0.3037	 0.0862	 46.0	 10.0	 2.0	 15.0	 46.65	 0.07302	 0.4636	 0.005616	 1.523	 119.0	 0.1114	 0.2126
	1600.0	 1.6	 1080.0	 1.0	 0.036	 0.008	 97.0	 1.5	 0.25	 3.0	 82.0	 0.04785	 0.3513	 0.03591	 3.577	 922.3	 0.04785	 0.05466
1 10000.0 0.01
