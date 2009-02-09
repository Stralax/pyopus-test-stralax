from cirsimlib.wxmplplot import *
from numpy import arange, sin, cos, exp, pi, e

# Set it up

if __name__ == '__main__':
	init()

	closeAllFigures()

	# Plot data
	x = arange(0.0, 2*pi, 0.2)
	y1 = sin(x)
	y2 = cos(x)
	y3 = exp(x/pi)

	# figure() #  default size (8x6in, 80dpi - matplotlibrc)
	f1=figure(None, windowTitle="Window title", figpx=(800,600), dpi=100)	# 800x600 pixels, 100dpi (gives 8x6in)
	repaintFigure(False)
	ax1=axes()
	plot(x, y1, '-o', label='sin(x)', color=(1,0,0))
	hold(True)
	plot(x, y2, 'rx', label='cos(x)')
	plot(x, y3, '--k|', label='exp(x/pi)')
	legend()
	xlabel('x-axis')
	ylabel('y-axis')
	title('Figure 1')
	tag0=getFigure()
	grid(True)
	figureTitle("Title")
	hold(False)
	repaintFigure(True)

	x = arange(0.0, 2*pi, 0.01)
	y1 = sin(x)
	y2 = cos(x)
	y3 = exp(x/pi)
	
	f2=figure('myfig', 'Some figure with subplots', figsize=(6,8))	# 6x8in, matplotlibrc default 80dpi
	# f2=None
	if f2 is None:
		print "Figure 'myfig' exists."
		pass
	else:
		repaintFigure(False)
		figureTitle("Title")
		figureTitle("xxxxx")
		ax1=subplot(2,1,1)
		plot(x, y1, '-b', label='sin(x)')
		plot(x, y2, 'r', label='cos(x)')
		plot(x, 1/y3, '--k', label='1/exp(x/pi)')
		title('Subplot 111')
		xlabel('x-axis')
		ylabel('y-axis')
		legend()
		ax2=subplot(2,2,3, adjustable='datalim', aspect='equal', projection='polar')
		plot(x, y1, '-', label='r=sin(x)')
		# print "R=", getRlim()
		setRlim(2)
		# print "R=", getRlim()
		
		ax3=subplot(2,2,4, adjustable='datalim', aspect='equal')
		plot(y1*cos(x), y1*sin(x), '-', label='r=sin(x)')
			
		# print "active axes:", getAxes(), " ax3:", ax3
		
		setAxes(ax1)
		plot(x, y3, '--k', label='exp(x/pi)')
		
		# clearAxes(ax2)
		
		setAxes(ax1)
		text(pi/2+0.02, 1, '$\mathrm{d}\sin(x)/\mathrm{d}x=0$ at $x=\pi/2$')
		annotate('sin(x)=0', (pi, 0), (4, 2), 
			arrowprops={'width': 0.1, 'shrink': 0.05, 'headwidth': 4, 'edgecolor': '#aaaaff', 'facecolor': '#0000ff'}
		)
		# print "xlim=",getXlim(), "ylim=", getYlim()
		setXlim((-2.0, 9.0))
		setYlim((-4.0, 20.0))
		# print "xlim=",getXlim(), "ylim=", getYlim()
		autoscale()
		# print "xlim=",getXlim(), "ylim=", getYlim()
		xgridline(pi/2, color='k', linewidth=0.5)
		xgridline(pi, color='k', linewidth=0.5)
		ygridline(0, color='k', linewidth=0.5)
		ygridline(e, color='k', linewidth=0.5)
		repaintFigure(True)
		
		# deleteAxes(ax2)
		
	# f3=figure()
	# ax3=axes()
	# repaintFigure(False)
	# x = arange(0.0, 2, 0.001)
	# y = sin(x)
	# for a in range(0,1000):
		# z=y*a/100.0
		# plot(x, z)
	# repaintFigure(True)



		
	#setFigure(f1)
	#plot(x, 1/y3, '--k|', label='--k| (2)')

	# closeFigure(f2)
	# closeAllFigures()

	# clearFigure()

	print getAllFigures()


