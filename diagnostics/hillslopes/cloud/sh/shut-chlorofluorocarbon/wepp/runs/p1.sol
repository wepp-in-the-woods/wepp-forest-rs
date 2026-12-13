9002
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2026-02-08 06:41:15.040803
# Source Data: Surgo
# 
# Mukey: 766490
# Major Component: 26663439 (comppct_r = 50.0)
# Texture: silt loam
# 
# Chkey   hzname  mask hzdepb_r  ksat_r fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 79607991   Oe     X       10.0   300.0        0.0         0.0          0.5    15.0    35.0     5.0    85.0
# 79607992   A1             41.0    9.17        0.0         0.0         1.03    20.0    25.0     8.0     2.5
# 79607993   A2             61.0    9.17        0.0         0.0         1.03    24.0    25.0     8.0     2.5
# 79607988   A3             76.0    9.17        0.0         0.0         1.09    25.0    25.0    10.0     2.5
# 79607989   2Cg           101.0   28.22        0.0         0.0          1.1    15.0    60.0     9.9     2.0
# 79607990   2Agb          162.0    9.17        0.0        10.0         1.09    20.0    25.0     8.0     2.5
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
# 79607992::wilt_pt estimated from wfifteenbar_r and rock
# 79607992::field_cap estimated from wthirdbar_r and rock
# 79607993::wilt_pt estimated from wfifteenbar_r and rock
# 79607993::field_cap estimated from wthirdbar_r and rock
# 79607988::wilt_pt estimated from wfifteenbar_r and rock
# 79607988::field_cap estimated from wthirdbar_r and rock
# 79607989::wilt_pt estimated from wfifteenbar_r and rock
# 79607989::field_cap estimated from wthirdbar_r and rock
# 79607990::wilt_pt estimated from wfifteenbar_r and rock
# 79607990::field_cap estimated from wthirdbar_r and rock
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
# Build Date: 2026-02-08 06:41:21.596766
# Source File: :/wc1/runs/sh/shut-chlorofluorocarbon/soils/766490.sol
# 
# Replacements
# --------------------------
# luse -> forest low sev fire
# stext -> silt loam
# ki -> 1000000
# kr -> 0.0001
# shcrit -> 1.5
# avke -> 13
# ksflag -> 0
# ksatadj -> 0
# ksatfac -> 1.3
# ksatrec -> 0.3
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
0	 'forest low sev fire'	 'silt loam'	 1.3 	 0.3
'Cryaquolls-Gateview family complex, 0 to 15 percent slopes'	 'SIL'	 6	 0.16	 0.75	 1000000	 0.0001	 1.5
	200.0	 1.03	 13	 10.0	 0.263	 0.106	 25.0	 20.0	 2.5	 17.7	 0.0	 0.09219	 0.4977	 0.003724	 1.507	 85.45	 0.1449	 0.2463
	410.0	 1.03	 33.012	 10.0	 0.263	 0.106	 25.0	 20.0	 2.5	 17.7	 0.0	 0.09219	 0.4977	 0.003724	 1.507	 85.45	 0.1449	 0.2463
	610.0	 1.03	 33.012	 1.0	 0.277	 0.122	 25.0	 24.0	 2.5	 20.4	 0.0	 0.09873	 0.5073	 0.004122	 1.472	 77.21	 0.1571	 0.2646
	760.0	 1.09	 33.012	 1.0	 0.286	 0.134	 25.0	 25.0	 2.5	 21.1	 0.0	 0.09918	 0.4933	 0.004375	 1.46	 56.25	 0.1567	 0.2674
	1010.0	 1.1	 101.592	 1.0	 0.2	 0.0966	 60.0	 15.0	 2.0	 13.7	 11.0	 0.0822	 0.4752	 0.01025	 1.449	 103.6	 0.1231	 0.2429
	1800.0	 1.09	 33.012	 1.0	 0.3056	 0.1275	 25.0	 20.0	 2.5	 17.7	 20.8	 0.09093	 0.4818	 0.003867	 1.503	 64.51	 0.1416	 0.2449
1 10000.0 0.01
