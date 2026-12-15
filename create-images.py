#!/usr/bin/env python3.7

def generateMeasureOverlayImage(subjectID,hemi,surf,measure_file,colormap,min_percentile,max_percentile,threshold,outdir,savename):

	import os,sys
	# import vtk
	os.environ['ETS_TOOLKIT'] = 'qt4'
	os.environ['QT_API'] = 'pyqt5'
	import pyvista
	from pyvista.utilities import xvfb
	pyvista.OFF_SCREEN=True
	xvfb.start_xvfb()
	from mne.viz import set_3d_backend
	set_3d_backend('pyvista')
	import mne
	import nibabel as nib
	import numpy as np
	from matplotlib.colors import LinearSegmentedColormap
	import matplotlib.pyplot as plt

	os.environ['SUBJECTS_DIR'] = './'
	os.environ['XDG_RUNTIME_DIR'] = './'
	os.environ['QT_AUTO_SCREEN_SCALE_FACTOR']='0'

	# set up videen_style from connectome workbench (positive range)
	if colormap == 'videen_style':
		colormap = ['#000000','#660033', '#33334c','#4c4c7f', '#7f7fcc', '#00ff00', '#10b010','#ffff00', '#ff9900', '#ff6900', '#ff0000']
		colormap = LinearSegmentedColormap.from_list('modified_videen',colormap,N=100)

	# generate brain image of surface
	for figviews in ['lat','med']:
		brain = mne.viz.Brain(subjectID,hemi,surf,offscreen=True,show=False,views=figviews,size=(2400,1600))

		# load measure file gifti
		measure_file_data = nib.load(os.path.join('./cortexmap/func/'+measure_file))
		measure_file_data = measure_file_data.darrays[0].data

		# compute min, median, and max percentiles
		min_percentile_value = np.float(np.percentile(measure_file_data[measure_file_data > threshold],min_percentile))
		max_percentile_value = np.float(np.percentile(measure_file_data[measure_file_data > threshold],max_percentile))
		median_percentile_value = np.float(np.mean([min_percentile_value,max_percentile_value]))

		# add measure file overlay. super hacky, but this was the only way i could get the colorbar to update properly
		# ,clim=dict(kind='kind',lims=([min_percentile_value,median_percentile_value,max_percentile_value])),colorbar_kwargs=dict(label_font_size=8)
		brain.add_data(measure_file_data,colormap=colormap,fmin=min_percentile_value,fmax=max_percentile_value,fmid=median_percentile_value,colorbar=False,clim=dict(kind='kind',lims=([min_percentile_value,median_percentile_value,max_percentile_value])))
		brain.update_lut()
		brain.add_data(measure_file_data,colormap=colormap,fmin=min_percentile_value,fmax=max_percentile_value,fmid=median_percentile_value,clim=dict(kind='kind',lims=([min_percentile_value,median_percentile_value,max_percentile_value])),colorbar_kwargs=dict(label_font_size=8))

		# save image
		# brain.save_image(outdir+'/'+savename+'_'+hemi+'_'+measure_file+'_'+figviews+'.png')
		brain.save_image(outdir+'/'+savename+'_'+hemi+'_'+measure_file+'_'+figviews+'.jpg')


		# close image
		brain.close()

def write_images_json(outdir):

	# list every image in outdir in images.json, as the generic/images datatype requires:
	# {"images": [{"filename": "images/<file>", "name": ..., "desc": ...}]}
	import os,re,json

	hemis = {'lh': 'left hemisphere', 'rh': 'right hemisphere'}
	views = {'lat': 'lateral view', 'med': 'medial view'}
	images = []
	for f in sorted(os.listdir(outdir)):
		name, ext = os.path.splitext(f)
		if ext.lower() not in ['.jpg','.jpeg','.png','.gif','.svg']:
			continue
		desc = ''
		# files are saved as cortexmap_<hemi>_<measure file>_<view>.jpg
		m = re.match(r'^cortexmap_(lh|rh)_(.+)_(lat|med)$', name)
		if m:
			measure = re.sub(r'^(lh|rh)\.', '', m.group(2))
			measure = re.sub(r'(\.func)?\.gii$', '', measure)
			desc = '%s, %s, %s' %(measure,hemis[m.group(1)],views[m.group(3)])
		images.append({'filename': outdir+'/'+f, 'name': name, 'desc': desc})

	with open('images.json','w') as images_f:
		json.dump({'images': images},images_f,indent=4)

def main():

	import os,sys
	import glob
	import json
	import numpy as np
	import matplotlib
	matplotlib.use('Agg')
	import os
	import json
	import numpy as np
	import nibabel as nib

		# grab config
	with open('config.json','r') as config_f:
		config = json.load(config_f)

	# set up paths and variables
	freesurfer='./output'
	cortexmap='./cortexmap'
	colormap = config['colormap']
	min_percentile = config['min_percentile']
	max_percentile = config['max_percentile']
	threshold = np.float(config['threshold'])
	measureFiles = np.unique([ f for f in os.listdir('./'+cortexmap+'/func') if f.split('h.')[1] != 'goodvertex.func.gii' ])
	surface = config['surface']

	#### set up other inputs ####
	# set outdir
	outdir = 'images'
	
	# generate output directory if not already there
	if os.path.isdir(outdir):
		print("directory exits")
	else:
		print("making output directory")
		os.mkdir(outdir)

	for i in measureFiles:
		h = i.split('.')[0]
		if surface == 'midthickness':
			generateMeasureOverlayImage(freesurfer,h,'midthickness.very_inflated',i,colormap,min_percentile,max_percentile,threshold,outdir,'cortexmap')
		else:
			generateMeasureOverlayImage(freesurfer,h,surface,i,colormap,min_percentile,max_percentile,threshold,outdir,'cortexmap')

	# index the images for the generic/images output datatype
	write_images_json(outdir)

if __name__ == '__main__':
	main()
