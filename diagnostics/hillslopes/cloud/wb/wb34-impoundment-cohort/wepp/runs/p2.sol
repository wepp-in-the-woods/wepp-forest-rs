9002
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2026-01-02 05:21:07.976101
# Source Data: Surgo
# 
# Mukey: 457669
# Major Component: 27410901 (comppct_r = 85.0)
# Texture: loam
# 
# Chkey   hzname  mask hzdepb_r  ksat_r fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 81868340   A              23.0     9.0        1.0        18.0         1.43    24.0    39.0    11.6    1.25
# 81868341   C              46.0     9.0        0.0         5.0         1.46    24.0    39.0    11.6    0.25
# 81868339   Cr     R       71.0    0.21         -           -        1.5196     7.0    66.8    10.0     7.0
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
# 81868340::wilt_pt estimated from wfifteenbar_r and rock
# 81868340::field_cap estimated from wthirdbar_r and rock
# 81868341::wilt_pt estimated from wfifteenbar_r and rock
# 81868341::field_cap estimated from wthirdbar_r and rock
# 81868339::using default rock content of 55.5%
# 81868339::wilt_pt estimated from rosetta2
# 81868339::field_cap estimated from rosetta2
# 81868339::bd estimated from sand, vfs, and clay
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
# Build Date: 2026-01-02 05:21:08.329168
# Source File: :/wc1/runs/ch/chinless-half-hour/soils/457669.sol
# 
# Replacements
# --------------------------
# luse -> shrub
# stext -> loam
# ki -> 1000000
# kr -> 5.00E-05
# shcrit -> 1
# avke -> 35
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
# 
# h0_min_depth = None
# h0_max_om = None
# 
# wepppy.wepp.soils.utils.WeppSoilUtil::modify_initial_sat(initial_sat=0.75)
Any comments:
1 0
0	 'shrub'	 'loam'	 1.5 	 0.3
'Calleguas very channery loam, 30 to 50 percent slopes'	 'CNV-L'	 3	 0.3	 0.75	 1000000	 5e-05	 1
	200.0	 1.43	 35	 10.0	 0.364	 0.186	 39.0	 24.0	 1.25	 19.7	 54.64	 0.09271	 0.4045	 0.007638	 1.383	 12.47	 0.1434	 0.2634
	230.0	 1.43	 32.4	 10.0	 0.364	 0.186	 39.0	 24.0	 1.25	 19.7	 54.64	 0.09271	 0.4045	 0.007638	 1.383	 12.47	 0.1434	 0.2634
	600.0	 1.46	 32.4	 10.0	 0.364	 0.178	 39.0	 24.0	 0.25	 18.5	 52.5	 0.09232	 0.3973	 0.00777	 1.377	 10.91	 0.1431	 0.2626
1 10000.0 0.00076
