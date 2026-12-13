7778
# 
# WEPPcloud (c) University of Idaho
# 
# Build Date: 2026-11-20 12:12:51.431940
# Source Data: ESDAC ESDB, EU Soil Hydro Grids v1.0
# 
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
# ESDAC project subsoil defaults: {"bulk_density": 1.4, "clay": 25.0, "gravel": 5.0, "organic_carbon": 0.5, "sand": 40.0, "silt": 35.0}
# Source warning: source.stu.subsoil_defaults_applied field=subsoil
# ESDAC ESDB Soil Parameters
# 
# Attribute           PX    Abbr  Long Desc.
# ------------------------------------------------------------------------------------------------------------------------
# fao90lev1           8     LP    Leptosol
# usedom              5     5     Forest, coppice
# textdepchg          5     5     No textural change between 20 and 120 cm depth
# il                  1     1     No impermeable layer within 150 cm
# cectop              2     L     Low ( < 15 cmol(+)/kg)
# cecsub              2     L     Low ( < 15 cmol(+)/kg)
# dgh                 2     V     Very deep ( > 120 cm)
# dimp                1     D     Deep ( > 80 cm)
# dr                  4     S     Shallow ( < 40 cm)
# 
# ESDAC STU Soil Parameters
# 
# Attribute        Top       Sub
# ------------------------------------------------------------------------------------------------------------------------
# CLAY            24.0      25.0
# SAND            42.0      40.0
# SILT            34.0      35.0
# OC               1.6       0.5
# BD               1.4       1.4
# GRAVEL          21.0       5.0
# 
# Rosetta Soil Parameter Estimates Based on ESDAC
# 
# Attribute        Top       Sub
# ------------------------------------------------------------------------------------------------------------------------
# theta_r          0.1       0.1
# theta_s          0.4       0.4
# alpha            0.0       0.0
# npar             1.4       1.4
# ks              16.6      14.2
# wp               0.1       0.1
# fc               0.3       0.3
# + ks, wp, and fc used for WEPP soil parameters
# 
# Land IS Forest
# salb = 0.06
# ini_sat = 0.5
# 
# EU Soil Hydro Grids
# 
# Code	Depth	ksat
# ------------------------------------------------------------------------------------------------------------------------
# sl1  	0  	0.254166687
# sl2  	5  	0.254166687
# sl3  	15  	22.037501762999998
# sl4  	30  	27.595835541
# sl5  	60  	1.950000156
# sl6  	100  	14.200001136
# sl7  	200  	14.200001136
# 
# res_lyr_ksat_threshold = 2.0
# res_lyr_i = 4
# ksat_last = 14.200001136
# 
# 
# wepppy.wepp.soils.utils.WeppSoilUtil::7778disturbed_migration
# Build Date: 2026-11-20 12:13:07.227220
# Source File: :/wc1/runs/on/ontological-swing/soils/LP_5_5_1_L_L_V_D_S_24,34,42,1-1600f25baefd6a0299ae860aef68efa317ab80746fd2c8d1411317b607c5b132.sol
# 
# Replacements
# --------------------------
# luse -> forest
# stext -> loam
# ki -> 400000
# kr -> 3.00E-05
# shcrit -> 1
# avke -> 50
# bd ->
# pmet_kcb -> 0.95
# pmet_rawp -> 0.8
# rdmax -> 2
# xmxlai -> 14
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
'Leptosol'	 'loam'	 3	 0.06	 0.75	 400000	 3e-05	 1
	200.0	 1.38	 50	 1.0	 0.2657	 0.144	 42.0	 24.0	 1.61	 10.0	 21.0
	1200.0	 1.38	 16.6455	 1.0	 0.2657	 0.144	 42.0	 24.0	 1.61	 10.0	 21.0
	1500.0	 1.4	 14.244	 1.0	 0.2683	 0.1468	 40.0	 25.0	 0.5	 10.0	 5.0
1 10000.0 0.915
