"""Render manuscript-style figures from the verified extension archives."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from cp13.src.inputs import EXT, ROOT
from paper.figures.figure1.plot_figure1 import save_svg

BLUE, RUST, GREY = '#17577A', '#A54D2C', '#545966'
MARKERS = ('o','s','^')
LT = ('-', '--', ':')
COLORS = (BLUE,RUST,GREY)
DIR = Path(__file__).resolve().parent


def rows(name):
    with (EXT/'results'/name).open(newline='') as stream:
        return list(csv.DictReader(stream))


def panel(ax,letter,title):
    ax.set_title(f'({letter})  {title}',loc='left',fontweight='bold',pad=7)
    ax.spines[['top','right']].set_visible(False)


def vals(records,key):
    return np.asarray([float(r[key]) if r[key] else np.nan for r in records])


def real():
    data = rows('real-thresholds.csv')
    threshold = vals(data,'threshold_au')
    fig, ax = plt.subplots(2,2,figsize=(7.1,4.6),sharex=True,layout='constrained')
    ax = ax.ravel()
    for axis,letter,title in zip(ax,'ABCD',('Eligible objects','Information spectrum',
                                             'Directional information','Descriptive observed Score')):
        panel(axis,letter,title)
        axis.set(xlim=(155,445),xticks=list(range(160,441,40)))
    ax[0].step(threshold,vals(data,'geometry_N'),where='mid',color=BLUE)
    ax[0].axhline(10,lw=.7,ls='--',color=GREY,label='Minimum for a scan cut')
    ax[0].legend(frameon=False)
    ax[0].set(ylabel='Object count',ylim=(0,26))
    for j,(color,style) in enumerate(zip(COLORS,LT),1):
        ax[1].plot(threshold,vals(data,f'lambda_{j}'),color=color,linestyle=style,label=f'$\\lambda_{j}$')
    ax[1].set(ylabel='Eigenvalue of $V$',ylim=(0,None))
    ax[1].legend(frameon=False,ncols=3,loc='upper right')
    norm = [('I_plane_over_trace','Mean in plane',BLUE,'-'),('I_z_over_trace','Ecliptic north',RUST,'--')]
    for key,label,color,style in norm:
        ax[2].plot(threshold,vals(data,key),color=color,linestyle=style,marker='o',ms=2.25,label=label)
    ax[2].set(ylabel=r'Share of $\mathrm{tr}(V)$',ylim=(0,.59))
    ax[2].legend(frameon=False)
    ax[3].plot(threshold,vals(data,'observed_Q'),color=BLUE,marker='o',ms=2.5)
    ax[3].set(ylabel='Observed $Q$',ylim=(0,None))
    ineligible = [float(r['threshold_au']) for r in data if r['geometry_status']=='below_minimum']
    if ineligible:
        for axis in ax[1:]:
            axis.axvspan(min(ineligible)-5,445,facecolor='.93',edgecolor='none',zorder=-1)
    for axis in ax[2:]:
        axis.set_xlabel('Minimum semimajor axis (AU)')
    fig.suptitle('Public-record reconstruction of distant TNO geometry',fontsize=10)
    return fig


def directional():
    data = rows('directional-summary.csv')
    winners = rows('directional-winners.csv')
    order = ('z','x','y')
    index = {(int(r['N']),r['direction']):r for r in data}
    fig,ax = plt.subplot_mosaic([['a','b'],['c','c']],figsize=(7.1,4.8),layout='constrained')
    for key,letter,title in [('a','A','Detection power'),('b','B','Directional information'),
                             ('c','C','Winning cutoff in all $N=50$ trials')]:
        panel(ax[key],letter,title)
    positions = np.arange(len(order))
    for n,offset,marker,filled in [(50,-.10,'o',BLUE),(25,.10,'s','white')]:
        directions = [index[n,d] for d in order]
        power = 100*vals(directions,'reject_rate')
        ci = 100*np.stack([vals(directions,'reject_lo95'),vals(directions,'reject_hi95')])
        ax['a'].errorbar(positions+offset,power,yerr=[power-ci[0],ci[1]-power],linestyle='none',
                         marker=marker,ms=3.5,mec=BLUE,mfc=filled,color=BLUE,capsize=3.2,label=f'$N={n}$')
        low,mid,high = [vals(directions,f'active_I_{k}') for k in ('q05','median','q95')]
        ax['b'].errorbar(positions+offset,mid,yerr=[mid-low,high-mid],linestyle='none',
                         marker=marker,mec=BLUE,mfc=filled,color=BLUE,capsize=3)
    ax['a'].set(ylabel='Detection power (%)',ylim=(0,70))
    ax['a'].legend(frameon=False,loc='upper right')
    ax['b'].set(ylabel=r'Active-set $I(\hat{\mathbf{k}})$',ylim=(0,None))
    for axis in (ax['a'],ax['b']):
        axis.set(xticks=positions,xticklabels=tuple('$+'+d+'$' for d in order),xlim=(-.4,2.4))
        axis.set_xlabel('Injected direction')
    sub = ax['c']
    sub.axvspan(230,270,facecolor='.93',edgecolor='none',zorder=-1)
    sub.axvline(250,color='.45',lw=.7,zorder=0)
    for d,color,style,marker in zip(order,COLORS,LT,MARKERS):
        r = [r for r in winners if r['N']=='50' and r['direction']==d and r['subset']=='all']
        sub.plot(vals(r,'cutoff_au'),100*vals(r,'fraction'),color=color,linestyle=style,
                 marker=marker,ms=2.7,label=f'$+{d}$')
    sub.set(xlabel='Winning cutoff (AU)',ylabel='Trials (%)',xticks=list(range(200,441,30)),xlim=(195,445),ylim=(0,None))
    sub.legend(frameon=False,ncols=3,loc='upper right')
    return fig


def main():
    plt.style.use(ROOT/'paper/figures/planet_nine.mplstyle')
    matplotlib.rcParams['svg.hashsalt']='planetnine-geometry-direction'
    for name,figure in [('real_geometry',real),('directional_sensitivity',directional)]:
        fig = figure()
        fig.savefig(DIR/f'{name}.pdf',metadata={'CreationDate':None,'ModDate':None})
        fig.savefig(DIR/f'{name}.png')
        save_svg(fig, DIR/f'{name}.svg')
        plt.close(fig)


if __name__=='__main__':
    main()
