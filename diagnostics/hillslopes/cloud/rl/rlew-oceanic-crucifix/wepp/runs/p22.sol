9002
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2025-09-26 10:00:56.674863
# Source Data: Surgo
# 
# Mukey: 2686280
# Major Component: 22461461 (comppct_r = 75.0)
# Texture: loam
# 
# Chkey   hzname  mask hzdepb_r  ksat_r fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 66401742   Oi     X        3.0   373.0        0.0         0.0          0.2    17.0    43.3    12.2    75.0
# 66401743   Oe     X        8.0   106.0        0.0         0.0          0.2    17.0    43.3    12.2    70.0
# 66401740   A              25.0     9.2        0.0         0.0         1.25    17.0    43.3    12.2     3.0
# 66401741   Bw1            51.0     9.2        0.0         0.0         1.35    17.0    43.3    12.2    0.75
# 66401744   Bw2           112.0    28.0        0.0         0.0         1.35    14.0    66.8    10.6    0.75
# 66401745   2C            152.0    92.0        0.0         0.0         1.25     5.0    93.6     7.0    0.25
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
# 66401740::wilt_pt estimated from wfifteenbar_r and rock
# 66401740::field_cap estimated from wthirdbar_r and rock
# 66401741::wilt_pt estimated from wfifteenbar_r and rock
# 66401741::field_cap estimated from wthirdbar_r and rock
# 66401744::wilt_pt estimated from wfifteenbar_r and rock
# 66401744::field_cap estimated from wthirdbar_r and rock
# 66401745::wilt_pt estimated from wfifteenbar_r and rock
# 66401745::field_cap estimated from wthirdbar_r and rock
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
# Build Date: 2025-09-26 10:00:58.622889
# Source File: :/wc1/runs/rl/rlew-oceanic-crucifix/soils/2686280.sol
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
'Typic Dystrochrepts, dissected stream breaklands'	 'L'	 5	 0.16	 0.75	 1000000	 6e-05	 1
	200.0	 1.25	 30	 10.0	 0.29	 0.1267	 43.3	 17.0	 3.0	 13.0	 10.0	 0.08242	 0.4325	 0.006863	 1.453	 37.13	 0.1252	 0.2396
	250.0	 1.25	 33.12	 10.0	 0.29	 0.1267	 43.3	 17.0	 3.0	 13.0	 10.0	 0.08242	 0.4325	 0.006863	 1.453	 37.13	 0.1252	 0.2396
	510.0	 1.35	 33.12	 1.0	 0.2714	 0.1055	 43.3	 17.0	 0.75	 10.8	 9.0	 0.08068	 0.4095	 0.007455	 1.439	 24.61	 0.1221	 0.2374
	1120.0	 1.35	 100.8	 1.0	 0.2224	 0.106	 66.8	 14.0	 0.75	 9.2	 33.0	 0.07501	 0.4186	 0.01452	 1.472	 60.06	 0.102	 0.2179
	1600.0	 1.25	 331.2	 1.0	 0.058	 0.018	 93.6	 5.0	 0.25	 3.5	 83.0	 0.06023	 0.444	 0.02665	 2.419	 735.0	 0.06031	 0.08935
1 10000.0 0.01
