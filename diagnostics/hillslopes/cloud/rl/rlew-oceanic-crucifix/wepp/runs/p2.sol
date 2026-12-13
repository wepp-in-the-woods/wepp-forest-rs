9002
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2025-09-26 10:00:56.187269
# Source Data: Surgo
# 
# Mukey: 2686250
# Major Component: 22461351 (comppct_r = 55.0)
# Texture: loam
# 
# Chkey   hzname  mask hzdepb_r  ksat_r fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 66401319   Oe     X       10.0   373.0        0.0         0.0          0.2    15.0    35.0     5.0    75.0
# 66401320   Bw             79.0    28.0        0.0         0.0         1.15    12.5    45.7    12.9     3.0
# 66401321   2C            114.0    28.0        0.0         0.0         1.45     7.5    68.2     7.8    0.25
# 66401322   2Cr           139.016.631501366310207         -           -        1.5196     7.0    66.8    10.0     7.0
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
# 66401320::wilt_pt estimated from wfifteenbar_r and rock
# 66401320::field_cap estimated from wthirdbar_r and rock
# 66401321::wilt_pt estimated from wfifteenbar_r and rock
# 66401321::field_cap estimated from wthirdbar_r and rock
# 66401322::using default rock content of 55.5%
# 66401322::ksat_r estimated from rosetta2
# 66401322::wilt_pt estimated from rosetta2
# 66401322::field_cap estimated from rosetta2
# 66401322::bd estimated from sand, vfs, and clay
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
# Build Date: 2025-09-26 10:01:01.848670
# Source File: :/wc1/runs/rl/rlew-oceanic-crucifix/soils/2686250.sol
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
'Jughandle-Suttler association'	 'ASHY-L'	 4	 0.23	 0.75	 1000000	 6e-05	 1
	200.0	 1.15	 30	 1.0	 0.2747	 0.1	 45.7	 12.5	 3.0	 17.5	 17.0	 0.07558	 0.4457	 0.006342	 1.495	 70.9	 0.1144	 0.2217
	790.0	 1.15	 100.8	 1.0	 0.2747	 0.1	 45.7	 12.5	 3.0	 17.5	 17.0	 0.07558	 0.4457	 0.006342	 1.495	 70.9	 0.1144	 0.2217
	1140.0	 1.45	 100.8	 1.0	 0.157	 0.0558	 68.2	 7.5	 0.25	 7.5	 14.0	 0.06081	 0.3817	 0.01638	 1.534	 61.28	 0.07779	 0.1822
	1400.0	 1.52	 59.8734	 1.0	 0.188	 0.09	 66.8	 7.0	 7.0	 11.3	 55.5	 0.05875	 0.3645	 0.01673	 1.516	 46.72	 0.07638	 0.181
1 10000.0 0.01
