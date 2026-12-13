"""Render the CSV from a headless experiment using Matplotlib."""
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

data = np.genfromtxt(sys.argv[1], delimiter=',', names=True)
time = data['time'] - data['time'][0]
fig, axes = plt.subplots(4, 1, figsize=(11, 8), sharex=True, layout='constrained')
panels = [
    ('Right knee (rad)', [('knee', 'Measured'), ('knee_ref', 'Reference')]),
    ('Position (m)', [('com_x', 'COM forward'), ('com_y', 'COM lateral'), ('cp_y', 'Capture lateral')]),
    ('Vertical load (N)', [('left_fz', 'Left estimate'), ('right_fz', 'Right estimate')]),
    ('Attitude (mrad)', [('roll', 'Roll'), ('pitch', 'Pitch')]),
]
for axis, (label, series) in zip(axes, panels):
    for i, (key, legend) in enumerate(series):
        values = data[key] * (1000 if key in ('roll', 'pitch') else 1)
        axis.plot(time, values, label=legend, lw=1.25, ls=['-', '--', ':'][i],
                  color=['#006a83', '#ce5318', '#633aa2'][i])
    axis.set_ylabel(label)
    axis.grid(alpha=.2)
    axis.legend(loc='upper left', ncol=len(series), fontsize=8)
    axis.margins(y=.25)
axes[-1].set_xlabel('Simulated time (s)')
fig.suptitle('Fortress   /   Alternating steps on level ground', fontsize=15)
fig.savefig(sys.argv[2], dpi=135)
