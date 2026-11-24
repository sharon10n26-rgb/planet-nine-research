"""Reconcile stray official BST year suffix and retain two source aliases."""
from pathlib import Path
import re
import sys


def main():
    path = Path(sys.argv[1])
    bib = path.read_text()
    blocks = bib.split('% type= article\n')
    for key, alias in (('merritt', None), ('sct25', 'SCT25'), ('sct26', 'SCT26')):
        matches = [i for i, entry in enumerate(blocks) if re.search(r'^\s*\\bibitem\[.*?\]\{'+key+r'\}',entry,re.S)]
        assert len(matches) == 1, f'Unexpected BibTeX entry for {key}'
        i = matches[0]
        entry = blocks[i]
        if key == 'merritt':
            # The official BST adds one "a" suffix to the final presorted label.
            # Merritt has a single source reference and its issue year is 2025.
            count = entry.count(r'2025{\natexlab{a}}')
            assert count in (0, 2), 'Unexpected Merritt citation suffix'
            entry = entry.replace(r'2025{\natexlab{a}}', '2025')
        if alias:
            entry = entry.rstrip() + f'~({alias})\n\n'
        blocks[i] = entry
    result = '% type= article\n'.join(blocks)
    assert result.count(r'\bibitem') == bib.count(r'\bibitem') == 24
    assert result.count(r'2025{\natexlab{a}}') == 2 and result.count(r'2025{\natexlab{b}}') == 2
    path.write_text(result)


if __name__ == '__main__':
    main()
