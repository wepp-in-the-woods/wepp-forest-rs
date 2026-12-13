9003
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2023-06-15 21:56:07.042863
# Source Data: Surgo
# 
# Mukey: 762980
# Major Component: 21339117 (comppct_r = 50.0)
# Texture: sand loam
# 
# Chkey   hzname  mask hzdepb_r  ksat_r fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 62880688   Oi     X        3.0   300.0        0.0         0.0          0.5    15.0    35.0     5.0    85.0
# 62880681   A               8.0   28.22        0.0        20.0          1.5    10.0    70.0    12.3     1.0
# 62880682   E              28.0   28.22        0.0        20.0         1.48     6.0    70.0    13.0     0.5
# 62880683   EB1            51.0   28.22        6.0        24.0          1.5     8.0    72.0    12.5     0.5
# 62880684   EB2            62.0   28.22        5.0        35.0          1.5     8.0    72.0    12.5     0.5
# 62880685   E and Bt          82.0   28.22       33.0        28.0         1.48    12.0    65.0    10.3     0.5
# 62880686   E and Bt         102.0    9.17       33.0        27.0         1.53    22.0    65.0    14.8     0.5
# 62880687   C             125.0   28.22       33.0        22.0         1.51    15.0    70.0    11.0     0.0
# 62880689   R      R      150.0    0.05         -           -           1.4     7.0    66.8    10.0     7.0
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
# ksat_r       ->      28.000
# dbthirdbar_r ->       1.400
# smr          ->      55.500
# field_cap    ->       0.242
# wilt_pt      ->       0.115
# 
# Build Notes:
# initial assumed ksat = 0.750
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
# Build Date: 2023-06-15 21:56:25.873925
# Source File: :/geodata/weppcloud_runs/srivas42-polymorphous-wok/soils/762980.sol
# 
# Replacements
# --------------------------
# luse -> forest high sev fire
# stext -> sand loam
# ki -> 400000
# kr -> 0.00014
# shcrit -> 2
# avke -> 15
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
# wepppy.wepp.soils.utils.WeppSoilUtil::modify_kslast
Any comments:
1 0
1	 'forest high sev fire'	 303	 'sand loam'	 0.1
'Bullwark-Catamount families-Rubble land complex, 10 to 40 percent slopes'	 'CBV-SL'	 7	 0.16	 0.75	 400000	 0.00014	 2
	80.0	 1.5	 15	 10.0	 0.2212	 0.0981	 70.0	 10.0	 1.0	 7.3	 48.0	 0.06431	 0.3769	 0.01745	 1.516	 49.99	 0.08202	 0.1885
	280.0	 1.48	 101.592	 10.0	 0.164	 0.054	 70.0	 6.0	 0.5	 4.5	 54.4	 0.05772	 0.3731	 0.01768	 1.562	 65.73	 0.07139	 0.1712
	510.0	 1.5	 101.592	 1.0	 0.14	 0.052	 72.0	 8.0	 0.5	 5.6	 67.8	 0.06073	 0.3741	 0.01854	 1.558	 61.72	 0.07427	 0.175
	620.0	 1.5	 101.592	 1.0	 0.11	 0.042	 72.0	 8.0	 0.5	 5.6	 76.0	 0.06073	 0.3741	 0.01854	 1.558	 61.72	 0.07427	 0.175
	820.0	 1.48	 101.592	 1.0	 0.09	 0.042	 65.0	 12.0	 0.5	 7.7	 84.01	 0.06842	 0.3825	 0.01515	 1.466	 38.31	 0.0934	 0.2063
	1020.0	 1.53	 33.012	 1.0	 0.122	 0.076	 65.0	 22.0	 0.5	 12.5	 83.2	 0.0867	 0.3923	 0.01538	 1.378	 22.33	 0.1258	 0.2472
	1400.0	 1.51	 101.592	 1.0	 0.098	 0.048	 70.0	 15.0	 0.0	 5.9	 83.8	 0.07373	 0.3853	 0.01702	 1.466	 38.52	 0.09733	 0.2106
1 10000.0 0.02
