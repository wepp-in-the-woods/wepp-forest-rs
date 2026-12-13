9002
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2026-01-13 06:32:03.529776
# Source Data: Surgo
# 
# Mukey: 661946
# Major Component: 14196282 (comppct_r = 21.0)
# Texture: sand loam
# 
# Chkey   hzname  mask hzdepb_r  ksat_r fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 40834250   H1              8.0    28.0        0.0         3.0          1.7     6.0    64.7     8.3     3.5
# 40834251   H2             69.0    28.0        0.0         3.0         1.75     6.0    64.7     8.3    0.25
# 40834252   H3            152.0    92.0        0.0        13.0         1.75     6.0    83.2     7.3    0.25
# 40834253   H4            163.016.631501366310225         -           -        1.5196     7.0    66.8    10.0     7.0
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
# 40834250::wilt_pt estimated from wfifteenbar_r and rock
# 40834250::field_cap estimated from wthirdbar_r and rock
# 40834251::wilt_pt estimated from wfifteenbar_r and rock
# 40834251::field_cap estimated from wthirdbar_r and rock
# 40834252::wilt_pt estimated from wfifteenbar_r and rock
# 40834252::field_cap estimated from wthirdbar_r and rock
# 40834253::using default rock content of 55.5%
# 40834253::ksat_r estimated from rosetta2
# 40834253::wilt_pt estimated from rosetta2
# 40834253::field_cap estimated from rosetta2
# 40834253::bd estimated from sand, vfs, and clay
# albedo estimated from om_r (3.5%)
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
# Build Date: 2026-01-13 06:32:04.547339
# Source File: :/wc1/runs/br/brocaded-confection/soils/661946.sol
# 
# Replacements
# --------------------------
# luse -> tall grass
# stext -> sand loam
# ki -> 400000
# kr -> 0.0001
# shcrit -> 2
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
0	 'tall grass'	 'sand loam'	 1.5 	 0.3
'Koppes-Josie-Hanks-Graylock (s2089)'	 'GR-COSL'	 5	 0.148	 0.75	 400000	 0.0001	 2
	80.0	 1.7	 30	 10.0	 0.2276	 0.1191	 64.7	 6.0	 3.5	 11.3	 34.52	 0.0548	 0.3227	 0.01824	 1.443	 22.22	 0.07708	 0.1831
	200.0	 1.75	 30	 1.0	 0.1665	 0.0587	 64.7	 6.0	 0.25	 5.0	 36.95	 0.05434	 0.3119	 0.01885	 1.418	 17.76	 0.07861	 0.1846
	690.0	 1.75	 100.8	 1.0	 0.1665	 0.0587	 64.7	 6.0	 0.25	 5.0	 36.95	 0.05434	 0.3119	 0.01885	 1.418	 17.76	 0.07861	 0.1846
	1520.0	 1.75	 331.2	 1.0	 0.1703	 0.0613	 83.2	 6.0	 0.25	 5.0	 41.27	 0.05337	 0.3166	 0.02714	 1.718	 62.11	 0.05688	 0.1302
	1800.0	 1.52	 59.8734	 1.0	 0.188	 0.09	 66.8	 7.0	 7.0	 11.3	 55.5	 0.05875	 0.3645	 0.01673	 1.516	 46.72	 0.07638	 0.181
1 10000.0 0.01
