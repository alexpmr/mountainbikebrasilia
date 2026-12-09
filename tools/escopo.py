import re, html
# Abrangência de cada notícia: 'df' (Brasília / Distrito Federal / Entorno) ou 'br' (resto do país e do mundo).
# Regra automática por conteúdo + revisão manual (OVR) dos casos ambíguos.
CS = r'\bBras[ií]lia\b|\bDistrito Federal\b|\bGDF\b|\bDF\b|\bDF-\d{2,3}\b|\bCODHAB\b|\bEix[ãa]o\b|\bEixo Monumental\b|\bPlano Piloto\b|\bAsa (?:Sul|Norte)\b|\bLago (?:Sul|Norte)\b|\bTaguatinga\b|\bCeil[âa]ndia\b|\bSamambaia\b|\bSobradinho\b|\bPlanaltina\b|\bParano[áa]\b|\bGuar[áa]\b|\bSudoeste\b|\bÁguas Claras\b|\bRiacho Fundo\b|\bRecanto das Emas\b|\bN[úu]cleo Bandeirante\b|\bVicente Pires\b|\bJardim Bot[âa]nico\b|\bBrazl[âa]ndia\b|\bParque da Cidade\b|\bEsplanada\b|\bCBMDF\b|\bPMDF\b|\bDetran-DF\b|\bUnB\b|\bRodas da Paz\b|\bCopa DF\b|\bMPDF\b|\bBicicletada\b|\bMassa Cr[ií]tica\b|\bMountain Bike Bras[ií]lia\b|\bPonte JK\b|\bSIA\b'
def txt(p): return html.unescape(re.sub(r'<[^>]+>', ' ', p['post_content'] or ''))
def hits(p):
    return re.findall(CS, txt(p)), re.findall(CS, html.unescape(p['post_title']))
def score(p):
    b, t = hits(p); return len(b) + 3*len(t)
# revisão manual (ID -> 'df'|'br'), preenchida depois de ler os casos ambíguos
OVR = {**{i:'br' for i in '107 102 726 845 120 841 1028 1135 1290 1652 1369 1553 1582 1590 1727 3686 3719 3823 4384 4361 4668 3829 4949 2112'.split()},
       **{i:'df' for i in '1758 2622 2926 1932'.split()}}
def escopo(p):
    pid = str(p['ID'])
    if pid in OVR: return OVR[pid]
    return 'df' if score(p) >= 2 else 'br'
