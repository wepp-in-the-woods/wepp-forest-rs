"""Create one scratch WBT basin on the Cedar archive grid, then two Peridot products."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np
import rasterio as rio
from rasterio.warp import transform

base, archive, wbt, peridot = (Path(os.environ[k]).resolve() for k in ('X','C','BOX','BIN'))
work = base / 'base/dem/wbt'
work.mkdir(parents=True,exist_ok=True)
shutil.copyfile(archive/'dem/dem.tif',work/'dem.tif')


def tool(name, **opts):
    print(name,flush=True)
    subprocess.run([wbt,'-r='+name,'--wd='+str(work)+'/'] +
                   [f'--{k}={v}' for k,v in opts.items()], cwd=work,check=True)


def raster(file):
    with rio.open(work/file) as src:
        return src.read(1)


tool('FillDepressions',dem='dem.tif',output='relief.tif',fix_flats='true')
tool('D8Pointer',dem='relief.tif',output='flovec.tif')
tool('D8FlowAccumulation',input='flovec.tif',pntr='true',out_type='cells',output='acc.tif')
tool('IterativeFirstOrderLinkPrune',d8_pntr='flovec.tif',upstream_area='acc.tif',output='netful.tif',
     csa=3,mscl=30,max_junctions=3)
tool('StreamJunctionIdentifier',d8_pntr='flovec.tif',streams='netful.tif',output='chnjnt.tif')
xy=json.loads((archive/'watershed.nodb').read_text())['py/state']['_outlet']['actual_loc']['py/tuple']
with rio.open(work/'dem.tif') as src:
    x,y=transform('EPSG:4326',src.crs,[xy[0]],[xy[1]])
    row,col=src.index(x[0],y[0])
    rows,cols=np.nonzero(raster('netful.tif')==1)
    i=np.argmin((rows-row)**2+(cols-col)**2)
    r,c=int(rows[i]),int(cols[i])
    print('outlet',row,col,r,c,raster('acc.tif')[r,c],flush=True)
    coord=src.xy(r,c)
    out=dict(type='FeatureCollection',features=[dict(type='Feature',geometry=dict(type='Point',coordinates=coord),properties=dict(id=1))])
    (work/'outlet.geojson').write_text(json.dumps(out))
tool('Watershed',d8_pntr='flovec.tif',pour_pts='outlet.geojson',output='bound.tif')
tool('ClipRasterToRaster',input='netful.tif',mask='bound.tif',output='netw0.tif')
tool('StrahlerStreamOrder',d8_pntr='flovec.tif',streams='netw0.tif',output='strahler.tif')
tool('HillslopesTopaz',dem='relief.tif',d8_pntr='flovec.tif',streams='netw0.tif',pour_pts='outlet.geojson',
     watershed='bound.tif',chnjnt='chnjnt.tif',order='strahler.tif',subwta='subwta.tif',netw='netw.tsv')
tool('FvSlope',dem='relief.tif',d8_pntr='flovec.tif',units='ratio',output='fvslop.tif')
tool('Aspect',dem='dem.tif',output='taspec.tif')
tool('DownslopeDistanceToStream',dem='relief.tif',streams='netw0.tif',output='discha.tif')
for label,profile in [('network_profile','wbt_distance_bands_v1'),('g2','wbt_distance_bands_v1'),('rect','wbt_rectangular_mofe_v1')]:
    folder=base/label
    (folder/'dem').mkdir(parents=True,exist_ok=True)
    if not (folder/'dem/wbt').exists():
        (folder/'dem/wbt').symlink_to(work,target_is_directory=True)
    subprocess.run([peridot,folder,'--mofe-profile',profile,'--mofe-max-ofes','5',
                    '--mofe-target-length','60','--skip-flowpaths','--ncpu','4']+(['--bieger2015-widths'] if label=='network_profile' else []),cwd=folder,check=True)
