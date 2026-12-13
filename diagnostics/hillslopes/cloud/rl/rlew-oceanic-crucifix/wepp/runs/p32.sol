9002
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2025-09-26 10:00:56.387283
# Source Data: Surgo
# 
# Mukey: 3332254
# Major Component: 24909721 (comppct_r = 30.0)
# Texture: loam
# 
# Chkey   hzname  mask hzdepb_r  ksat_r fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 74186477   Oi     X        2.0   350.0        0.0         0.0          0.2     7.0    66.8    10.0    75.0
# 74186479   A              39.0    30.0        0.0         0.0         1.12    10.0    46.0    12.9    3.65
# 74186480   Bw             85.0     7.5        0.0         0.0         1.41    12.0    43.0    12.0    1.38
# 74186478   C             131.0    30.0        0.0         7.0         1.58     8.0    68.0    12.0    0.22
# 74186476   Cr     R      150.0     0.2         -           -        1.5196     7.0    66.8    10.0     7.0
# 
# Restricting Layer:
# ksat threshold: 2.00000
# type: Paralithic bedrock
# ksat: 0.20000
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
# 74186479::wilt_pt estimated from wfifteenbar_r and rock
# 74186479::field_cap estimated from wthirdbar_r and rock
# 74186480::wilt_pt estimated from wfifteenbar_r and rock
# 74186480::field_cap estimated from wthirdbar_r and rock
# 74186478::wilt_pt estimated from wfifteenbar_r and rock
# 74186478::field_cap estimated from wthirdbar_r and rock
# 74186476::using default rock content of 55.5%
# 74186476::wilt_pt estimated from rosetta2
# 74186476::field_cap estimated from rosetta2
# 74186476::bd estimated from sand, vfs, and clay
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
# wepppy.wepp.soils.utils.WeppSoilUtil::9002.0migration
# Build Date: 2025-09-26 10:01:02.068551
# Source File: :/wc1/runs/rl/rlew-oceanic-crucifix/soils/3332254.sol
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
'Vitrandic Haploxerolls-Vitrandic Humixerepts-Humic Vitrixerands families complex, 30 to 70 percent slopes'	 'ASHY-L'	 4	 0.16	 0.75	 1000000	 6e-05	 1
	200.0	 1.12	 30	 10.0	 0.2759	 0.0962	 46.0	 10.0	 3.65	 14.0	 21.0	 0.07141	 0.4467	 0.006018	 1.519	 91.12	 0.1076	 0.2103
	390.0	 1.12	 108.0	 10.0	 0.2759	 0.0962	 46.0	 10.0	 3.65	 14.0	 21.0	 0.07141	 0.4467	 0.006018	 1.519	 91.12	 0.1076	 0.2103
	850.0	 1.41	 27.0	 1.0	 0.2663	 0.094	 43.0	 12.0	 1.38	 10.6	 17.0	 0.06966	 0.3869	 0.007518	 1.471	 26.06	 0.104	 0.2136
	1400.0	 1.58	 108.0	 1.0	 0.1671	 0.0622	 68.0	 8.0	 0.22	 5.4	 22.81	 0.05947	 0.3537	 0.01784	 1.497	 37.33	 0.07773	 0.1833
1 10000.0 0.00072
