"""Inclusion rules and metrology, transcribed from
protocolos/protocolos_congelados.json (global_inclusion_rules, P01) and
analisis/01_metrologia/tablas_verificadas.json ('sistemas' section only)."""
import json
from fractions import Fraction

REPO = r'C:\Users\D\Documents\GitHub\protocuneiforme'

PROTO = json.load(open(REPO + r'\protocolos\protocolos_congelados.json', encoding='utf-8'))
GIR = PROTO['global_inclusion_rules']
EXCLUDE_GENRES = set(GIR['exclude_genres'])
NONMETRO = set(GIR['exclude_non_metrological_counts'])          # N57 N58 N59 LAGAB~a
EN_CLUSTER = set(GIR['exclude_en_cluster_from_sums'])            # N07.. N12

MET = json.load(open(REPO + r'\analisis\01_metrologia\tablas_verificadas.json', encoding='utf-8'))
SIS = MET['sistemas']


def _vals(sysname, allowed_sub=None):
    out = {}
    for s, v in SIS[sysname]['signos'].items():
        if allowed_sub is None or v['subsistema'] in allowed_sub:
            out[s] = Fraction(v['valor'])
    return out


# D10: S and B are split out of the merged SB table using each sign's
# 'subsistema' tag (SB = shared N01/N14/N34).
SYSTEMS = {
    'SE': _vals('SE'),
    'S': _vals('SB', {'SB', 'S'}),
    'B': _vals('SB', {'SB', 'B'}),
    'GAN2': _vals('GAN2'),
    "S'": _vals("S'"),
}
# D11: B* and EN tables exist but are not in P01's system list.
SYSTEMS_EXTRA = {'B*': _vals('B*')}
