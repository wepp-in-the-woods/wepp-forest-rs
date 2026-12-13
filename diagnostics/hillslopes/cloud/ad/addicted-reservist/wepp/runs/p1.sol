7778
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2026-09-11 00:23:06.579457
# Source Data: Surgo
# 
# Mukey: 658498
# Major Component: 14179028 (comppct_r = 40.0)
# Texture: loam
# 
# Chkey   hzname  mask hzdepb_r(cm) ksat_r(um/s) fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 40779455   H1              5.0 28.2287         -         35.0         1.25    22.0    41.1    11.8     0.7
# 40779456   H2             41.0 28.2287         -         33.0          1.5    20.0    65.1     9.5     7.0
# 40779457   H3             89.0  2.8229         -         40.0          1.4    37.5    50.8     8.8     7.0
# 40779458   H4            170.0  2.8229         -         45.0         1.35    42.5    49.8     8.8     7.0
# 
# Restricting Layer:
# ksat threshold (um/s): 2.00000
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
# 40779455::wilt_pt estimated from wfifteenbar_r and rock
# 40779455::field_cap estimated from wthirdbar_r and rock
# 40779456::wilt_pt estimated from rosetta3
# 40779456::field_cap estimated from rosetta3
# 40779457::wilt_pt estimated from rosetta3
# 40779457::field_cap estimated from rosetta3
# 40779458::wilt_pt estimated from rosetta3
# 40779458::field_cap estimated from rosetta3
# albedo estimated from om_r (0.7%)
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
# wepppy.wepp.soils.utils.WeppSoilUtil::7778disturbed_migration
# Build Date: 2026-09-11 00:23:08.932551
# Source File: :/wc1/runs/ad/addicted-reservist/soils/658498.sol
# 
# Replacements
# --------------------------
# luse -> forest low sev fire
# stext -> loam
# ki -> 1000000
# kr -> 8.00E-05
# shcrit -> 1
# avke -> 20
# bd ->
# pmet_kcb -> 0.95
# pmet_rawp -> 0.8
# rdmax -> 0.3
# xmxlai -> 4
# keffflag -> 1
# lkeff -> 10
# plant.data.decfct -> 1
# plant.data.dropfc -> 1
# 
# h0_min_depth = None
# h0_max_om = None
# 
# wepppy.wepp.soils.utils.WeppSoilUtil::modify_initial_sat(initial_sat=0.75)
Any comments:
1 0
'Rock outcrop-Mollic Cryoboralfs-Eutric Glossoboralfs (s420)'	 'CBV-L'	 5	 0.4535	 0.75	 1000000	 8e-05	 1
	50.0	 1.25	 20	 10.0	 0.34	 0.148	 41.1	 22.0	 0.7	 13.0	 56.12
	200.0	 1.5	 20	 10.0	 0.2398	 0.1192	 65.1	 20.0	 7.0	 11.3	 46.4
	410.0	 1.5	 101.6233	 10.0	 0.2398	 0.1192	 65.1	 20.0	 7.0	 11.3	 46.4
	890.0	 1.4	 10.1624	 1.0	 0.3123	 0.1811	 50.8	 37.5	 7.0	 20.0	 55.0
	1800.0	 1.35	 10.1624	 1.0	 0.3299	 0.1953	 49.8	 42.5	 7.0	 22.4	 64.25
1 10000.0 0.01
