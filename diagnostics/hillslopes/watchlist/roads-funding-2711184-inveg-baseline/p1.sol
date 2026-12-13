9002
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2026-03-17 19:13:41.809131
# Source Data: Surgo
# 
# Mukey: 2711184
# Major Component: 27422944 (comppct_r = 45.0)
# Texture: loam
# 
# Chkey   hzname  mask hzdepb_r  ksat_r fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 81898229   Oi     X        3.0   373.0        0.0         0.0          0.2    15.0    35.0     5.0    75.0
# 81898230   A1             18.0     9.0        0.0         0.0         0.78    15.0    42.2    34.0    11.0
# 81898231   A2             36.0     9.0        0.0         0.0         0.78    18.0    38.2    29.5     9.0
# 81898232   Bw1            61.0     9.0        0.0         0.0          0.8    22.0    36.5    28.1     7.0
# 81898233   Bw2           109.0     9.0        0.0         0.0          0.8    24.0    32.6    24.2     2.0
# 81898234   BC            127.0     9.0        0.0         0.0          0.8    22.0    36.5    28.1     0.5
# 81898235   Cr            152.016.631501366310218         -           -        1.5196     7.0    66.8    10.0     7.0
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
# 81898230::wilt_pt estimated from wfifteenbar_r and rock
# 81898230::field_cap estimated from wthirdbar_r and rock
# 81898231::wilt_pt estimated from wfifteenbar_r and rock
# 81898231::field_cap estimated from wthirdbar_r and rock
# 81898232::wilt_pt estimated from wfifteenbar_r and rock
# 81898232::field_cap estimated from wthirdbar_r and rock
# 81898233::wilt_pt estimated from wfifteenbar_r and rock
# 81898233::field_cap estimated from wthirdbar_r and rock
# 81898234::wilt_pt estimated from wfifteenbar_r and rock
# 81898234::field_cap estimated from wthirdbar_r and rock
# 81898235::using default rock content of 55.5%
# 81898235::ksat_r estimated from rosetta2
# 81898235::wilt_pt estimated from rosetta2
# 81898235::field_cap estimated from rosetta2
# 81898235::bd estimated from sand, vfs, and clay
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
# wepppy.wepp.soils.utils.WeppSoilUtil::9002migration
# Build Date: 2026-10-30 17:47:28.765858
# Source File: :/wc1/runs/cl/clogging-starch/soils/2711184.sol
# 
# Replacements
# --------------------------
# luse -> bare
# stext -> loam
# ki -> 1000000
# kr -> 6.00E-05
# shcrit -> 1
# avke -> 10
# bd ->
# ksflag -> 0
# ksatadj -> 1
# ksatfac -> 100
# ksatrec -> 0.3
# pmet_kcb -> 0.95
# pmet_rawp -> 0.8
# rdmax -> 0.2
# xmxlai -> 9
# keffflag -> 1
# lkeff -> 0.1
# plant.data.decfct -> 1
# plant.data.dropfc -> 1
# 
# h0_min_depth = None
# h0_max_om = None
# 
# wepppy.wepp.soils.utils.WeppSoilUtil::modify_initial_sat(initial_sat=0.75)
Any comments:
3 0
0	 'bare'	 'loam'	 100 	 0.3
'Murtip-Caterl-Laderly complex, 5 to 30 percent slopes'	 'MEDL-L'	 7	 0.16	 0.75	 500000	 7.5e-05	 10
	180.0	 0.78	 8.1	 10.0	 0.3141	 0.1424	 42.2	 15.0	 11.0	 50.0	 15.0	 0.09011	 0.5511	 0.004553	 1.485	 275.5	 0.1494	 0.2508
	200.0	 0.78	 8.1	 10.0	 0.2863	 0.1253	 38.2	 18.0	 9.0	 50.0	 5.0	 0.09546	 0.5598	 0.004393	 1.475	 259.5	 0.1591	 0.2615
	360.0	 0.78	 32.4	 10.0	 0.2863	 0.1253	 38.2	 18.0	 9.0	 50.0	 5.0	 0.09546	 0.5598	 0.004393	 1.475	 259.5	 0.1591	 0.2615
	610.0	 0.8	 32.4	 1.0	 0.2863	 0.1263	 36.5	 22.0	 7.0	 40.0	 5.0	 0.1016	 0.5651	 0.004767	 1.447	 220.6	 0.1702	 0.2785
	1090.0	 0.8	 32.4	 1.0	 0.2788	 0.1024	 32.6	 24.0	 2.0	 40.0	 15.0	 0.1049	 0.5714	 0.004557	 1.445	 216.8	 0.176	 0.2839
	1270.0	 0.8	 32.4	 1.0	 0.2929	 0.0943	 36.5	 22.0	 0.5	 25.0	 30.0	 0.1016	 0.5651	 0.004767	 1.447	 220.6	 0.1702	 0.2785
	1600.0	 1.52	 59.8734	 1.0	 0.188	 0.09	 66.8	 7.0	 7.0	 11.3	 55.5	 0.05875	 0.3645	 0.01673	 1.516	 46.72	 0.07638	 0.181
1 10000.0 0.01
1	 'bare'	 'loam'	 100 	 0.3
'Murtip-Caterl-Laderly complex, 5 to 30 percent slopes'	 'MEDL-L'	 7	 0.16	 0.75	 1000000	 6e-05	 1
	180.0	 0.78	 10	 10.0	 0.3141	 0.1424	 42.2	 15.0	 11.0	 50.0	 15.0	 0.09011	 0.5511	 0.004553	 1.485	 275.5	 0.1494	 0.2508
	200.0	 0.78	 10	 10.0	 0.2863	 0.1253	 38.2	 18.0	 9.0	 50.0	 5.0	 0.09546	 0.5598	 0.004393	 1.475	 259.5	 0.1591	 0.2615
	360.0	 0.78	 32.4	 10.0	 0.2863	 0.1253	 38.2	 18.0	 9.0	 50.0	 5.0	 0.09546	 0.5598	 0.004393	 1.475	 259.5	 0.1591	 0.2615
	610.0	 0.8	 32.4	 1.0	 0.2863	 0.1263	 36.5	 22.0	 7.0	 40.0	 5.0	 0.1016	 0.5651	 0.004767	 1.447	 220.6	 0.1702	 0.2785
	1090.0	 0.8	 32.4	 1.0	 0.2788	 0.1024	 32.6	 24.0	 2.0	 40.0	 15.0	 0.1049	 0.5714	 0.004557	 1.445	 216.8	 0.176	 0.2839
	1270.0	 0.8	 32.4	 1.0	 0.2929	 0.0943	 36.5	 22.0	 0.5	 25.0	 30.0	 0.1016	 0.5651	 0.004767	 1.447	 220.6	 0.1702	 0.2785
	1600.0	 1.52	 59.8734	 1.0	 0.188	 0.09	 66.8	 7.0	 7.0	 11.3	 55.5	 0.05875	 0.3645	 0.01673	 1.516	 46.72	 0.07638	 0.181
1 10000.0 0.01
0	 'forest'	 'loam'	 1.5 	 0.3
'Murtip-Caterl-Laderly complex, 5 to 30 percent slopes'	 'MEDL-L'	 7	 0.16	 0.75	 400000	 3e-05	 1
	180.0	 0.78	 50	 10.0	 0.3141	 0.1424	 42.2	 15.0	 11.0	 50.0	 15.0	 0.09011	 0.5511	 0.004553	 1.485	 275.5	 0.1494	 0.2508
	200.0	 0.78	 50	 10.0	 0.2863	 0.1253	 38.2	 18.0	 9.0	 50.0	 5.0	 0.09546	 0.5598	 0.004393	 1.475	 259.5	 0.1591	 0.2615
	360.0	 0.78	 32.4	 10.0	 0.2863	 0.1253	 38.2	 18.0	 9.0	 50.0	 5.0	 0.09546	 0.5598	 0.004393	 1.475	 259.5	 0.1591	 0.2615
	610.0	 0.8	 32.4	 1.0	 0.2863	 0.1263	 36.5	 22.0	 7.0	 40.0	 5.0	 0.1016	 0.5651	 0.004767	 1.447	 220.6	 0.1702	 0.2785
	1090.0	 0.8	 32.4	 1.0	 0.2788	 0.1024	 32.6	 24.0	 2.0	 40.0	 15.0	 0.1049	 0.5714	 0.004557	 1.445	 216.8	 0.176	 0.2839
	1270.0	 0.8	 32.4	 1.0	 0.2929	 0.0943	 36.5	 22.0	 0.5	 25.0	 30.0	 0.1016	 0.5651	 0.004767	 1.447	 220.6	 0.1702	 0.2785
	1600.0	 1.52	 59.8734	 1.0	 0.188	 0.09	 66.8	 7.0	 7.0	 11.3	 55.5	 0.05875	 0.3645	 0.01673	 1.516	 46.72	 0.07638	 0.181
1 10000.0 0.01
