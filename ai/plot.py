"""Plot the measured impulse grid, keeping failed trials visible."""
import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('results', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    with args.results.open() as stream:
        rows = [r for r in csv.DictReader(stream) if r['group'] == 'grid']
    pulses = sorted({float(r['impulse_Ns']) for r in rows})
    fig, ax = plt.subplots(figsize=(10, 5))
    fig.subplots_adjust(left=.09, right=.97, top=.79, bottom=.22)
    fig.text(.09, .915, 'Standing balance after a torso push', fontsize=18, weight='bold')
    fig.text(.09, .85, 'MuJoCo  /  100 ms pulse  /  3 s trial  /  lower peak tilt is better',
             color='#475569', fontsize=11)
    ax.set_axisbelow(True)
    ax.grid(axis='y', color='#e2e8f0')
    ax.spines[['top', 'right', 'left']].set_visible(False)
    ax.tick_params(length=0, pad=7)
    ax.yaxis.set_major_locator(MultipleLocator(.03))
    ax.set_ylim(-.006, .18)
    ax.set_ylabel('Peak tilt (rad)')
    ax.set_xticks(range(len(pulses)), [f'{p:g}' for p in pulses])
    ax.set_xlabel('Impulse along world x (N s)  ·  equally spaced categories', labelpad=9)
    ax.axhline(.15, linestyle='--', color='#be123c', lw=1)
    ax.text(len(pulses)/2-.5, .155, 'Tilt cutoff', color='#be123c', ha='center')
    for offset, controller, label, color, marker in [
        (-.23, 'fixed', 'Fixed posture', '#64748b', 's'),
        (0., 'trim', 'Classical pitch trim', '#d97706', '^'),
        (.23, 'ppo', 'PPO (individual seeds)', '#0369a1', 'o'),
    ]:
        selected = [r for r in rows if r['controller'] == controller or
                    (controller == 'ppo' and r['controller'] not in ('fixed', 'trim'))]
        ax.scatter([pulses.index(float(r['impulse_Ns'])) + offset for r in selected],
                   [float(r['peak_rad']) for r in selected], label=label,
                   s=38, marker=marker, color=color, alpha=.8, edgecolors='white', linewidths=.5)
    fig.legend(loc='lower center', ncol=3, frameon=False)
    fig.savefig(args.output, dpi=140)


if __name__ == '__main__':
    main()
