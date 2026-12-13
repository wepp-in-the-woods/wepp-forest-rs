9002
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2026-06-25 15:51:54.024029
# Source Data: Surgo
# 
# Mukey: 508207
# Major Component: 26411659 (comppct_r = 3.0)
# Texture: loam
# 
# Chkey   hzname  mask hzdepb_r(cm) ksat_r(um/s) fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 78806244   A1             15.0    9.17       10.0        38.0          1.3    23.0    39.5    11.7     3.0
# 78806245   A2             36.0    9.17       15.0        38.0          1.3    23.0    39.5    11.7     2.0
# 78806243   R      R       61.0   0.007         -           -        1.5196     7.0    66.8    10.0     7.0
# 
# Restricting Layer:
# ksat threshold (um/s): 2.00000
# type: Lithic bedrock
# ksat (um/s): 0.00700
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
# 78806244::wilt_pt estimated from wfifteenbar_r and rock
# 78806244::field_cap estimated from wthirdbar_r and rock
# 78806245::wilt_pt estimated from wfifteenbar_r and rock
# 78806245::field_cap estimated from wthirdbar_r and rock
# 78806243::using default rock content of 55.5%
# 78806243::wilt_pt estimated from rosetta2
# 78806243::field_cap estimated from rosetta2
# 78806243::bd estimated from sand, vfs, and clay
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
# wepppy.wepp.soils.utils.WeppSoilUtil::9002.0migration
# Build Date: 2026-06-25 15:51:56.158869
# Source File: :/wc1/runs/ba/barred-pro/soils/508207.sol
# 
# Replacements
# --------------------------
# luse -> shrub
# stext -> loam
# ki -> 1000000
# kr -> 5.00E-05
# shcrit -> 1
# avke -> 35
# bd ->
# ksflag -> 0
# ksatadj -> 0
# ksatfac -> 1.5
# ksatrec -> 0.3
# pmet_kcb -> 0.95
# pmet_rawp -> 0.8
# rdmax -> 0.5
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
0	 'shrub'	 'loam'	 1.5 	 0.3
'Rock outcrop'	 'CBV-L'	 3	 0.09	 0.75	 1000000	 5e-05	 1
	150.0	 1.3	 35	 10.0	 0.3	 0.154	 39.5	 23.0	 3.0	 20.0	 67.24	 0.09273	 0.4337	 0.007051	 1.41	 23.08	 0.143	 0.2631
	200.0	 1.3	 35	 10.0	 0.254	 0.124	 39.5	 23.0	 2.0	 20.0	 72.74	 0.09273	 0.4337	 0.007051	 1.41	 23.08	 0.143	 0.2631
	400.0	 1.3	 33.012	 10.0	 0.254	 0.124	 39.5	 23.0	 2.0	 20.0	 72.74	 0.09273	 0.4337	 0.007051	 1.41	 23.08	 0.143	 0.2631
1 10000.0 3e-05
