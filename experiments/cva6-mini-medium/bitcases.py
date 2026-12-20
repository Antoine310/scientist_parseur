"""Additional decoder probes reserved for the only module with an overlapping-field table."""
from pathlib import Path
import json
from cases import COMMON,CONTEXT
# Ordered from a simple split immediate to an invalid encoding.
PROBES={
 'D7':('Deux écritures mémoire','FBAAAE23 0A71BE23','O.rs1 O.rs2 O.rd $signed(O.result) O.use_imm'),
 'D8':('Adresse de chargement et code réservé','FAB9B503 FAB9F503','O.fu O.rs1 O.rs2 O.rd $signed(O.result) X.cause X.valid'),
 'D9':('Lecture ou mise à un du CSR','C03062F3 C036E2F3','O.rs1 O.rs2 O.rd O.use_zimm $signed(O.result) (O.op==CSR_READ)'),
 'D10':('Deux décalages de saut','EFFFF96F 72601FEF','O.rd $signed(O.result) flow O.use_pc'),
 'D11':('Immédiat supérieur et sélection du PC','FFFFEB97 0000D537','O.rd O.use_pc O.use_imm $signed(O.result)'),
 'D12':('Changement du test de branche','B591CAE3 B591AAE3','O.rs1 O.rs2 O.rd $signed(O.result) O.use_imm flow X.cause X.valid')
}
def problem(k):
    _,words,expr=PROBES[k]
    return ("Complément au contexte. Opcodes hexadécimaux Load=03, Store=23, Auipc=17, Lui=37. Codes fu LOAD=1 et STORE=2. "
            "Pour chacun des deux mots hexadécimaux ci-dessous dans l'ordre, indépendamment, appliquer le mot à instruction_i avec toutes les autres entrées à zéro. "
            "Calculer les expressions suivantes dans l’ordre même si la sortie est invalide. $signed indique une lecture signée, sinon non signée. Concaténer les deux listes en un seul tableau plat.\n"+words+'\n'+expr)
def build():
    items=[]
    bits=json.loads(Path('annexes.json').read_text())['decoder']['bits']
    for i,k in enumerate(PROBES):
        orders=[('rtl','base'),('effects','bits'),('rtl','bits'),('effects','base')]
        for a,f in orders[i%4:]+orders[:i%4]:
            body=Path('decoder.sv' if a=='rtl' else 'decoder.txt').read_text()
            if f=='bits':body+='\n'+bits
            msg='\n\n'.join((COMMON,CONTEXT['D'],'DOCUMENT DU MODULE\n'+body,'QUESTION\n'+problem(k)))
            items.append([k,a+'_'+f,msg,(26356 if a=='rtl' else 13110)+len(bits.encode())+len(problem(k).encode())+128])
    return items
if __name__=='__main__':
    Path('bitcases.json').write_text(json.dumps(build(),ensure_ascii=False,separators=(',',':')))
