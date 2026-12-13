"""Export only validated numeric fields from a complete four-mode campaign."""
import csv
import gzip
from pathlib import Path
import re
import shutil
import sys


def archive(source, target):
    target.mkdir(parents=True)
    files = []
    for mode in ['continuous', 'routine', 'high24', 'high32']:
        for number in range(1, 4):
            name = f'{mode}-{number}'
            code = int((source / (name+'.exit')).read_text())
            files.append((name, code))
            for suffix in (['', '-support'] if mode == 'continuous' else ['']):
                path = source / (name+suffix+'.csv.gz')
                with gzip.open(path, 'rt') as stream:
                    reader = csv.reader(stream)
                    header = next(reader)
                    if not all(re.fullmatch('[a-z_]+', x) for x in header):
                        raise ValueError('Unexpected header')
                    for row in reader:
                        if len(row) != len(header):
                            raise ValueError('Incomplete observation')
                        for field, item in zip(header, row):
                            if field == 'phase':
                                if not re.fullmatch('stand|bend|walk|hold|baseline|push[0-9]+', item):
                                    raise ValueError(item)
                            else:
                                float(item)
                shutil.copyfile(path, target / path.name)
    with (target / 'summary.txt').open('w') as stream:
        for name, code in files:
            print(name, 'exit', code, file=stream)
            for line in (source / (name+'.log')).read_text().splitlines():
                if re.match(r'^(pulse |travel |[0-9]+ x )', line):
                    for word in line.split():
                        if word not in ('pulse dispatch late peak entry None final pass True '
                                        'False travel speed rms x lift slip advance').split():
                            float(word)
                    print(line, file=stream)
                elif line in ('RuntimeError: Impulse outside recovery contract',
                              'RuntimeError: Ankle samples out of sync',
                              'RuntimeError: No fresh synchronized ankle pair',
                              'alignment.PairUnavailable: No fresh synchronized ankle pair',
                              'RuntimeError: Support transition failed'):
                    print(line, file=stream)


if __name__ == '__main__':
    archive(Path(sys.argv[1]), Path(sys.argv[2]))
