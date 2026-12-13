9002
# 
# WEPPcloud v.0.1.0 (c) University of Idaho
# 
# Build Date: 2025-12-17 21:42:18.722532
# Source Data: Surgo
# 
# Mukey: 1652063
# Major Component: 26336601 (comppct_r = 45.0)
# Texture: sand loam
# 
# Chkey   hzname  mask hzdepb_r  ksat_r fraggt10_r frag3to10_r dbthirdbar_r    clay    sand     vfs      om
# ------------------------------------------------------------------------------------------------------------
# 78544264   A1              5.0   175.0       13.0        13.0          0.9    13.9    60.3    14.8    4.39
# 78544265   A2             15.0   150.0       12.0        23.0         0.95    12.3    64.3    10.3    4.13
# 78544262   Bw             30.0   125.0       19.0        28.0          1.2    15.0    59.7    15.6    2.63
# 78544263   R      R       55.0  0.0005         -           -        1.5196     7.0    66.8    10.0     7.0
# 
# Restricting Layer:
# ksat threshold: 2.00000
# type: Lithic bedrock
# ksat: 0.00050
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
# 78544264::wilt_pt estimated from wfifteenbar_r and rock
# 78544264::field_cap estimated from wthirdbar_r and rock
# 78544265::wilt_pt estimated from wfifteenbar_r and rock
# 78544265::field_cap estimated from wthirdbar_r and rock
# 78544262::wilt_pt estimated from wfifteenbar_r and rock
# 78544262::field_cap estimated from wthirdbar_r and rock
# 78544263::using default rock content of 55.5%
# 78544263::wilt_pt estimated from rosetta2
# 78544263::field_cap estimated from rosetta2
# 78544263::bd estimated from sand, vfs, and clay
# res_lyr_i 3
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
# Build Date: 2025-12-17 21:42:27.549049
# Source File: :/wc1/runs/rl/rlew-gummed-message/soils/1652063.sol
# 
# Replacements
# --------------------------
# luse -> shrub
# stext -> sand loam
# ki -> 400000
# kr -> 0.0001
# shcrit -> 2
# avke -> 40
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
0	 'shrub'	 'sand loam'	 1.5 	 0.3
'Ellispeak-Rock outcrop complex, 30 to 50 percent slopes'	 'ST-FSL'	 4	 0.3	 0.75	 400000	 0.0001	 2
	50.0	 0.9	 40	 10.0	 0.274	 0.134	 60.3	 13.9	 4.39	 22.6	 53.38	 0.08525	 0.5235	 0.008905	 1.443	 198.9	 0.1354	 0.2555
	150.0	 0.95	 40	 10.0	 0.22	 0.104	 64.3	 12.3	 4.13	 20.6	 64.9	 0.08105	 0.5094	 0.01025	 1.457	 192.8	 0.1238	 0.2437
	200.0	 1.2	 40	 10.0	 0.078	 0.042	 59.7	 15.0	 2.63	 21.0	 90.46	 0.07993	 0.4506	 0.01089	 1.451	 73.45	 0.1173	 0.2364
	400.0	 1.2	 450.0	 10.0	 0.078	 0.042	 59.7	 15.0	 2.63	 21.0	 90.46	 0.07993	 0.4506	 0.01089	 1.451	 73.45	 0.1173	 0.2364
1 10000.0 0.0
